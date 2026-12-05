# 저장소 검사

Git 규칙·Flyway 이력·로컬 HTTPS 구성을 검사합니다. 아래 명령은 저장소 루트에서 실행합니다.

## 도구 안내

| 도구 | 검사와 조건 |
| --- | --- |
| [check-conventions.py](check-conventions.py) | [기여 규칙](../../CONTRIBUTING.md)의 PR 제목·브랜치·병합 대상·Jira 키 일치. 커밋 형식은 경고만 표시 |
| [check-flyway-migrations.py](check-flyway-migrations.py) | 커밋된 Flyway SQL의 버전 중복·낮은 신규 버전·기존 SQL 변경 차단 |
| [test-https.py](test-https.py) | 임시 인증서로 로컬 HTTPS·Nginx 갱신 hook 검사. `--config-only`는 Compose 구성과 hook만 검사 |

## 실행과 한계

```bash
python3 -B tests/ci/test_conventions.py
python3 -B tests/ci/test_flyway_migrations.py
python3 scripts/ci/check-flyway-migrations.py --base-ref origin/develop
```

Flyway 검사 전에 기준 `origin/develop`을 최신으로 가져옵니다. 검사 대상은 작업 파일이 아닌 `HEAD`의 커밋입니다. `db/migration`과 `db/privacy`는 이력이 독립적이므로 각 경로의 최신 버전과 비교합니다. 기존 baseline(`B`)과 일반(`V`) SQL은 수정·삭제·이름 변경을 막으며, 반복(`R__`) SQL은 수정만 허용합니다. 기존 baseline과 일반 SQL이 같은 버전을 사용하는 구조는 허용합니다.

백엔드 CI는 develop 대상 PR의 병합 결과를 PR의 develop 기준 커밋과 비교하며, 그 외 실행은 버전 중복을 검사합니다. develop이 바뀌면 최신 기준으로 검사를 다시 통과하도록 PR을 갱신합니다. 실제 DB 적용 이력이나 SQL 실행 결과를 검증하지 않습니다.

HTTPS 검사의 준비·실행·제약은 [HTTPS 운영](../../docs/operations/https.md)을 따릅니다.
