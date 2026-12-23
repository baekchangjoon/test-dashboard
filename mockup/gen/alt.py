import json
MAP=json.load(open('data/viz_map.json'))['map']; RING=json.load(open('data/viz_ring.json'))['ring']
def nav(cur):
    items=[('Main.dc.html','히트맵'),('Map.dc.html','지형도'),('Ring.dc.html','품질 링')]
    out=[]
    for href,lab in items:
        if href==cur: out.append(f'<span aria-current="page" style="padding: 3px 10px; border-radius: 999px; background: #2a78d6; color: #ffffff; font-weight: 600">{lab}</span>')
        else: out.append(f'<a href="{href}" style="padding: 3px 10px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{lab}</a>')
    return '<nav aria-label="보기 방식" style="display: flex; gap: 4px; font-size: 12.5px">' + ''.join(out) + '</nav>'
json.dump({'Main':nav('Main.dc.html')}, open('data/nav.json','w'), ensure_ascii=False)
def page(fname, title, h, body, extra_css=''):
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0;background:#f4f6f9}}
a{{color:#2a78d6}}a:hover{{color:#1d5aa6}}
{extra_css}
</style>
</helmet>
<div style="box-sizing: border-box; min-height: 100vh; background: #f4f6f9; color: #131a24; font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif; font-size: 14px; line-height: 1.5">
<header style="background: #ffffff; border-bottom: 1px solid #d9dfe7">
<div style="max-width: 1320px; margin: 0 auto; padding: 12px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">
<strong style="font-size: 15px">test-dashboard</strong>
{nav(fname)}
<span style="font-size: 12.5px; color: #6b7686">태그별 · 과제 20개 · 데이터 기준 2026-11-21</span>
<span style="margin-left: auto; font-size: 12px; color: #6e4a00; background: #fbefd3; border-radius: 6px; padding: 3px 10px">목업: 대안 표현 탐색</span>
</div>
</header>
<main style="max-width: 1320px; margin: 0 auto; padding: 20px 24px 48px; display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">
{body}
</main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{h}}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''
def card(title, body):
    return f'<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 6px; font-size: 13px"><b style="font-size: 13.5px">{title}</b>{body}</div>'
def legend_row(sw, text): return f'<div style="display: flex; align-items: center; gap: 8px; color: #465263">{sw}<span>{text}</span></div>'
dot=lambda style: f'<span aria-hidden="true" style="flex: none; width: 14px; height: 14px; border-radius: 50%; {style}"></span>'
sq=lambda style: f'<span aria-hidden="true" style="flex: none; width: 16px; height: 12px; border-radius: 3px; {style}"></span>'
MAP_CSS='''@keyframes dr0{0%,100%{transform:translate(0,0)}50%{transform:translate(1.6px,-2.2px)}}
@keyframes dr1{0%,100%{transform:translate(0,0)}50%{transform:translate(-2px,1.4px)}}
@keyframes spin{to{stroke-dashoffset:-36}}
.drift{animation:dr0 7s ease-in-out infinite}.drift.d1{animation-name:dr1;animation-duration:8s}.drift.d2{animation-duration:9s}.drift.d3{animation-name:dr1;animation-duration:6.5s}
.pulse{animation:spin 3s linear infinite}
@media (prefers-reduced-motion:reduce){.drift,.pulse{animation:none}}'''
map_body=f'''<section aria-label="지형도" style="flex: 999 1 720px; min-width: 0; background: #0e1520; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px">
<h1 style="margin: 0; font-size: 16px; color: #eef3f8">품질 지형도</h1>
<span style="font-size: 12px; color: #8fa0b5">큰 원 = 태그 · 작은 원 = 과제 · 원에 마우스를 올리면 값</span>
</div>
{MAP}
</section>
<aside aria-label="읽는 법" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 12px">
{card("크고 붉은 원부터 보세요", '<span style="color: #465263">품질 도구 묶음에 큰 붉은 원 3개(graph-rag-test-generator, hotspot-analysis, test-impact-analysis)가 모여 있습니다. 셋 다 Sonar 게이트 실패입니다.</span>')}
{card("읽는 법", legend_row(dot("background: #e85656"), "위험") + legend_row(dot("background: #d9a030"), "주의") + legend_row(dot("background: #2aa877"), "양호") + legend_row(dot("border: 1.5px dashed #8490a0"), "측정 없음 또는 코드 줄 수 없음") + legend_row(dot("border: 2px dashed #ff7b7b"), "CI가 나빠지는 중(↓)") + '<span style="color: #6b7686; font-size: 12px">원 크기는 Sonar 코드 줄 수의 제곱근에 비례합니다. 크기 차이를 줄여 작은 과제도 보이게 했습니다.</span>')}
{card("한계", '<span style="color: #465263">면적은 정확히 비교하기 어렵고, 작은 과제 8개는 이름이 원 안에 들어가지 않습니다. 정확한 값은 히트맵 보기에서 확인합니다.</span>')}
</aside>'''
ring_body=f'''<section aria-label="품질 링" style="flex: 999 1 720px; min-width: 0; background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px">
<h1 style="margin: 0; font-size: 16px">품질 링</h1>
<span style="font-size: 12px; color: #6b7686">한 조각 = 과제 하나 · 칸에 마우스를 올리면 값</span>
</div>
<div style="max-width: 860px; width: 100%; margin: 0 auto">{RING}</div>
</section>
<aside aria-label="읽는 법" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 12px">
{card("안쪽에서 바깥으로", '<ol style="margin: 0; padding-left: 18px; color: #465263; display: flex; flex-direction: column; gap: 2px"><li>태그</li><li>과제 상태</li><li>최근 CI</li><li>CI 성공률(30회)</li><li>Sonar 게이트</li><li>취약점</li></ol><span style="color: #6b7686; font-size: 12px">바깥 고리 넷은 상태 판정 규칙에 쓰는 지표만 담았습니다.</span>')}
{card("색", legend_row(sq("background: #cf3d3d"), "위험") + legend_row(sq("background: #e0a030"), "주의") + legend_row(sq("background: #cfe9da"), "양호") + legend_row(sq("border: 1px dashed #b8c0cc"), "값 없음 또는 표본 부족") + legend_row('<span aria-hidden="true" style="flex: none; width: 14px; height: 14px; border-radius: 50%; background: #cf3d3d; color: #ffffff; font-size: 10px; font-weight: 800; text-align: center; line-height: 14px">↓</span>', "CI가 나빠지는 중"))}
{card("한계", '<span style="color: #465263">붉은 칸이 바깥 고리 어디에 몰렸는지는 바로 보이지만, 과제 이름은 고개를 기울여 읽어야 합니다. 과제 수가 40개를 넘으면 조각이 너무 얇아집니다.</span>')}
</aside>'''
open('canvas/project/Map.dc.html','w').write(page('Map.dc.html','test-dashboard 품질 지형도 (목업)',1080,map_body,MAP_CSS))
open('canvas/project/Ring.dc.html','w').write(page('Ring.dc.html','test-dashboard 품질 링 (목업)',1060,ring_body))
print('ok')
