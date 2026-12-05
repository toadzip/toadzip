#!/usr/bin/env python3
"""Exercise conventions and real Git hooks against disposable repositories, without GitHub."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "scripts/ci/check-conventions.py"
spec = importlib.util.spec_from_file_location("check_conventions", CHECKER)
conventions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(conventions)


class TitleTests(unittest.TestCase):
    def test_accepts_titles_without_an_issue_or_language_restriction(self):
        for title in (
            "feat(auth): 카카오 로그인 콜백 추가",
            "fix: 로그인 오류를 수정한다",
            "docs: explain local setup",
            "refactor: Git 규칙 정리 [TZ-123]",
            "fix: 기존 브랜치 호환 (#698)",
        ):
            self.assertEqual([], conventions.title_errors(title), title)

    def test_rejects_missing_type_or_summary(self):
        for title in ("로그인 추가", "Feat: 로그인 추가", "fix:", "fix:   ", "feat(): 로그인 추가"):
            self.assertTrue(conventions.title_errors(title), title)


class PullRequestTests(unittest.TestCase):
    def test_accepts_migrated_legacy_branch_without_jira_key(self):
        self.assertEqual([], conventions.pr_errors(
            "develop", "fix/698-flaky-condition-nudge-test", "fix: 테스트 안정화 (#698)"))

    def test_accepts_matching_jira_key(self):
        self.assertEqual([], conventions.pr_errors("develop", "feature/TZ-123-login", "[TZ-123] feat(auth): 로그인 추가"))

    def test_requires_exact_jira_key_at_start_of_title(self):
        for title in (
            "feat: 로그인 추가",
            "[TZ-12] feat: 로그인 추가",
            "[TZ-1234] feat: 로그인 추가",
            "[OTHER-123] feat: 로그인 추가",
            "[tz-123] feat: 로그인 추가",
            "feat: [TZ-123] 로그인 추가",
            "feat: 로그인 추가 [TZ-123]",
            "[TZ-123]feat: 로그인 추가",
            "[TZ-123] 로그인 추가",
        ):
            self.assertTrue(conventions.pr_errors("develop", "feature/TZ-123-login", title), title)

    def test_accepts_stacked_pull_request(self):
        self.assertEqual([], conventions.pr_errors(
            "feature/TZ-123-login", "feature/TZ-124-login-error", "[TZ-124] fix(auth): 오류 처리"))

    def test_accepts_stacked_pull_request_onto_legacy_branch(self):
        self.assertEqual([], conventions.pr_errors(
            "fix/698-flaky-condition-nudge-test", "feature/TZ-1-flaky-retry", "[TZ-1] fix: 재시도 정리"))

    def test_rejects_stacked_pull_request_onto_branch_without_key(self):
        self.assertTrue(conventions.pr_errors(
            "refactor/git-conventions", "feature/TZ-124-login-error", "[TZ-124] fix(auth): 오류 처리"))
        self.assertTrue(conventions.pr_errors(
            "hotfix/TZ-123-login", "feature/TZ-124-login-error", "[TZ-124] fix(auth): 오류 처리"))

    def test_accepts_release_without_ticket(self):
        self.assertEqual([], conventions.pr_errors("main", "develop", "chore(release): 운영 반영"))

    def test_rejects_release_to_other_base(self):
        self.assertTrue(conventions.pr_errors("feat/login", "develop", "chore(release): 반영"))

    def test_accepts_hotfix_from_main_and_its_back_merge(self):
        self.assertEqual([], conventions.pr_errors("main", "hotfix/TZ-130-login-crash", "[TZ-130] fix(auth): 로그인 오류 수정"))
        self.assertEqual([], conventions.pr_errors("develop", "main", "chore(release): 핫픽스 develop 반영"))

    def test_rejects_hotfix_to_other_base_and_main_to_other_base(self):
        for base in ("develop", "feature/TZ-123-login"):
            self.assertTrue(conventions.pr_errors(base, "hotfix/TZ-130-login-crash", "[TZ-130] fix: 오류 수정"), base)
        self.assertTrue(conventions.pr_errors("feature/TZ-123-login", "main", "chore(release): 반영"))
        self.assertTrue(conventions.pr_errors("develop", "main", "핫픽스 반영"))
        self.assertTrue(conventions.pr_errors("main", "hotfix/TZ-130-login-crash", "fix: 오류 수정"))

    def test_rejects_invalid_branch_names(self):
        for head in (
            "refactor/git-conventions",
            "feat/TZ-123-login",
            "fix/TZ-123-login",
            "features/TZ-123-login",
            "release/TZ-123-login",
            "feature/login",
            "hotfix/TZ-123",
            "feature/TX-123-login",
            "feature/tz-123-login",
            "feature/TZ-123-Login",
            "feature/login-TZ-123",
            "feat/5-login",
            "fix/698-flaky-test",
            "codex/login",
            "chore-55-db-host",
            "feature/TZ-0-login",
            "feat/TZ-123",
            "feature/TZ-1-login--error",
        ):
            self.assertTrue(conventions.pr_errors("develop", head, "fix: 오류 수정"), head)

    def test_rejects_work_branch_to_main(self):
        self.assertTrue(conventions.pr_errors("main", "feature/TZ-1-convention-check", "[TZ-1] ci: 규칙 검사 정리"))

    def test_commit_format_issues_are_warnings(self):
        self.assertEqual(2, len(conventions.commit_warnings(["fix: typo", "wip", "fix typo"])))


class PullRequestCliTests(unittest.TestCase):
    def run_pr(self, base, head, title, *arguments, cwd=None):
        return subprocess.run(
            [sys.executable, "-B", str(CHECKER), "pr", "--base", base, "--head", head, "--title", title, *arguments],
            cwd=cwd, capture_output=True, text=True,
        )

    def test_branch_without_jira_key_exits_with_failure(self):
        result = self.run_pr("develop", "refactor/git-conventions", "refactor: Git 규칙 정리")
        self.assertEqual(1, result.returncode, result.stdout)
        self.assertIn("TZ-번호", result.stderr)

    def test_valid_jira_pull_request_exits_successfully(self):
        result = self.run_pr("develop", "feature/TZ-123-login", "[TZ-123] feat: 로그인 추가")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("convention check passed", result.stdout)

    def test_invalid_jira_link_or_target_exits_with_failure(self):
        for base, title in (
            ("main", "[TZ-123] feat: 로그인 추가"),
            ("develop", "feat: 로그인 추가"),
            ("develop", "[TZ-12] feat: 로그인 추가"),
        ):
            result = self.run_pr(base, "feature/TZ-123-login", title)
            self.assertEqual(1, result.returncode, result.stdout)
            self.assertIn("convention check failed", result.stderr)

    def test_commit_warnings_do_not_fail_valid_pull_request(self):
        with tempfile.TemporaryDirectory() as folder:
            def git(*args):
                return subprocess.check_output(['git', *args], cwd=folder, text=True).strip()
            git('init', '--quiet')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '--quiet', '--allow-empty', '-m', 'base')
            base = git('rev-parse', 'HEAD')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '--quiet', '--allow-empty', '-m', 'wip')
            result = self.run_pr('develop', 'feature/TZ-1-login', '[TZ-1] feat: 로그인 추가', '--commits', base + '..HEAD', cwd=folder)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertIn('::warning', result.stdout)
            # Release and hotfix back-merge PRs carry other people's commits, so they are not warned.
            result = self.run_pr('develop', 'main', 'chore(release): 핫픽스 develop 반영', '--commits', base + '..HEAD', cwd=folder)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertNotIn('::warning', result.stdout)


class CommitMessageHookTests(unittest.TestCase):
    def run_hook(self, message):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as file:
            file.write(message)
        self.addCleanup(Path(file.name).unlink)
        return subprocess.run([sys.executable, "-B", str(CHECKER), "commit-msg", file.name], capture_output=True, text=True)

    def test_warns_on_first_non_comment_line_without_blocking(self):
        passed = self.run_hook("# 주석\n\nfeat: 로그인 추가\n\n본문\n")
        self.assertEqual((0, ""), (passed.returncode, passed.stderr))
        warned = self.run_hook("wip\n")
        self.assertEqual(0, warned.returncode)
        self.assertIn("convention warning", warned.stderr)

    def test_ignores_git_generated_messages(self):
        for message in ("Merge branch 'develop' into feat/login\n", 'Revert "feat: 로그인 추가"\n', "fixup! feat: 로그인 추가\n"):
            self.assertEqual("", self.run_hook(message).stderr, message)


class GitHookIntegrationTests(unittest.TestCase):
    def test_checkout_preserves_selected_revision_and_commit_warning_is_nonblocking(self):
        with tempfile.TemporaryDirectory() as folder:
            repository = Path(folder)
            def git(*args):
                return subprocess.run(['git', *args], cwd=repository, check=True, capture_output=True, text=True)
            git('init', '--quiet', '-b', 'develop')
            git('config', 'user.name', 'Convention test')
            git('config', 'user.email', 'test@example.invalid')
            git('commit', '--quiet', '--allow-empty', '-m', 'base')
            selected = git('rev-parse', 'HEAD').stdout
            git('commit', '--quiet', '--allow-empty', '-m', 'newer')
            git('branch', 'origin/develop')
            git('reset', '--hard', 'HEAD~1')
            # Exercise the committed hook with its actual relative checker path.
            hooks = repository / '.githooks'
            hooks.mkdir()
            for source in (ROOT / '.githooks').iterdir():
                destination = hooks / source.name
                destination.write_bytes(source.read_bytes())
                destination.chmod(source.stat().st_mode)
            checker = repository / 'scripts/ci/check-conventions.py'
            checker.parent.mkdir(parents=True)
            checker.write_bytes(CHECKER.read_bytes())
            git('config', 'core.hooksPath', '.githooks')
            result = git('switch', '--quiet', '-c', 'feat/login')
            self.assertEqual(selected, git('rev-parse', 'HEAD').stdout)
            self.assertEqual(selected, git('rev-parse', 'develop').stdout)
            self.assertNotIn('convention warning', result.stderr)
            result = git('commit', '--quiet', '--allow-empty', '-m', 'wip')
            self.assertIn('convention warning', result.stderr)
            self.assertEqual('wip', git('log', '-1', '--format=%s').stdout.strip())


if __name__ == "__main__":
    unittest.main()
