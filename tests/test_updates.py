import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class TestAutomaticUpdates(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.kit = self.root / 'kit with spaces'
        self.kit.mkdir()
        for name in ('update.sh', 'auto-update.sh'):
            shutil.copyfile(ROOT / name, self.kit / name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.cron = self.root / 'crontab'
        fake = self.bin / 'crontab'
        fake.write_text('''#!/usr/bin/env python3
import os
from pathlib import Path
import sys
p = Path(os.environ['TEST_CRONTAB'])
if os.environ.get('TEST_CRONTAB_DENIED'):
    print('permission denied', file=sys.stderr)
    sys.exit(1)
if sys.argv[1] == '-l':
    if not p.exists():
        print('no crontab for test-user', file=sys.stderr)
        sys.exit(1)
    print(p.read_text(), end='')
else:
    p.write_text(Path(sys.argv[1]).read_text())
''')
        fake.chmod(0o755)
        self.env = dict(os.environ, HOME=str(self.root / 'home'),
                        PATH=str(self.bin) + os.pathsep + os.environ['PATH'], TEST_CRONTAB=str(self.cron))

    def run_script(self, name, *args, ok=True):
        result = subprocess.run(['bash', str(self.kit / name), *args], env=self.env, text=True,
                                capture_output=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def test_enable_is_idempotent_preserves_other_jobs_and_disable(self):
        original = '5 1 * * * /bin/true # existing-job\n'
        self.cron.write_text(original)
        self.run_script('auto-update.sh', 'enable')
        first = self.cron.read_text()
        self.assertIn(original, first)
        self.assertEqual(first.count('# plane-agent-kit-auto-update'), 1)
        self.assertIn("'" + str(self.kit / 'update.sh') + "'", first)
        self.run_script('auto-update.sh', 'enable')
        self.assertEqual(self.cron.read_text(), first)
        self.assertIn('enabled', self.run_script('auto-update.sh', 'status').stdout)
        self.run_script('auto-update.sh', 'disable')
        self.assertEqual(self.cron.read_text(), original)

    def test_enable_with_no_existing_crontab(self):
        self.run_script('auto-update.sh', 'enable')
        self.assertEqual(self.cron.read_text().count('# plane-agent-kit-auto-update'), 1)

    def test_read_failure_does_not_overwrite_crontab(self):
        self.cron.write_text('keep me\n')
        self.env['TEST_CRONTAB_DENIED'] = '1'
        self.run_script('auto-update.sh', 'enable', ok=False)
        self.assertEqual(self.cron.read_text(), 'keep me\n')

    def test_unsafe_cron_path_is_rejected(self):
        self.env['HOME'] = str(self.root / 'percent%home')
        self.run_script('auto-update.sh', 'enable', ok=False)
        self.assertFalse(self.cron.exists())

    def test_updater_refuses_dirty_checkout_before_fetch(self):
        subprocess.run(['git', 'init', '-b', 'main', str(self.kit)], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(self.kit), 'remote', 'add', 'origin',
                        'https://forgejo.dgst.me/choihunchul/plane_mcp.git'], check=True)
        result = self.run_script('update.sh', ok=False)
        self.assertIn('local changes present', result.stderr)
        self.assertTrue((self.kit / 'auto-update.sh').exists())

    def test_updater_rejects_unexpected_origin(self):
        subprocess.run(['git', 'init', '-b', 'main', str(self.kit)], check=True, capture_output=True)
        subprocess.run(['git', '-C', str(self.kit), 'remote', 'add', 'origin',
                        'https://example.invalid/untrusted.git'], check=True)
        result = self.run_script('update.sh', ok=False)
        self.assertIn('unexpected origin', result.stderr)


    def setup_local_remote(self):
        self.real_git = shutil.which('git')
        self.remote = self.root / 'remote.git'
        self.git('init', '--bare', str(self.remote))
        self.git('init', '-b', 'main', str(self.kit))
        self.git('-C', str(self.kit), 'config', 'user.name', 'Test')
        self.git('-C', str(self.kit), 'config', 'user.email', 'test@example.invalid')
        self.git('-C', str(self.kit), 'add', '.')
        self.git('-C', str(self.kit), 'commit', '-m', 'Initial')
        self.git('-C', str(self.kit), 'remote', 'add', 'origin', str(self.remote))
        self.git('-C', str(self.kit), 'push', 'origin', 'main')
        # Keep fetch/merge real and local; substitute only the origin allowlist lookup.
        shim = self.bin / 'git'
        shim.write_text("#!/usr/bin/env python3\nimport os, sys\n"
                        "if sys.argv[-3:] == ['remote', 'get-url', 'origin']:\n"
                        "    print('https://forgejo.dgst.me/choihunchul/plane_mcp.git')\n"
                        "else:\n"
                        "    os.execv(os.environ['TEST_REAL_GIT'], [os.environ['TEST_REAL_GIT'], *sys.argv[1:]])\n")
        shim.chmod(0o755)
        self.env['TEST_REAL_GIT'] = self.real_git

    def git(self, *args):
        return subprocess.run([self.real_git, *args], text=True, capture_output=True, check=True).stdout.strip()

    def advance_remote(self):
        other = self.root / 'publisher'
        self.git('clone', '-b', 'main', str(self.remote), str(other))
        (other / 'published').write_text('New version')
        self.git('-C', str(other), 'add', '.')
        self.git('-C', str(other), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 'commit', '-m', 'Published update')
        self.git('-C', str(other), 'push', 'origin', 'main')
        return self.git('-C', str(other), 'rev-parse', 'HEAD')

    def test_reports_latest_without_changing_head(self):
        self.setup_local_remote()
        before = self.git('-C', str(self.kit), 'rev-parse', 'HEAD')
        result = self.run_script('update.sh')
        self.assertIn('이미 최신 버전', result.stdout)
        self.assertEqual(self.git('-C', str(self.kit), 'rev-parse', 'HEAD'), before)

    def test_reports_completed_after_real_fast_forward(self):
        self.setup_local_remote()
        published = self.advance_remote()
        result = self.run_script('update.sh')
        self.assertIn('업데이트 완료', result.stdout)
        self.assertIn(published[:8], result.stdout)
        self.assertEqual(self.git('-C', str(self.kit), 'rev-parse', 'HEAD'), published)
        self.assertEqual((self.kit / 'published').read_text(), 'New version')

    def test_reports_local_ahead_without_claiming_update(self):
        self.setup_local_remote()
        (self.kit / 'local').write_text('Local commit')
        self.git('-C', str(self.kit), 'add', '.')
        self.git('-C', str(self.kit), 'commit', '-m', 'Local only')
        before = self.git('-C', str(self.kit), 'rev-parse', 'HEAD')
        result = self.run_script('update.sh')
        self.assertIn('업데이트 없음', result.stdout)
        self.assertEqual(self.git('-C', str(self.kit), 'rev-parse', 'HEAD'), before)

    def test_reports_failure_without_merging_diverged_history(self):
        self.setup_local_remote()
        self.advance_remote()
        (self.kit / 'local').write_text('Local commit')
        self.git('-C', str(self.kit), 'add', '.')
        self.git('-C', str(self.kit), 'commit', '-m', 'Local only')
        before = self.git('-C', str(self.kit), 'rev-parse', 'HEAD')
        result = self.run_script('update.sh', ok=False)
        self.assertIn('업데이트 실패', result.stderr)
        self.assertEqual(self.git('-C', str(self.kit), 'rev-parse', 'HEAD'), before)

    def test_reports_failure_when_fetch_cannot_connect(self):
        self.setup_local_remote()
        shutil.rmtree(self.remote)
        result = self.run_script('update.sh', ok=False)
        self.assertIn('업데이트 실패', result.stderr)


if __name__ == '__main__':
    unittest.main()
