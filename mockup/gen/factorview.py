"""팩터 역추출 지도를 새 첫 화면(P01)의 화면 하나로 끼운다.

factor-map/의 고정 템플릿(css, markup, js)과 샘플 데이터를 그대로 쓴다. 여기서 지도의 모양을 바꾸지 않는다.
"""
import json
import sys
from pathlib import Path

FACTOR_MAP_DIR = Path(__file__).resolve().parent.parent / "factor-map"
sys.path.insert(0, str(FACTOR_MAP_DIR))
import factormap  # noqa: E402

SAMPLES = [("order-api", "order-api (bbtg 생성 테스트)"), ("synthetic-library", "도서 예약 (합성 예시)")]
PARTS = factormap.template_parts()
FONTS = ('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600'
         '&amp;family=Noto+Sans+KR:wght@400;600;700&amp;family=Outfit:wght@600&amp;display=swap">')
# 목업은 밝은 화면만 있어서 지도도 밝은 쪽으로 고정한다.
CSS = PARTS["css"] + "\n.fmap{border:1px solid #d9dfe7}"
ENTRY = ('<button type="button" data-go="factor/order-api" style="font: 700 15px system-ui; min-height: 44px; padding: 0 18px; '
         'border: 1px solid #1d5aa6; border-radius: 999px; background: #ffffff; color: #1d5aa6; cursor: pointer">팩터 역추출 지도 ›</button>')


def views(back_button):
    out = []
    for name, _ in SAMPLES:
        switch = "".join(f'<button type="button" data-go="factor/{n}" data-seg-route="factor/{n}" aria-pressed="false">{label}</button>'
                         for n, label in SAMPLES)
        markup = PARTS["markup"].replace('data-fmap="1"', f'data-fmap="{name}" data-theme="light"', 1)
        out.append(f'''<div data-view="factor/{name}" style="display: none; flex-direction: column; gap: 14px">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px">{back_button}<h1 style="margin: 0; font-size: 24px">팩터 역추출 지도 템플릿</h1><div class="seg" role="group" aria-label="데이터 바꿔 보기">{switch}</div><span style="font-size: 14.5px; color: #5b6676">두 화면은 같은 템플릿에 데이터만 바꿔 넣은 것이다.</span></div>
{markup}
</div>''')
    return "\n".join(out)


def script():
    """P01의 Component에 더할 메서드."""
    data = {name: factormap.derive(json.loads((FACTOR_MAP_DIR / "samples" / f"{name}.json").read_text(encoding="utf-8")))
            for name, _ in SAMPLES}
    return f'''mountFactorMaps(root) {{
{PARTS["js"]}
const maps = {factormap.embed_json(data)};
root.querySelectorAll('[data-fmap]').forEach((el) => {{
mountFactorMap(el, maps[el.getAttribute('data-fmap')]);
// 캔버스가 가로 휠을 가져가므로 넓은 표는 직접 밀고, 더 밀 곳이 있으면 '쓸어서 뒤로'로 넘기지 않는다.
el.addEventListener('wheel', (e) => {{
if (e.ctrlKey || e.metaKey || Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
const box = e.target.closest('.fm-grid,.fm-scroll,pre');
if (!box || box.scrollWidth <= box.clientWidth) return;
const atEnd = e.deltaX < 0 ? box.scrollLeft <= 0 : box.scrollLeft + box.clientWidth >= box.scrollWidth - 1;
if (atEnd) return;
if (e.defaultPrevented) box.scrollLeft += e.deltaMode === 1 ? e.deltaX * 16 : e.deltaX;
e.stopPropagation();
}}, {{ passive: true }});
}});
}}'''
