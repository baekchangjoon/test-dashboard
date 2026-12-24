# C 레벨 첫 화면 목업 (보관용)

test-dashboard 첫 화면을 C 레벨용 시각화로 바꾸는 논의(2026-12-23)에서 만든 목업이다. **구현이 아니다.** `site-gen`, `dashboard.yaml`, 게시 경로와 이어져 있지 않고, main의 동작을 바꾸지 않는다.

- 수치는 대부분 **합성 데이터**다: 검증 과제 420개, 검증 미대상 170개, 분류 6개, org 3개(`data/synth.json`, `gen/vdata.py`가 고정 시드로 만든다). 미파악 추정 전체 수(서비스 백엔드 190, 인프라·플랫폼 95)도 예시다.
- `Main`·`Map`·`Ring` 화면만 실제 공개 과제 20개(설계 시안 `docs/superpowers/specs/assets/2026-11-22-dashboard-ui/home.html`의 2026-11-21 값, `data/data.json`)와 레포 태그 예시(`data/tags.json`)를 쓴다.
- 공개 링크(같은 내용): https://claude.ai/artifact/2UzJs6dTV1xqXWTBHW81nW

## 화면

`canvas/project/`의 `*.dc.html`은 Claude 디자인 캔버스 형식이라 브라우저로 바로 열면 그대로 보이지 않는다. 위 공개 링크에서 보거나, 캔버스에 `canvas/project/` 폴더를 올려 연다.

| 파일 | 내용 |
|---|---|
| `P01` | 새 첫 화면. 점 격자 벽(기본) ↔ 지금 대시보드(main의 `home.html.j2`·`app.css` 이식), 분류 상세 6개(트리맵 + 위험·주의 목록), 과제 페이지(main의 `project.html.j2` 구조). 팩터 역추출 지도(고정 템플릿에 실제 예 order-api와 합성 예시), 팩터 조합 보기(고른 화면, 탭 두 개)와 팩터 시각화 시안 10가지(order-api). 화면 이동은 `#/list`, `#/cat/<분류>`, `#/proj/<과제>`, `#/factor/<샘플>`, `#/factors`, `#/views/<시안>` |
| `S01`~`S10` | 수백 개 규모의 대담한 안 10가지 (피드백: 1·3 최선호) |
| `H01`~`H03` | 처음 히트맵을 420개에 적용한 A 그대로, B 요약→펼침, C 밀집 |
| `V01`~`V02` | 범위가 모호할 때의 3상태(검증 / 검증 미대상 / 미파악) 트리맵과 히트맵 |
| `Main`·`Map`·`Ring` | 실제 20개 과제로 그린 첫 제안(태그 카드 + 히트맵, 원 지형도, 품질 링) |

## 다시 만들기

```
mockup/run.sh
```

Python 3과 Node만 쓴다(외부 패키지 없음, `vendor/d3-hierarchy.min.js`는 d3-hierarchy v3.1.2, ISC). `P01`~`V02`, `S01`~`S10`, `H01`~`H03`을 같은 바이트로 다시 만든다. `Main`·`Map`·`Ring`과 `canvas.json`은 손으로 고친 부분이 있어 만든 그대로 둔다(`gen/page*.py`, `viz.py`, `alt.py`, `tags.py`, `build.py`는 참고용).

공통 움직임·반응(호버 강조, 툴팁, 거르기, 숫자 올라가기, 위험 테두리 점멸, 감속 설정 존중)은 `gen/interact.py`에 있다.

## 팩터 역추출 지도 템플릿

`factor-map/`에 있다. AI는 규격에 맞는 데이터만 쓰고, 틀은 고정된다. 쓰는 법과 AI용 지침은 [factor-map/README.md](factor-map/README.md). `order-api` 화면만 실제 테스트(공개 저장소 bbtg의 예제)에서 나온 값이고 나머지는 합성이다.

## 팩터 시각화 시안 10가지

`factor-views/`에 있다. 같은 order-api 데이터를 서로 다른 방식으로 그렸다. 그중 노선도·관문·꽃잎과 직접 조합을 고른 화면(`#/factors`)으로 묶었다. 설명과 확인 방법은 [factor-views/README.md](factor-views/README.md).

## API 커버리지 시각화 시안 10가지

`api-coverage-views/`에 있다(2026-12-24). 과제의 전체 API와 테스트가 확인한 응답 비율을 열 가지로 그렸다. `site/index.html`을 브라우저로 열면 바로 보인다. 위 공개 링크의 목업 화면에는 넣지 않았다. 설명과 확인 방법은 [api-coverage-views/README.md](api-coverage-views/README.md).

## 다음 단계

이 폴더는 2026-12-24까지 만든 목업을 모두 모아 둔 보관본이다. 이 목업들을 한 흐름으로 묶은 데모는 브랜치 `demo/dashboard-v1`의 `demo/`에 있다.

## 구현으로 옮길 때 (제안 문서 요약)

- 1단계: 점 격자 벽 첫 화면, 지금 첫 화면으로 전환(페이지 두 개 `index.html`/`list.html`, JS 없이도 읽힘), 칸 → `projects/<이름>/index.html`, 글자 크기. 새 CSS는 `static/v3`.
- 2단계(결정 필요): 검증 미대상 목록·사유를 둘 곳, 미대상 과제의 크기 출처, 미파악 추정 전체 수의 출처.
