# API 커버리지 시각화 시안 10가지 (2026-12-24)
- site/: 게시한 페이지 원본. index.html(틀·색), core.js(셈·화면 이동·상세 창), views-a.js(1 타일 벽 2 노선도 3 관문 4 꽃잎), views-b.js(5 넓이 지도 6 주소 나무 7 동작 표 8 줄 세우기), views-c.js(9 응답 점표 10 직접 채우기), data.js(자동 생성)
- 데이터: `python3 -I build_data.py <spring-petclinic checkout> site/data.js`
  - 실제: baekchangjoon/spring-petclinic b6f9393의 /api/** 17개와 api/*IT.java 35개. 결과 갈래 75가지는 코드를 읽고 build_data.py에 손으로 적었다. 스크립트는 테스트 이름, API 개수, 테스트 35개가 모두 쓰였는지만 확인한다.
  - 가상: 쇼핑몰 API 106개(고정 난수).
- 커버리지 = 코드에 적힌 응답 갈래 중 테스트가 결과를 확인한 비율. 라인·브랜치 커버리지가 아니다. 실측 라인 커버리지(S08 coverage.json)는 저장소에 없다.
- 확인: jsdom이 있는 폴더에서 `node check/check.mjs`(OUT=폴더를 주면 정지 화면용 HTML을 남김). check/shoot.py는 브라우저 없이 그림으로 보는 도구.
