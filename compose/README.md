# Compose overlay

이 폴더에는 루트의 `compose.yaml`에 덧붙여 쓰는 overlay를 둔다. 단독으로 실행하는 파일(`compose.yaml`, 모니터링 서버의 `compose.monitoring.yaml`, 수동 DB 검증용 `compose.test.yaml`)은 루트에 남긴다. Compose는 첫 번째 `-f` 파일이 있는 폴더를 프로젝트 폴더로 삼아 프로젝트 이름(볼륨·컨테이너 이름), `.env`, 상대 경로를 정한다. 단독 실행 파일을 옮기면 서버의 데이터 볼륨이 새로 만들어진다.

overlay는 항상 `-f compose.yaml -f compose/<overlay>` 순서로 쓴다. overlay 안의 상대 경로와 `extends.file`은 이 폴더가 아니라 저장소 루트 기준으로 풀린다. overlay에서 다른 overlay를 `extends`하지 않는다. `extends`로 끌어온 파일 안의 경로는 그 파일의 폴더(`compose/`) 기준으로 풀려서, 같은 파일을 `-f`로 쓸 때와 결과가 달라진다.
