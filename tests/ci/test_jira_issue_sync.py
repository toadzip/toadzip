#!/usr/bin/env python3
"""Exercise the GitHub issue → Jira sync against recorded fake HTTP calls, without Jira or GitHub."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("sync_jira_issue", ROOT / "scripts/ci/sync-jira-issue.py")
sync_jira_issue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_jira_issue)

ISSUE_URL = "https://github.com/toadzip/toadzip/issues/7"
TRANSITIONS = {"transitions": [
    {"id": "11", "to": {"name": "해야 할 일"}},
    {"id": "2", "to": {"name": "검증 중"}},
    {"id": "41", "to": {"name": "완료"}},
]}


class FakeClient(sync_jira_issue.Client):
    def __init__(self, responses=None):
        super().__init__("https://example.invalid", {})
        self.calls = []
        self.responses = responses or {}

    def send(self, method, url, body):
        path = url.removeprefix(self.base_url)
        self.calls.append((method, path, body))
        response = self.responses.get((method, path))
        if isinstance(response, Exception):
            raise response
        return response


PERMISSION_PATH = "/repos/toadzip/toadzip/collaborators/author/permission"


def issue(title="[FIX] 로그인 오류", body="본문"):
    # 조직 멤버십이 비공개면 구성원도 CONTRIBUTOR로 오므로, 판단에 쓰지 않는 값으로 둔다.
    return {"number": 7, "title": title, "body": body, "html_url": ISSUE_URL,
            "author_association": "CONTRIBUTOR", "user": {"login": "author"}}


def github_with(permission="write", responses=None):
    return FakeClient({("GET", PERMISSION_PATH): {"permission": permission}, **(responses or {})})


def writes(github):
    """GitHub calls after the permission lookup."""
    return [call for call in github.calls if call != ("GET", PERMISSION_PATH, None)]


def run(action, issue_data, jira=None, github=None):
    jira = jira or FakeClient()
    github = github or github_with()
    logs = []
    sync_jira_issue.sync({"action": action, "issue": issue_data}, jira, github,
                         "toadzip/toadzip", "https://toadzip.atlassian.net", logs.append)
    return jira, github, logs


def linked_jira(key="TZ-12", description=f"GitHub 이슈: {ISSUE_URL}\n\n본문"):
    return FakeClient({
        ("GET", f"/rest/api/2/issue/{key}?fields=description"): {"fields": {"description": description}},
        ("GET", f"/rest/api/2/issue/{key}/transitions"): TRANSITIONS,
    })


class OpenedTests(unittest.TestCase):
    def test_creates_task_then_puts_key_in_issue_title_and_links_it(self):
        jira = FakeClient({("POST", "/rest/api/2/issue"): {"key": "TZ-12"}})
        jira, github, _ = run("opened", issue(), jira)
        [(method, path, body)] = jira.calls
        self.assertEqual(("POST", "/rest/api/2/issue"), (method, path))
        self.assertEqual({"key": "TZ"}, body["fields"]["project"])
        self.assertEqual({"id": "10003"}, body["fields"]["issuetype"])
        self.assertEqual("[FIX] 로그인 오류", body["fields"]["summary"])
        # 닫을 때 출처를 확인하는 규칙이 만든 description을 그대로 받아들여야 한다.
        closing = linked_jira(description=body["fields"]["description"])
        run("closed", issue("[TZ-12] [FIX] 로그인 오류"), closing)
        self.assertEqual("POST", closing.calls[-1][0])
        self.assertEqual(("PATCH", "/repos/toadzip/toadzip/issues/7", {"title": "[TZ-12] [FIX] 로그인 오류"}), writes(github)[0])
        method, path, body = writes(github)[1]
        self.assertEqual(("POST", "/repos/toadzip/toadzip/issues/7/comments"), (method, path))
        self.assertIn("https://toadzip.atlassian.net/browse/TZ-12", body["body"])
        self.assertIn("`feature/TZ-12-<영문-설명>`", body["body"])

    def test_long_title_fits_jira_and_github_limits(self):
        jira = FakeClient({("POST", "/rest/api/2/issue"): {"key": "TZ-12"}})
        jira, github, _ = run("opened", issue("가" * 256), jira)
        self.assertEqual(255, len(jira.calls[0][2]["fields"]["summary"]))
        self.assertEqual(256, len(writes(github)[0][2]["title"]))
        self.assertTrue(writes(github)[0][2]["title"].startswith("[TZ-12] "))

    def test_github_failure_after_creating_ticket_reports_the_key(self):
        jira = FakeClient({("POST", "/rest/api/2/issue"): {"key": "TZ-12"}})
        github = github_with(responses={("PATCH", "/repos/toadzip/toadzip/issues/7"): OSError("HTTP 422")})
        with self.assertRaisesRegex(sync_jira_issue.SyncError, r"TZ-12.*다시 실행하지 말고"):
            run("opened", issue(body=None), jira, github)
        self.assertNotIn("None", jira.calls[0][2]["fields"]["description"])

    def test_skips_issue_that_already_has_a_key(self):
        jira, github, _ = run("opened", issue("[TZ-3] 이미 연결됨"))
        self.assertEqual(([], []), (jira.calls, writes(github)))


class AuthorPermissionTests(unittest.TestCase):
    def test_author_without_write_permission_never_touches_jira_or_github(self):
        for action, title in (("opened", "로그인 오류"), ("closed", "[TZ-12] 남의 티켓"), ("reopened", "[TZ-12] 남의 티켓")):
            for permission in ("read", "none"):
                jira, github, logs = run(action, issue(title), github=github_with(permission))
                self.assertEqual(([], []), (jira.calls, writes(github)), (action, permission))
                self.assertIn("쓰기 권한이 없습니다", logs[-1])

    def test_author_with_write_or_admin_permission_creates_ticket(self):
        for permission in ("write", "admin"):
            jira = FakeClient({("POST", "/rest/api/2/issue"): {"key": "TZ-12"}})
            jira, github, _ = run("opened", issue(), jira, github_with(permission))
            self.assertEqual(("GET", PERMISSION_PATH, None), github.calls[0], permission)
            self.assertEqual("POST", jira.calls[0][0], permission)

    def test_permission_lookup_failure_fails_before_touching_jira(self):
        github = FakeClient({("GET", PERMISSION_PATH): OSError("HTTP 403")})
        jira = FakeClient()
        with self.assertRaises(OSError):
            run("opened", issue(), jira, github)
        self.assertEqual([], jira.calls)


class ClosedAndReopenedTests(unittest.TestCase):
    def test_close_moves_linked_ticket_to_done(self):
        jira, github, _ = run("closed", issue("[TZ-12] 로그인 오류"), linked_jira())
        self.assertEqual(("POST", "/rest/api/2/issue/TZ-12/transitions", {"transition": {"id": "41"}}), jira.calls[-1])
        self.assertEqual([], writes(github))

    def test_reopen_moves_linked_ticket_back_to_todo_not_another_new_category_status(self):
        jira, _, _ = run("reopened", issue("[TZ-12] 로그인 오류"), linked_jira())
        self.assertEqual(("POST", "/rest/api/2/issue/TZ-12/transitions", {"transition": {"id": "11"}}), jira.calls[-1])

    def test_does_not_move_ticket_created_for_another_issue(self):
        jira = linked_jira(description="GitHub 이슈: https://github.com/toadzip/toadzip/issues/70")
        jira, _, logs = run("closed", issue("[TZ-12] 키를 잘못 고침"), jira)
        self.assertFalse([call for call in jira.calls if call[0] == "POST"])
        self.assertIn("이 이슈로 만든 티켓이 아닙니다", logs[-1])

    def test_skips_issue_without_key(self):
        jira, _, _ = run("closed", issue("키 없는 이슈"))
        self.assertEqual([], jira.calls)

    def test_missing_transition_fails_loudly(self):
        jira = linked_jira()
        jira.responses[("GET", "/rest/api/2/issue/TZ-12/transitions")] = {"transitions": []}
        with self.assertRaises(sync_jira_issue.SyncError):
            run("closed", issue("[TZ-12] 로그인 오류"), jira)


class MainTests(unittest.TestCase):
    def test_missing_settings_fail_without_calling_anything(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("sys.stderr"):
            self.assertEqual(1, sync_jira_issue.main())

    def test_http_failure_exits_with_failure(self):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as file:
            json.dump({"action": "opened", "issue": issue()}, file)
        self.addCleanup(Path(file.name).unlink)
        env = {"JIRA_BASE_URL": "https://example.invalid", "JIRA_USER_EMAIL": "bot@example.invalid",
               "JIRA_API_TOKEN": "test-token", "GITHUB_TOKEN": "test-token",
               "GITHUB_REPOSITORY": "toadzip/toadzip", "GITHUB_EVENT_PATH": file.name}
        error = sync_jira_issue.urllib.error.HTTPError("https://example.invalid", 401, "Unauthorized", {}, None)
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("sys.stderr"), \
                mock.patch.object(sync_jira_issue.urllib.request, "urlopen", side_effect=error):
            self.assertEqual(1, sync_jira_issue.main())


class TitleKeyTests(unittest.TestCase):
    def test_reads_only_leading_tz_key(self):
        self.assertEqual("TZ-12", sync_jira_issue.ticket_key("[TZ-12] 제목"))
        for title in ("제목 [TZ-12]", "[TX-12] 제목", "[TZ-0] 제목", "[tz-12] 제목", "[TZ-12]제목"):
            self.assertIsNone(sync_jira_issue.ticket_key(title), title)


if __name__ == "__main__":
    unittest.main()
