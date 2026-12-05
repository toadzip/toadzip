# Contributing

## 작업 관리

작업은 GitHub 이슈로 시작한다. 저장소 쓰기 권한이 있는 사람이 이슈를 열면 [Jira Issue Sync](.github/workflows/jira-issue-sync.yml)가 Jira `TZ` 프로젝트에 같은 작업 티켓을 만들고, 이슈 제목 앞에 `[TZ-123]`을 붙이고, 티켓 링크를 댓글로 남긴다. 진행 상태는 Jira 티켓에서 보고, 변경 내용·검증 결과·코드 리뷰는 GitHub PR에 남긴다.

| 구분 | 위치 | 표기 | 역할 |
| --- | --- | --- | --- |
| 이슈 | GitHub | `#12` | 할 일 접수와 논의 |
| 티켓 | Jira | `TZ-123` | 진행 상태와 보드 |
| PR | GitHub | `#34` | 코드 변경과 리뷰 |

티켓 상태는 다음처럼 바뀐다. 브랜치를 만들면 진행 중, PR을 열면 검토 중, `develop`에 병합하면 검증 중이다(Jira 자동화). 확인이 끝나면 이슈를 닫아 완료로 옮기고, 다시 열면 해야 할 일로 돌아간다. 기본 브랜치는 작업 PR이 향하는 `develop`이다. `Closes #12`를 쓰면 `develop`에 병합되는 순간 이슈가 닫혀 티켓이 검증 중을 건너뛰고 완료로 가므로, PR 본문에는 `Refs #12`를 적고 이슈는 확인한 사람이 닫는다.

Jira에서 직접 만든 티켓과 쓰기 권한이 없는 사람이 연 이슈는 서로 이어지지 않는다. 구성원은 이슈로 작업을 시작하고, 외부 제보는 구성원이 내용을 옮겨 새 이슈로 연다. '계획 안 함'으로 닫은 이슈도 티켓은 완료로 옮겨진다. 연동이 실패하면 job을 다시 실행하지 말고, 로그에 남은 키를 이슈 제목 앞에 직접 붙인다(다시 실행하면 티켓이 또 생긴다). 아래 `TZ-123`은 형식 예시이며 번호를 추측하지 않고 실제 발급된 키를 쓴다.

## 브랜치 생성

| 브랜치 | 용도 | 따는 곳 → 병합 대상 |
| --- | --- | --- |
| `main` | 운영 릴리스, 운영 서버 배포 | — |
| `develop` | 통합 개발, 개발 서버 배포 | 릴리스 때 `main`으로 병합 |
| `feature/TZ-<번호>-<short-description>` | 기능·수정·문서 등 일반 작업 | `develop` → `develop` |
| `hotfix/TZ-<번호>-<short-description>` | 운영 긴급 수정 | `main` → `main`, 병합 뒤 `main`을 `develop`으로 병합 |

브랜치를 만들기 전에 기준 브랜치의 최신 커밋을 명시적으로 가져온다. checkout 훅은 원격 fetch나 merge를 실행하지 않는다.

```bash
git switch develop
git pull --ff-only origin develop
git switch -c feature/TZ-123-eligibility-result
```

작업의 종류(feat·fix·docs 등)는 브랜치가 아니라 커밋과 PR 제목의 타입으로 나타낸다. 설명은 짧은 영문 kebab-case다. Jira 키는 발급된 `TZ-` 키를 대문자 그대로 쓰며, 키 없는 작업 브랜치는 허용하지 않는다. 이전 저장소에서 옮겨 온 `fix/698-flaky-condition-nudge-test` 같은 숫자 브랜치만 병합될 때까지 feature 브랜치로 취급한다. `codex/` 등 도구가 자동으로 붙인 접두어는 쓰지 않는다.

운영에서만 급히 고쳐야 하는 문제는 `main`에서 hotfix 브랜치를 따서 `main`으로 PR을 연다. 병합되면 같은 수정이 다음 릴리스에서 빠지지 않도록 `main` → `develop` PR을 열어 병합한다(예: `chore(release): 핫픽스 develop 반영`). `develop`에 아직 운영에 내보내지 않은 변경이 쌓여 있어도 hotfix는 그 변경 없이 나간다. 역반영 PR이 충돌하면 GitHub 화면에서 풀지 않는다(해결 커밋이 보호된 `main`에 쓰인다). `main`에서 `feature/TZ-<번호>-<설명>` 브랜치를 따서 `develop`을 merge해 충돌을 풀고, 그 브랜치를 `develop`으로 PR한다.

