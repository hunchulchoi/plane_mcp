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


if __name__ == '__main__':
    unittest.main()
