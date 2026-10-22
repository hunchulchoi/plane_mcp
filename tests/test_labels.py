import contextlib
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


class LabelCommandsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cli = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'scripts' / 'plane'))

    def execute(self, arguments):
        calls = []

        def api(method, endpoint, data=None):
            calls.append((method, endpoint, data))
            return [] if method == 'GET' and endpoint.endswith('/labels/') else {'id': 'label-id'}

        output = io.StringIO()
        with patch.dict(self.cli['main'].__globals__, {'api': api, 'WORKSPACE': 'test-workspace'}), \
                patch('sys.argv', ['plane', '-f', 'json', 'labels', *arguments]), \
                contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            self.cli['main']()
        return calls, json.loads(output.getvalue())

    def test_legacy_and_explicit_list(self):
        for args in (['-p', 'project-id'], ['list', '-p', 'project-id']):
            with self.subTest(args=args):
                calls, output = self.execute(args)
                self.assertEqual(calls, [('GET', '/workspaces/test-workspace/projects/project-id/labels/', None)])
                self.assertEqual(output, [])

    def test_create_only_requested_fields_and_json_output(self):
        calls, output = self.execute(['create', '-p', 'project-id', '--name', '  Bug  ',
                                      '--color', '#EF4444', '--description', 'Defects'])
        self.assertEqual(calls, [('POST', '/workspaces/test-workspace/projects/project-id/labels/',
                                 {'name': 'Bug', 'color': '#EF4444', 'description': 'Defects'})])
        self.assertEqual(output, {'id': 'label-id'})

    def test_create_omits_unspecified_fields(self):
        calls, _ = self.execute(['create', '-p', 'project-id', '--name', 'Bug'])
        self.assertEqual(calls[0][2], {'name': 'Bug'})

    def test_update_can_clear_description_without_overwriting_name(self):
        calls, _ = self.execute(['update', '-p', 'project-id', 'label-id', '--description', ''])
        self.assertEqual(calls, [('PATCH', '/workspaces/test-workspace/projects/project-id/labels/label-id/',
                                 {'description': ''})])

    def test_get_and_delete_use_scoped_detail_route(self):
        for action, method in [('get', 'GET'), ('delete', 'DELETE')]:
            with self.subTest(action=action):
                calls, output = self.execute([action, '-p', 'project-id', 'label-id'])
                self.assertEqual(calls, [(method, '/workspaces/test-workspace/projects/project-id/labels/label-id/', None)])
                self.assertEqual(output, {'deleted': 'label-id'} if action == 'delete' else {'id': 'label-id'})

    def test_invalid_commands_never_call_api(self):
        cases = [[], ['create', '-p', 'project-id'], ['create', '--name', 'Bug'],
                 ['create', '-p', 'project-id', '--name', '   '],
                 ['update', '-p', 'project-id', 'label-id'],
                 ['get', '-p', 'project-id', '../label'],
                 ['delete', '-p', '../project', 'label-id']]
        for args in cases:
            with self.subTest(args=args):
                with patch.dict(self.cli['main'].__globals__, {'api': lambda *a, **k: self.fail('Unexpected API call')}), \
                        patch('sys.argv', ['plane', 'labels', *args]), \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as error:
                        self.cli['main']()
                    self.assertNotEqual(error.exception.code, 0)

    def test_explicit_list_keeps_pagination(self):
        main = self.cli['main']
        captured = []
        def fetch(endpoint, args):
            captured.append((endpoint, args.cursor, args.all_pages))
            return []
        with patch.dict(main.__globals__, {'fetch_list': fetch, 'WORKSPACE': 'test-workspace'}), \
                patch('sys.argv', ['plane', 'labels', 'list', '-p', 'project-id', '--cursor', '100:1:0', '--all-pages']), \
                contextlib.redirect_stdout(io.StringIO()):
            main()
        self.assertEqual(captured, [('/workspaces/test-workspace/projects/project-id/labels/', '100:1:0', True)])


if __name__ == '__main__':
    unittest.main()