`main`과 `develop`에는 직접 push할 수 없다(브랜치 보호). 작업이 병합되면 작업 브랜치를 삭제하고 다음 작업은 최신 `develop`에서 시작한다.

다른 feature 브랜치를 대상으로 하는 stacked PR도 허용한다. 상위 PR이 병합되면 하위 PR의 대상을 `develop`으로 바꾼다. merge commit은 상위 커밋을 그대로 남기므로 rebase할 필요는 없다. 새 변경만 포함됐는지 다시 확인한다.

## 로컬 작업 자료

개인 메모, 작업 계획·진행 기록, 실험용 코드와 로컬 검증 자료는 저장소 루트의
`.local/`에 보관한다. 각자의 checkout에서 같은 상대 경로를 사용하며, 필요한
하위 폴더만 만든다. 다음은 용도별 예시다.

```text
.local/
├── notes/       # 개인 메모
├── plans/       # 작업 계획·진행 기록
├── prototypes/  # 개인 실험·시안
└── data/        # 로컬 검증 자료
```

`.local/`은 루트 `.gitignore`의 `/.local/` 규칙으로 Git 추적에서 제외한다.
기존 `docs/superpowers/plans/`와 `docs/superpowers/specs/`도 로컬 전용 경로로 유지한다.
이 경로의 파일은 절대 커밋하지 않으며, `.gitignore`를 우회하는 `git add -f`도
사용하지 않는다. 개인 자료의 이동·삭제는 소유자의 명시적인 요청이 있을 때만 한다.
자동 정리 작업도 `.local/`의 자료를 임의로 삭제하지 않는다.

팀이 공유해야 하는 최종 규칙·문서는 관련 서비스·개발 문서에 정리한다.
재현 가능한 테스트·도구와 정식 자산은 해당 프로젝트 경로에 저장하고 커밋한다.
환경 변수와 비밀값은 기존 `.env` 관리 규칙을 따르며, `.local/`을 비밀값 보관
규칙의 대체 수단으로 사용하지 않는다.

이미 추적 중인 파일은 `.gitignore` 추가만으로 추적이 해제되지 않는다.
관련 자료의 추적 해제를 요청받으면 로컬 파일을 보존하고 `git rm --cached`로
추적만 해제한다. 과거 커밋 이력은 재작성하지 않는다.

## 커밋과 PR 제목

PR 제목과 커밋 제목의 형식은 다음과 같다.

```text
<type>: <요약>
<type>(<scope>): <요약>
[JIRA-key] <type>(<scope>): <요약>
```

범위는 변경 영역을 구분할 때만 사용한다. 요약은 변경 결과를 짧고 구체적으로 적고, 언어나 명사형 종결은 검사하지 않는다. 작업 PR 제목 앞에는 Jira 키를 붙인다. 커밋 제목에는 키를 붙이지 않아도 된다.

| 타입 | 사용 시점 |
| --- | --- |
| `feat` | 사용자에게 보이는 새 기능 |
| `fix` | 버그 수정 |
| `docs` | 문서만 변경 |
| `style` | 동작 변경 없는 포맷팅 |
| `refactor` | 동작 변경 없는 코드 구조 개선 |
| `test` | 테스트 |
| `build` | 빌드 시스템 또는 의존성 변경 |
| `ci` | CI/CD 설정 |
| `chore` | 유지 보수 작업 |

예시:

```text
refactor: Git 규칙과 스크립트 배치 정리
[TZ-123] feat(eligibility): 신청자격 결과 표시
[TZ-124] fix(auth): 로그인 실패 처리
```

Jira 키가 포함된 브랜치의 PR 제목은 **같은 키를 대괄호로 감싸 맨 앞에** 붙인다. 이슈 제목과 같은 자리라 목록에서 키로 바로 찾을 수 있다. 예를 들어 `feature/TZ-123-eligibility-result`의 PR 제목에는 `[TZ-123]`이 필요하다. 이전 저장소에서 옮겨 온 숫자 브랜치에는 키를 요구하지 않는다.

작업 중 커밋은 리뷰 가능한 크기로 나눈다. merge commit으로 병합하므로 작업 커밋도 `develop` 이력에 그대로 남는다. 그래서 `wip`, `fix typo` 같은 커밋은 PR을 올리기 전에 의미 있는 단위로 정리한다. 커밋 형식이 달라도 병합을 막지 않고 경고만 표시한다. 개별 커밋을 Jira에서 추적해야 할 때만 커밋에도 키를 넣는다. PR 단위의 제목과 Jira 연결은 PR과 병합 커밋에서 확인한다.

