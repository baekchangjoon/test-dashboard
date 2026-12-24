# 팩터 역추출 지도: 고정 템플릿과 데이터 규격

생성된 테스트를 거꾸로 읽어 팩터·값·빠진 값을 보여 주는 페이지다. **AI는 데이터(JSON)만 쓰고 HTML은 쓰지 않는다.** 그래서 몇 번을 다시 만들어도 틀, UI, 색이 같다.

**고정되는 것은 모양뿐이다.** 팩터 이름, 가능한 값의 목록, 빠진 값의 우선순위와 판정, 문장은 AI가 읽고 정하므로 실행할 때마다 달라질 수 있다. 규격 검사는 데이터가 서로 맞는지만 보고, 추출이 맞았는지는 보지 못한다.

| 파일 | 역할 |
|---|---|
| `template/factor-map.html` | 고정 템플릿. 데이터 자리는 하나뿐이다 |
| `template/template.sha256` | 승인된 템플릿의 해시. 다르면 `render.py`가 `--check`에서도 거절한다 |
| `schema/factor-map.schema.json` | 데이터 규격(JSON Schema). 필드 설명, 허용 값, 최대 글자 수 |
| `render.py`, `factormap.py` | 검사 → 계산(개수, 조합, 닿지 않음) → 조립 |
| `samples/order-api.json` | 실제 예: bbtg가 만든 order-api 테스트 |
| `samples/synthetic-library.json` | 합성 예시(`make_synthetic.py`가 고정 시드로 만든다). 실제 서비스가 아니다 |
| `check/` | 단위 테스트, 모양 검사, 화면 비교 |

## AI 에이전트가 따를 지침

1. `schema/factor-map.schema.json`을 읽고, 막히면 `samples/order-api.json`을 예로 본다.
2. 데이터 파일 **하나만** 새로 쓴다. `template/`, `schema/`, `render.py`, `factormap.py`, `check/`는 고치지 않는다. HTML, CSS, 마크다운을 데이터에 넣지 않는다(글자 그대로 보인다).
3. 개수, 비율, 조합, "빠진 값 N개" 같은 숫자는 쓰지 않는다. 자리가 없거나 거절된다. 화면이 센다.
4. `domain`에는 테스트가 쓴 값과 안 쓴 값을 모두 넣는다. 안 쓴 값에만 `missing`을 쓴다.
5. 근거(`source`)는 실제로 읽은 `경로:줄`만 쓴다. 이름만 보고 짐작한 값은 `how: "name"`으로 표시한다. 돌려 보지 않았으면 `run`은 `null`이다.
6. 같은 대상을 다시 만들 때는 이전 데이터 파일을 먼저 읽고, 뜻이 같은 팩터와 값은 이전 `id`와 `label`을 그대로 쓴다.
7. 검사하고, 문제가 나오면 **데이터만** 고쳐 통과할 때까지 되풀이한다.

```
python3 -m pip install jsonschema        # 처음 한 번
python3 render.py data.json --check      # 문제마다 위치와 고치는 법이 나온다 (--json도 됨)
python3 render.py data.json -o map.html
```

끝난 값: `0` 통과, `1` 데이터 문제(데이터를 고친다), `2` 템플릿이 바뀌었거나 파일을 못 읽음(템플릿을 되돌린다).

## 모양이 유지되는지 검사

```
python3 -m unittest discover -s check    # 검사·계산 규칙
npm install && npm run look              # 모양 검사 (jsdom, 브라우저 없음, 약 20초)
npm run look -- data.json                # 내 데이터도 함께
```

`npm run look`은 샘플 둘과 극단 데이터 둘(가장 작은 것, 모든 글이 최대 길이인 것)을 그려 버튼을 전부 눌러 본 뒤, 데이터 칸을 비운 틀과 CSS가 기준과 같은지, 칸 안에 기준에 없는 부품이 생기지 않았는지 본다. 픽셀은 보지 않는다.

픽셀 비교는 `npm run shots`(Playwright, 데스크톱 밝음·어두움과 휴대폰)로 한다. 글꼴이 환경마다 달라 **기준 그림은 넣어 두지 않았다.** 비교할 환경에서 `npx playwright install chromium && npx playwright test -c check --update-snapshots`로 한 번 만든다. 이 스크립트는 아직 브라우저에서 돌려 보지 않았다.

## 사람이 템플릿을 바꿀 때

`template/factor-map.html`을 고친 뒤 `python3 render.py --accept-template`, `npm run look -- --update`를 돌리고, 바뀐 `template.sha256`과 `look-baseline.json`을 같은 커밋에 넣는다. 데이터 형식이 바뀌면 규격의 `schemaVersion`도 올린다.

## 목업에서 보기

`gen/factorview.py`가 이 템플릿과 샘플 둘을 `P01` 화면에 그대로 끼운다(주소 `#/factor/order-api`, `#/factor/synthetic-library`). 첫 화면의 "팩터 역추출 지도" 버튼으로 들어간다. 목업에서는 밝은 색으로 고정한다.
