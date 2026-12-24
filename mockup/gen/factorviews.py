"""팩터 시각화 시안 10가지를 새 첫 화면(P01)에 끼운다.

그림은 factor-views/의 JS와 CSS, 데이터는 factor-map/samples/order-api.json에서 나온다.
P01의 클래스 이름과 겹치지 않도록 섀도 루트 안에 그린다. 주소는 고른 화면이 #/factors, 시안 비교가 #/views 와 #/views/<시안>.
"""
import json
from pathlib import Path

import factorview

VIEWS_DIR = Path(__file__).resolve().parent.parent / "factor-views"
SAMPLE = VIEWS_DIR.parent / "factor-map" / "samples" / "order-api.json"
# 테스트가 쓴 값이 어떻게 처리되는지(코드와 응답을 읽고 적은 말). 규격에는 자리가 없어 따로 둔다.
OUTCOMES = VIEWS_DIR / "order-api-outcomes.json"
IDS = ["petal", "target", "line", "gate", "ruler", "pair", "mix", "fill", "mirror", "sort"]
# 고른 화면: 첫 탭은 노선도(기본)·관문·꽃잎, 둘째 탭은 늘 직접 조합.
CHOSEN = ["factors"] + [f"factors/{i}" for i in ("line", "gate", "petal", "mix")]
API_NAME = {"create": "주문 생성", "detail": "주문 조회"}
SHORT = dict(shape="요청 형식", headers="인증 헤더", useYn="USE_YN", keyType="KEY_TYPE", partnerStatus="제휴사 상태",
             amount="amount", partnerId="partnerId", phoneForm="phone 암호", phoneValue="phone 값", giftNo="giftNo",
             payment="결제 응답", orderId="order_id", orderStatus="주문 상태", orderAmount="주문 금액", format="format")
ENTRY = (factorview.ENTRY.replace("factor/order-api", "factors").replace("팩터 역추출 지도 ›", "팩터 조합 보기 ›")
         + factorview.ENTRY.replace("factor/order-api", "views").replace("팩터 역추출 지도 ›", "팩터 시각화 10가지 ›"))
# 목업 바탕(#f4f6f9)에 맞춘 색과 여백. 목업은 밝은 화면만 있다.
HOST_CSS = """:host{display:block;color-scheme:light;--bg:#f4f6f9;--card:#ffffff}
.fv{color-scheme:light;font-size:17px}.wrap{padding:0}main{padding:22px 0 40px}.cards a{background:#ffffff}.cards svg{background:#eef2f7}"""


def compact():
    """factor-map이 계산한 결과에서 열 화면이 쓰는 것만 남긴다."""
    outcomes = json.loads(OUTCOMES.read_text(encoding="utf-8"))
    out = []
    for e in factorview.factormap.derive(json.loads(SAMPLE.read_text(encoding="utf-8")))["endpoints"]:
        factors = []
        for f in e["factors"]:
            domain = []
            for v in f["domain"]:
                d = {"id": v["id"], "label": v["label"], "cont": v["cont"], "kind": v["kind"], "exp": v["expect"] or outcomes.get(f'{e["id"]}.{f["id"]}.{v["id"]}', ""), "t": v["relevantTests"]}
                if v["miss"]:
                    d.update(why=v["why"], c=v["verdict"]["cls"], note=v["verdict"]["note"])
                domain.append(d)
            g = {"id": f["id"], "label": f["label"], "s": SHORT[f["id"]], "group": f["group"],
                 "base": max(domain, key=lambda d: len(d["t"]))["id"], "dom": domain}
            if f.get("unknownDomain"):
                g["unk"] = 1
            if f.get("requires"):
                g["req"] = f["requires"]
            factors.append(g)
        tests = [{"n": t["name"], "line": t["line"], "doc": t["doc"], "m": t["moved"], "out": t["outcome"],
                  "v": {f["id"]: t["values"][f["id"]]["v"] for f in e["factors"] if t["values"].get(f["id"], {}).get("relevant")},
                  "stop": (t["stop"] or {}).get("factor")} for t in e["tests"]]
        # 칸: 0 = 함께 시험한 적 없음, 1·3 = 함께 넣을 수 없음, 목록 = 함께 넣은 테스트
        pairs = [{"a": p["fa"], "b": p["fb"], "n": p["feasible"], "k": p["covered"],
                  "c": [c if isinstance(c, int) else (c[1] if c[0] == 0 else c[0]) for c in p["cells"]]} for p in e["pairs"]]
        out.append({"id": e["id"], "name": API_NAME[e["id"]], "title": e["title"], "factors": factors, "tests": tests, "pairs": pairs})
    return out


def views(back_button):
    def one(route):
        return (f'<div data-view="{route}" style="display: none; flex-direction: column; gap: 14px">'
                f'<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px">{back_button}'
                '<span style="font-size: 15px; color: #5b6676">팩터 시각화. 실제 예제(bbtg가 만든 order-api 테스트)의 값이다.</span></div>'
                f'<div data-fviews="{route}"></div></div>')
    return "\n".join(one(r) for r in CHOSEN + ["views"] + [f"views/{i}" for i in IDS])


def script():
    """P01의 Component에 더할 메서드. 화면이 바뀔 때 showFactorViews가 불린다."""
    code = "\n".join((VIEWS_DIR / n).read_text(encoding="utf-8") for n in ("core.js", "views-a.js", "views-b.js", "views-c.js"))
    css = (VIEWS_DIR / "styles.css").read_text(encoding="utf-8") + HOST_CSS
    return f'''makeFactorViews() {{
const FD = {factorview.factormap.embed_json(compact())};
{code}
return App;
}}
showFactorViews(root, scroller, route) {{
const m = /^(views|factors)(?:\\/(.*))?$/.exec(route);
if (!m) {{ if (this.fv) this.fv.stop(); return; }}
const slot = root.querySelector('[data-fviews="' + route + '"]');
if (!slot) return;
if (!this.fv) {{
const host = document.createElement('div'); slot.appendChild(host);
const shadow = host.attachShadow({{ mode: 'open' }});
const style = document.createElement('style'); style.textContent = {json.dumps(css, ensure_ascii=False)};
const box = document.createElement('div'); box.className = 'fv';
shadow.appendChild(style); shadow.appendChild(box);
this.fvHost = host; this.fv = this.makeFactorViews();
this.fv.start({{ root: shadow, box, scroller, go: (r) => this.go(r) }});
}}
if (this.fvHost.parentNode !== slot) slot.appendChild(this.fvHost);
this.fv.open(m[2] || 'home', m[1]);
}}'''