## 자동 검사

[`scripts/ci/check-conventions.py`](scripts/ci/check-conventions.py)가 규칙을 검사한다.

- **PR**: [Convention Check](.github/workflows/convention-check.yml)가 PR 제목·브랜치 이름(`TZ-` 키 포함)·병합 대상·브랜치와 PR의 Jira 키 일치를 검사한다. 포함 커밋의 형식은 경고만 남긴다.
- **로컬 선택 훅**: `commit-msg`가 잘못된 제목을 알려 주며 커밋은 막지 않는다. Git이 생성한 merge·revert·fixup 메시지는 검사하지 않는다.

Python 3가 필요하며 로컬 훅은 checkout마다 직접 켠다.

```bash
git config core.hooksPath .githooks
python3 -B tests/ci/test_conventions.py
```

## PR 작성과 병합

[PR 템플릿](.github/PULL_REQUEST_TEMPLATE.md)에 목적·변경 결과·검증을 적는다. 작업 PR에는 이슈 번호(`Refs #12`)를 적는다. 티켓은 PR 제목 앞의 `[TZ-123]`으로 이어지므로 본문에 따로 적지 않는다.

PR 하나는 독립적으로 검증하고 되돌릴 수 있는 변경 하나를 담는다. 관련 검증을 통과하고 리뷰를 받은 뒤 병합한다.

| PR | 병합 방식 | 남기는 이력 |
| --- | --- | --- |
| `feature/*` → `develop` 또는 상위 feature 브랜치 | Create a merge commit | 작업 커밋과 병합 지점 보존 |
| `develop` → `main` | Create a merge commit | 통합 이력과 릴리스 병합 지점 보존 |
| `hotfix/*` → `main` | Create a merge commit | 긴급 수정과 병합 지점 보존 |
| `main` → `develop` | Create a merge commit | hotfix를 개발 이력에 되돌려 넣음 |

릴리스 PR(`develop` → `main`)과 hotfix 역반영 PR(`main` → `develop`)에는 개별 Jira 키를 요구하지 않는다. 예: `chore(release): develop 변경사항 운영 반영`.

모든 PR은 merge commit으로 병합한다. 저장소 설정은 merge commit만 허용하고(squash·rebase merge 끔), 병합 커밋 제목은 PR 제목, 본문은 PR 본문을 쓴다. 병합한 작업을 되돌릴 때는 병합 커밋을 `git revert -m 1 <병합 커밋>`으로 되돌린다. `main`·`develop`은 GitHub 저장소 규칙(ruleset `protect-main-develop`)으로 보호한다. 두 브랜치는 PR로만 바꿀 수 있고 강제 push와 삭제가 막히며, merge commit만 허용한다. 병합 전에 Convention Check·Backend Check·Frontend Check가 통과해야 하고 리뷰 대화는 모두 해결돼야 한다. 쓰기 권한자가 한 명이라 필수 승인 수는 0이며, 쓰기 권한자가 둘 이상이 되면 1로 올린다. 관리자도 규칙을 건너뛸 수 없다.

## 테스트 및 검증

PR을 생성하기 전에 변경 사항과 관련된 테스트를 실행한다. 백엔드 코드를 변경한 경우 Docker를 실행한 상태에서
다음 명령어로 전체 테스트를 실행한다. Testcontainers가 테스트용 PostgreSQL을 자동으로 기동하고 정리한다.

```bash
cd backend
./gradlew test --rerun check --build-cache
cd ..
```

IDE에서도 Docker가 실행 중이면 테스트를 바로 실행할 수 있다. DB 컨테이너를 수동으로 띄울 필요는 없다.
접속 정보와 DB 격리 기준은 [테스트 전략](docs/development/backend/testing.md)을 따른다.

기능이나 API 동작을 변경한 경우 관련 시나리오를 직접 확인한다. 실행한 테스트와 검증 결과는 PR 템플릿의 `검증 결과`에 작성한다. 검증하지 못한 항목이 있다면 그 사유를 함께 작성한다.

## 코드 컨벤션

백엔드 코드는 [Backend Code Convention](backend/CODE_CONVENTION.md)을 따른다.

## 문서 작성

문서를 추가·수정할 때는 [문서 작성·관리 규칙](docs/development/documentation.md)에 따라 배치와 README 형식, 중복·링크·실행 조건을 확인한다.
