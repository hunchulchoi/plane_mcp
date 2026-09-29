import argparse
import contextlib
import io
import json
import runpy
import tempfile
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

    def test_comment_uses_public_api_path(self):
        workspace = self.commands["WORKSPACE"]
        args = argparse.Namespace(project="project-id", issue="issue-id", body="Done", format="table")
        calls = []
        with patch.dict(self.commands["cmd_comments_add"].__globals__, {
            "api": lambda method, path, data=None: calls.append((method, path, data)),
        }):
            self.commands["cmd_comments_add"](args)
        self.assertEqual(calls, [(
            "POST",
            f"/workspaces/{workspace}/projects/project-id/issues/issue-id/comments/",
            {"comment_html": "<p>Done</p>"},
        )])

    def test_comment_list_reads_comments_and_renders_html_text(self):
        workspace = self.commands["WORKSPACE"]
        args = argparse.Namespace(project="project-id", issue="issue-id", all=False, format="table")
        calls = []
        output = io.StringIO()
        with patch.dict(self.commands["cmd_comments_list"].__globals__, {
            "api": lambda method, path: calls.append((method, path)) or {
                "results": [{"actor": "author", "created_at": "2026-09-28T10:00:00Z",
                             "comment_html": "<p>Done &amp; reviewed</p>"}],
            },
        }), contextlib.redirect_stdout(output):
            self.commands["cmd_comments_list"](args)

        self.assertEqual(calls, [(
            "GET", f"/workspaces/{workspace}/projects/project-id/issues/issue-id/comments/",
        )])
        self.assertIn("Done & reviewed", output.getvalue())
        self.assertNotIn("<p>", output.getvalue())

    def test_comment_list_all_still_reads_activity(self):
        workspace = self.commands["WORKSPACE"]
        args = argparse.Namespace(project="project-id", issue="issue-id", all=True, format="json")
        calls = []
        with patch.dict(self.commands["cmd_comments_list"].__globals__, {
            "api": lambda method, path: calls.append((method, path)) or [],
        }), contextlib.redirect_stdout(io.StringIO()):
            self.commands["cmd_comments_list"](args)

        self.assertEqual(calls, [(
            "GET", f"/workspaces/{workspace}/projects/project-id/work-items/issue-id/activities/",
        )])

    def test_fetch_list_follows_cursor_and_preserves_filters(self):
        args = argparse.Namespace(cursor=None, all_pages=True)
        calls = []
        pages = [
            {"results": [{"id": "first"}], "next_cursor": "2:1:0", "next_page_results": True},
            {"results": [{"id": "second"}], "next_cursor": "2:2:0", "next_page_results": False},
        ]
        with patch.dict(self.commands["fetch_list"].__globals__, {
            "api": lambda method, path: calls.append((method, path)) or pages.pop(0),
        }):
            result = self.commands["fetch_list"]("/issues/?priority=high", args)

        self.assertEqual(result, [{"id": "first"}, {"id": "second"}])
        self.assertEqual(calls, [
            ("GET", "/issues/?priority=high"),
            ("GET", "/issues/?priority=high&cursor=2%3A1%3A0"),
        ])

    def test_fetch_list_starts_at_supplied_cursor(self):
        args = argparse.Namespace(cursor="10:2:0", all_pages=False)
        calls = []
        with patch.dict(self.commands["fetch_list"].__globals__, {
            "api": lambda method, path: calls.append((method, path)) or {"results": []},
        }):
            self.commands["fetch_list"]("/issues/", args)
        self.assertEqual(calls, [("GET", "/issues/?cursor=10%3A2%3A0")])

    def test_last_page_does_not_warn_about_more_results(self):
        output = io.StringIO()
        errors = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.commands["format_output"]({
                "results": [{"id": "last"}],
                "next_cursor": "1:2:0",
                "next_page_results": False,
            }, "table")
        self.assertIn("last", output.getvalue())
        self.assertEqual(errors.getvalue(), "")

    def test_comment_list_all_pages_outputs_every_comment(self):
        args = argparse.Namespace(project="project-id", issue="issue-id", all=False,
                                  all_pages=True, cursor=None, format="json")
        pages = [
            {"results": [{"comment_html": "<p>First</p>"}],
             "next_cursor": "1:1:0", "next_page_results": True},
            {"results": [{"comment_html": "<p>Second</p>"}],
             "next_cursor": "1:2:0", "next_page_results": False},
        ]
        output = io.StringIO()
        with patch.dict(self.commands["cmd_comments_list"].__globals__, {
            "api": lambda method, path: pages.pop(0),
        }), contextlib.redirect_stdout(output):
            self.commands["cmd_comments_list"](args)
        self.assertEqual(len(json.loads(output.getvalue())), 2)

    def test_view_commands_use_public_api_path(self):
        workspace = self.commands["WORKSPACE"]
        args = argparse.Namespace(
            project="project-id", view="view-id", name="Urgent",
            description=None, filters=None, format="json",
        )
        calls = []
        with patch.dict(self.commands["cmd_views_list"].__globals__, {
            "api": lambda method, path, data=None: calls.append((method, path)),
            "format_output": lambda *args: None,
        }):
            self.commands["cmd_views_list"](args)
            self.commands["cmd_views_get"](args)
            self.commands["cmd_views_create"](args)
            self.commands["cmd_views_delete"](args)

        endpoint = f"/workspaces/{workspace}/projects/project-id/views/"
        self.assertEqual(calls, [
            ("GET", endpoint),
            ("GET", endpoint + "view-id/"),
            ("POST", endpoint),
            ("DELETE", endpoint + "view-id/"),
        ])

    def test_project_attachment_upload_uses_public_api_and_confirms(self):
        workspace = self.commands["WORKSPACE"]
        calls = []

        def fake_api(method, path, data=None):
            calls.append((method, path, data))
            if method == "POST":
                return {"asset_id": "asset-id", "asset_url": "/asset", "upload_data": {"url": "upload", "fields": {}}}
            return None

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runbook.pdf"
            path.write_bytes(b"test")
            with patch.dict(self.commands["_upload_project_asset"].__globals__, {
                "api": fake_api,
                "_upload_to_storage": lambda *args: None,
            }):
                result = self.commands["_upload_project_asset"](
                    "project-id", "PAGE_DESCRIPTION", "page-id", str(path)
                )

        endpoint = f"/workspaces/{workspace}/projects/project-id/assets/"
        self.assertEqual(calls, [
            ("POST", endpoint, {
                "name": "runbook.pdf", "type": "application/pdf", "size": 4,
                "entity_type": "PAGE_DESCRIPTION", "entity_identifier": "page-id",
            }),
            ("PATCH", endpoint + "asset-id/", {"is_uploaded": True}),
        ])
        self.assertEqual(result["asset_id"], "asset-id")

    def test_image_embed_updates_page_html_through_public_api(self):
        workspace = self.commands["WORKSPACE"]
        calls = []

        def fake_api(method, path, data=None):
            calls.append((method, path, data))
            if method == "GET":
                return {"description_html": "<p>Existing</p>"}
            return {"description_html": data["description_html"]}

        with patch.dict(self.commands["_embed_page_image"].__globals__, {"api": fake_api}):
            self.commands["_embed_page_image"](
                "project-id", "page-id", {"asset_id": "asset-id", "asset_url": "/asset"}
            )

        endpoint = f"/workspaces/{workspace}/projects/project-id/pages/page-id/"
        self.assertEqual(calls[0], ("GET", endpoint, None))
        self.assertEqual(calls[1][0:2], ("PATCH", endpoint))
        self.assertIn('<image-component id="asset-id"', calls[1][2]["description_html"])


if __name__ == "__main__":
    unittest.main()
