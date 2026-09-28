import argparse
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch


class PageRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cli = Path(__file__).resolve().parents[1] / "scripts" / "plane"
        cls.commands = runpy.run_path(str(cli))

    def test_page_commands_use_public_api_path(self):
        workspace = self.commands["WORKSPACE"]
        args = argparse.Namespace(
            project="project-id", page="page-id", format="json", name="Title",
            file=None, description=None, color=None,
        )
        expected_prefix = f"/workspaces/{workspace}/projects/project-id/pages/"

        with patch.dict(self.commands["cmd_pages_list"].__globals__, {
            "api": lambda method, path, data=None: calls.append((method, path)),
            "format_output": lambda *args: None,
        }):
            calls = []
            self.commands["cmd_pages_list"](args)
            self.commands["cmd_pages_get"](args)
            self.commands["cmd_pages_create"](args)
            self.commands["cmd_pages_update"](args)
            self.commands["cmd_pages_delete"](args)

        self.assertEqual(calls, [
            ("GET", expected_prefix),
            ("GET", expected_prefix + "page-id/"),
            ("POST", expected_prefix),
            ("PATCH", expected_prefix + "page-id/"),
            ("DELETE", expected_prefix + "page-id/"),
        ])


if __name__ == "__main__":
    unittest.main()
