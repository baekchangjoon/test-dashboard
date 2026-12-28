# 글자 링크 요구사항명세

> 출처: Baek의 2026-12-28 요청 "링크할 수 있는 모든 걸 링크해야 해. 모든 텍스트를 전수 검사하고 적절한 경로를 찾아서 바꾼다".
> 화면별 목록과 글자로 둔 까닭은 `docs/superpowers/specs/2026-12-28-dashboard-links-inventory.md`에 있다.
> 완료 정의: 아래 테스트가 모두 통과하고, `projects.json`과 과제의 상태가 바꾸기 전과 같다.

규약은 `2026-11-22-dashboard-ui-requirements.md` §0과 같다. 번호는 REQ-345에 이어 REQ-346부터 쓴다. 테스트는 `tests/acceptance/test_dashboard_links.py`에 있다.

| REQ | 수용기준 | 레벨 |
|---|---|---|
| REQ-346 주소 | 커밋, 파일과 줄, 비교, CI 실행 목록 주소를 GitHub와 GitLab 모양에 맞게 만든다. 커밋 번호가 아니거나 경로가 없으면 링크가 없다. 글자와 주소는 HTML로 해석되지 않는다 | Unit |
| REQ-347 저장소 주소 | 파이프라인이 `run.json`의 `repository`에 SUT 저장소의 웹 주소와 소스 루트를 남긴다. 로그인 없이 읽히는 저장소만 남기고, 이 PC의 자격 증명은 확인에 쓰지 않는다. 클론 주소의 계정 정보는 버린다. 확인하지 못해도 파이프라인은 멈추지 않는다 | Unit |
| REQ-348 첫 화면 | 결론 문장과 요약 수치는 과제 표를 거르거나 정렬하고, 사유와 값은 그 근거가 있는 자리를 연다. 과제 이름은 과제 페이지를 열고 줄의 나머지는 펼친다. 값이 없는 칸에는 링크가 없다. `projects.json`은 그대로다 | Int |
| REQ-349 과제 페이지 | 파이프라인 과제의 값은 그 실행의 리포트에서 그 값이 있는 자리를, 그 밖의 과제는 CI 실행 목록과 SonarQube를 연다 | Int |
| REQ-350 CI 이력 | 수집기가 이력과 같은 순서로 실행 번호와 주소를 남기고, 칸마다 그 실행을 연다. 주소와 이력이 맞지 않으면 칸만 그린다. 실패한 검사가 하나면 그 검사를, 여럿이면 커밋의 검사 목록을 연다 | Int |
| REQ-351 결과 상세 | 테스트 클래스와 커버리지 파일을 그 커밋의 파일 목록과 견주어, 하나로 정해질 때만 저장소의 파일과 줄을 연다. 파일 목록을 못 읽거나 잘렸으면 글자만 보이고 결과는 그대로다 | Int |
| REQ-352 실행 페이지 | SUT, 커밋, 단계 이름이 링크다. 단계는 그 단계의 리포트를, 리포트가 없으면 단계 기록을 연다 | Int |
| REQ-353 리포트 | 커버리지, Sonar, 방식 비교, det의 이름과 수가 근거(JaCoCo 소스, 저장소의 줄, 규칙 설명, 거른 표)를 연다. 표는 주소의 질의로 거를 수 있다 | Int |
| REQ-354 온톨로지 | 커밋과 SUT의 클래스 이름이 저장소를 연다. 파일 하나로 열리는 성질은 그대로다 | Unit |
| REQ-355 깨진 링크 | 사이트 안 링크가 가리키는 파일과 자리(`#`)가 모두 있다. 링크 안에 링크가 없다 | Int |
| REQ-356 로그인 표시 | SonarQube로 가는 링크에는 자물쇠와 "로그인 필요" 설명이 있고, 화면에 그 뜻을 적는다 | Int |
| REQ-357 예전 자료 | 저장소 주소가 없는 run, 실행별 주소와 Sonar 주소가 없는 스냅숏도 그대로 그려지고 그 링크만 빠진다 | Int |

REQ-356은 `test_req346_macro_escapes_and_marks`와 `test_req349_sonar_values_open_sonar_and_say_login`이, REQ-357은 `test_req350_history_cells_open_their_run`, `test_req349_sonar_values_open_sonar_and_say_login`, `test_req352_run_page`의 예전 자료 경우가 확인한다.

## 언제부터 보이나

- 첫 화면과 과제 페이지: 인덱스를 다시 게시하면 바로 바뀐다(`pipeline/publish-index.sh`).
- CI 이력의 칸, SonarQube 주소: 그때 함께 도는 수집부터 생긴다.
- 결과 상세의 파일과 줄: 이미 읽은 실행은 다시 받지 않으므로 다음 CI 실행부터 생긴다.
- 실행 페이지와 그 아래 리포트: 게시된 run은 바뀌지 않으므로 다음 파이프라인 실행부터다. 예전 run을 가리키는 새 링크는 그 리포트의 맨 위나 표로 가고, 거르기는 되지 않는다.

## 실제 자료로 확인한 것

2026-12-28에 게시된 사이트의 사본(과제 20개, petclinic run 8개)에 공개 GitLab 과제 `test-dashboard/collect-trial`의 실제 수집을 더해 다시 만들었다.

- 사이트 안 링크 4,816개: 새 화면의 링크는 파일과 자리가 모두 있었다. 예전 run을 가리키는 링크 32개는 파일은 있고 자리(`#`)만 없어 그 화면의 맨 위로 간다. 사본에 없는 예전 run과 도구 리포트(JaCoCo, Cucumber, hotspot, TIA)로 가는 주소 170개는 지금 게시된 사이트에서 모두 열렸다.
- GitHub 파일 링크 78개와 비교·커밋 링크: petclinic 저장소에서 그 커밋의 파일과 줄이 있는 것을 확인했다.
- GitLab 링크 14개: 로그인 없이 모두 열렸다.
- 누르는 동작(거르기, 정렬, 탭 이동, TC 상세, det 항목): 브라우저를 흉내 내는 jsdom으로 24가지를 확인했다.

확인하지 못한 것: SonarQube 링크는 로그인 화면까지만 열어 봤고 지표 화면은 보지 못했다. 규칙 설명 주소(`rules.sonarsource.com`)는 이 환경에서 막혀 주소 모양만 맞췄다. 실제 브라우저가 필요한 테스트는 돌리지 못했다.

## 고친 기존 테스트

- `test_dashboard_home.py::test_req111_name_link_expands_with_script` → `test_req111_name_link_opens_project_and_row_expands`: 이름은 과제 페이지를 연다(REQ-348).
- `test_dashboard_home.py`의 결론 문장과 "판정할 수 없습니다" 문장, `test_dashboard_result_pages.py::test_req345_pipeline_project_commit`: 같은 글자에 링크가 붙어 기대값을 고쳤다.
- `test_dashboard_index.py`: 판정에 사유마다의 지표(`metrics`)가 더해졌다.
- `test_unit_detviz.py`: `det.html`의 JSON 블록이 둘(데이터, 링크)이고 렌더 함수가 `run_links`를 받는다.
