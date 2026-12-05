#!/usr/bin/env python3
"""Mirror a GitHub issue to a Jira TZ ticket: create it on open, move it on close and reopen."""
import base64
import json
import os
import re
import sys
import urllib.request

PROJECT_KEY = "TZ"
TASK_ISSUE_TYPE_ID = "10003"  # TZ 프로젝트의 '작업'
DONE_STATUS = "완료"
TODO_STATUS = "해야 할 일"
# 공개 저장소라 쓰기 권한이 없는 사람이 연 이슈로는 티켓을 만들거나 옮기지 않는다.
# author_association은 조직 멤버십이 비공개면 CONTRIBUTOR로 와서 저장소 권한을 직접 묻는다.
TRUSTED_PERMISSIONS = {"admin", "write"}
JIRA_SUMMARY_LIMIT = 255
GITHUB_TITLE_LIMIT = 256
TITLE_KEY = re.compile(rf"^\[(?P<key>{PROJECT_KEY}-[1-9][0-9]*)\] ")


class SyncError(Exception):
    pass


class Client:
    """Small JSON-over-HTTP client; tests replace send()."""

    def __init__(self, base_url, headers):
        self.base_url = base_url.rstrip("/")
        self.headers = headers

    def request(self, method, path, body=None):
        return self.send(method, self.base_url + path, body)

    def send(self, method, url, body):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(url, data=data, method=method, headers={
            "Accept": "application/json", "Content-Type": "application/json", **self.headers})
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = response.read()
        return json.loads(payload) if payload else None


def jira_client(base_url, email, token):
    credentials = base64.b64encode(f"{email}:{token}".encode()).decode()
    return Client(base_url, {"Authorization": f"Basic {credentials}"})


def github_client(token):
    return Client("https://api.github.com", {
        "Authorization": f"Bearer {token}", "X-GitHub-Api-Version": "2022-11-28"})


def ticket_key(title):
    match = TITLE_KEY.match(title)
    return match.group("key") if match else None


def source_line(issue):
    return f"GitHub 이슈: {issue['html_url']}"


def sync(event, jira, github, repository, jira_url, log=print):
    action = event["action"]
    issue = event["issue"]
    author = issue["user"]["login"]
    permission = github.request("GET", f"/repos/{repository}/collaborators/{author}/permission")["permission"]
    if permission not in TRUSTED_PERMISSIONS:
        log(f"건너뜀: {author}는 저장소 쓰기 권한이 없습니다({permission}).")
        return
    if action == "opened":
        open_ticket(issue, jira, github, repository, jira_url, log)
    elif action == "closed":
        move_ticket(issue, jira, DONE_STATUS, log)
    elif action == "reopened":
        move_ticket(issue, jira, TODO_STATUS, log)


def open_ticket(issue, jira, github, repository, jira_url, log):
    if ticket_key(issue["title"]):
        log("건너뜀: 이슈 제목에 이미 Jira 키가 있습니다.")
        return
    created = jira.request("POST", "/rest/api/2/issue", {"fields": {
        "project": {"key": PROJECT_KEY},
        "issuetype": {"id": TASK_ISSUE_TYPE_ID},
        "summary": issue["title"][:JIRA_SUMMARY_LIMIT],
        "description": f"{source_line(issue)}\n\n{issue.get('body') or ''}",
    }})
    key = created["key"]
    log(f"{key}를 만들었습니다.")
    path = f"/repos/{repository}/issues/{issue['number']}"
    try:
        github.request("PATCH", path, {"title": f"[{key}] {issue['title']}"[:GITHUB_TITLE_LIMIT]})
        github.request("POST", f"{path}/comments", {"body": (
            f"Jira 티켓 [{key}]({jira_url.rstrip('/')}/browse/{key})를 만들었습니다.\n\n"
            f"브랜치는 `feature/{key}-<영문-설명>`(운영 긴급 수정은 `hotfix/{key}-<영문-설명>`), "
            f"PR 제목 앞에는 `[{key}]`를 붙입니다.")})
    except OSError as error:
        # 다시 실행하면 티켓이 또 생기므로, 만든 키를 남겨 손으로 이슈 제목에 붙이게 한다.
        raise SyncError(f"{key}를 만들었지만 이슈에 반영하지 못했습니다. 다시 실행하지 말고 "
                        f"이슈 제목 앞에 [{key}]가 없으면 직접 붙이세요: {error}") from error


def move_ticket(issue, jira, status, log):
    key = ticket_key(issue["title"])
    if not key:
        log("건너뜀: 이슈 제목에 Jira 키가 없습니다.")
        return
    # 제목의 키를 잘못 고쳐도 다른 티켓을 옮기지 않도록, 이 이슈로 만든 티켓인지 확인한다.
    ticket = jira.request("GET", f"/rest/api/2/issue/{key}?fields=description")
    if source_line(issue) not in (ticket["fields"].get("description") or "").splitlines():
        log(f"건너뜀: {key}는 이 이슈로 만든 티켓이 아닙니다.")
        return
    transitions = jira.request("GET", f"/rest/api/2/issue/{key}/transitions")["transitions"]
    transition = next((t for t in transitions if t["to"]["name"] == status), None)
    if transition is None:
        raise SyncError(f"{key}를 '{status}'로 옮길 수 있는 전환이 없습니다.")
    jira.request("POST", f"/rest/api/2/issue/{key}/transitions", {"transition": {"id": transition["id"]}})
    log(f"{key}를 '{status}'로 옮겼습니다.")


def main():
    names = ("JIRA_BASE_URL", "JIRA_USER_EMAIL", "JIRA_API_TOKEN", "GITHUB_TOKEN", "GITHUB_REPOSITORY", "GITHUB_EVENT_PATH")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        print(f"필요한 값이 없습니다: {', '.join(missing)}", file=sys.stderr)
        return 1
    env = os.environ
    with open(env["GITHUB_EVENT_PATH"], encoding="utf-8") as file:
        event = json.load(file)
    try:
        sync(event,
             jira_client(env["JIRA_BASE_URL"], env["JIRA_USER_EMAIL"], env["JIRA_API_TOKEN"]),
             github_client(env["GITHUB_TOKEN"]),
             env["GITHUB_REPOSITORY"], env["JIRA_BASE_URL"])
    except (SyncError, OSError) as error:
        print(f"Jira 연동 실패: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
