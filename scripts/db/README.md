# DB 점검과 전환 도구

개발·운영 DB의 읽기 전용 점검과 명시적인 DB 전환·복원 정리 SQL을 관리합니다. 아래 경로는 저장소 루트 기준입니다.

## 도구 안내

| 도구 | 용도와 실행 조건 |
| --- | --- |
| [check-notification-schema.sh](check-notification-schema.sh) · [SQL](check-notification-schema.sql) | 선택한 환경의 알림 스키마·Flyway 이력을 읽기 전용 점검 |
| [check-privacy-schema.sh](check-privacy-schema.sh) · [SQL](check-privacy-schema.sql) | 개인정보 배포 전후 PRIMARY DB의 폐기된 변경 흔적·독립 Flyway 이력·신규 전용 테이블을 읽기 전용 점검 |
| [flyway-login-constraint-prepare.sql](flyway-login-constraint-prepare.sql) | **DB 변경:** Flyway 이력이 없는 기존 DB의 로그인 식별자 고유 제약 이름을 바꾸어 전환 준비 |
| [flyway-login-constraint-finalize.sql](flyway-login-constraint-finalize.sql) | **DB 변경:** 지정된 Flyway 마이그레이션 성공 후 중복된 기존 고유 제약 제거 |
| [reset-restored-notifications.sql](reset-restored-notifications.sql) | **데이터 삭제:** 격리된 복원 DB의 알림 신청·이메일 설정·미완료 취소 요청 비우기 |

## 실행 전 확인

SQL 파일의 실행 전제와 대상 DB를 확인합니다. 복원 SQL은 기존 알림 자료를 삭제하므로 개인정보 신규 테이블의 배포·파기 절차로 사용하지 않습니다.

알림 점검은 [알림 운영](../../docs/operations/notifications.md), 개인정보 전환은 [배포 순서](../../docs/operations/database/privacy-deployment.md), Flyway 전환은 [마이그레이션 운영](../../docs/operations/database/flyway.md)을 따릅니다. 인증정보를 명령 이력이나 저장소에 남기지 않습니다.
