import json, html, re
e = html.escape
d = json.load(open('data/data.json')); T = json.load(open('data/tags.json')); ROWS = json.load(open('data/rows.json'))
A = T['assign']; ORDER = {'crit':0,'warn':1,'none':2,'good':3}
src = open('gen/page.py').read()
helmet = re.search(r'<helmet>.*?</helmet>', src, re.S).group(0)
helmet = helmet.replace('summary{cursor:pointer}', 'summary{cursor:pointer;list-style:none}summary::-webkit-details-marker{display:none}\n.tg[open] .car{transform:rotate(90deg)}\n.tagcard{text-decoration:none;color:#131a24}.tagcard:hover{border-color:#2a78d6!important}')
COL = {'crit':'#cf3d3d','warn':'#b97a00','good':'#16855a'}
LAB = {'crit':'위험','warn':'주의','good':'양호','none':'측정 없음'}
def band(c, h=10, labels=False):
    parts=[]
    for lv in ('crit','warn','none','good'):
        k=c.get(lv,0)
        if not k: continue
        if lv=='none': sty=f'background: #ffffff; border: 1.5px dashed #a3acb9; color: #465263'
        else: sty=f'background: {COL[lv]}; color: #ffffff'
        inner = f'{k}' if labels else ''
        parts.append(f'<span title="{LAB[lv]} {k}" style="flex: {k} 1 0; height: {h}px; border-radius: 3px; {sty}; font: 700 11px/{h}px system-ui; text-align: center; box-sizing: border-box">{inner}</span>')
    return f'<div aria-hidden="true" style="display: flex; gap: 2px">{"".join(parts)}</div>'
def pill(text, kind=None):
    if kind=='warn': return f'<b style="background: #fbefd3; color: #6e4a00; border-radius: 5px; padding: 0 6px">{text}</b>'
    if kind=='crit': return f'<b style="background: #fbe3e3; color: #9f2323; border-radius: 5px; padding: 0 6px">{text}</b>'
    return f'<b>{text}</b>'
groups=[]
for tid,label,desc in T['tags']:
    ps=sorted([r for r in d if A[r['name']][0]==tid], key=lambda r:(ORDER[r['st']], r['name'].lower()))
    c={}
    for r in ps: c[r['st']]=c.get(r['st'],0)+1
    n=sum(r['n'] for r in ps); ok=sum(r['ok'] for r in ps); sq=[r for r in ps if r['sq']]
    gf=sum(r['sq']['gate']=='ERROR' for r in sq); vuln=sum(r['sq']['vuln'] for r in sq)
    groups.append(dict(id=tid,label=label,desc=desc,ps=ps,c=c,n=n,ok=ok,sq=len(sq),gf=gf,vuln=vuln,repos=sum(1 for a in A.values() if a[0]==tid)))
groups.sort(key=lambda g:(-g['c'].get('crit',0), -g['c'].get('warn',0), g['label']))
def summary_line(c):
    bits=[f'{LAB[lv]} {c[lv]}' for lv in ('crit','warn','none','good') if c.get(lv)]
    return ' · '.join(bits)
cards=[]
for g in groups:
    rate = g['ok']/g['n'] if g['n'] else None
    ci = pill(f"{rate*100:.1f}%", 'warn' if rate is not None and rate<0.9 else None) if rate is not None else '<b class="dim">—</b>'
    gate = pill(f"{g['sq']-g['gf']} / {g['sq']}", 'crit' if g['gf'] else None)
    vul = pill(str(g['vuln']), 'warn' if g['vuln'] else None)
    worst = 'crit' if g['c'].get('crit') else 'warn' if g['c'].get('warn') else 'good'
    edge = {'crit':'#cf3d3d','warn':'#b97a00','good':'#16855a'}[worst]
    cards.append(f'''<a class="tagcard" href="#tag-{g['id']}" style="background: #ffffff; border: 1px solid #d9dfe7; border-top: 4px solid {edge}; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 2px 8px"><b style="font-size: 15px">{e(g['label'])}</b><span style="font-size: 11.5px; color: #6b7686; white-space: nowrap">과제 {len(g['ps'])} · 레포 {g['repos']}</span></div>
{band(g['c'], 18, True)}
<span style="font-size: 12px; color: #465263">{summary_line(g['c'])}</span>
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; font-size: 11.5px; color: #6b7686; border-top: 1px solid #eef1f5; padding-top: 8px">
<div style="display: flex; flex-direction: column; gap: 2px"><span>CI 성공률</span><span style="font-size: 13.5px; color: #131a24">{ci}</span></div>
<div style="display: flex; flex-direction: column; gap: 2px"><span>게이트 통과</span><span style="font-size: 13.5px; color: #131a24">{gate}</span></div>
<div style="display: flex; flex-direction: column; gap: 2px"><span>취약점</span><span style="font-size: 13.5px; color: #131a24">{vul}</span></div>
</div>
</a>''')
thead = '''<thead><tr>
<th scope="col" style="width: 26%">과제</th>
<th scope="col" style="width: 9%">상태</th>
<th scope="col" style="width: 7.5%">최근 CI</th>
<th scope="col" style="width: 8%">CI 성공률</th>
<th scope="col" style="width: 7.5%">CI 추세</th>
<th scope="col" style="width: 8%">Sonar 게이트</th>
<th scope="col" style="width: 7.5%">취약점</th>
<th scope="col" style="width: 7.5%">버그</th>
<th scope="col" style="width: 9%">커버리지</th>
<th scope="col" style="width: 10%">최근 변경</th>
</tr></thead>'''
secs=[]
for g in groups:
    op = ' open' if g['c'].get('crit') else ''
    rows='\n'.join(ROWS[r['name']] for r in g['ps'])
    secs.append(f'''<details class="tg" id="tag-{g['id']}"{op} style="border: 1px solid #d9dfe7; border-radius: 10px; background: #ffffff">
<summary style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; padding: 10px 14px">
<span class="car" aria-hidden="true" style="color: #6b7686; display: inline-block; width: 12px">▸</span>
<b style="font-size: 14px; min-width: 130px">{e(g['label'])}</b>
<span style="flex: 1 1 160px; max-width: 260px">{band(g['c'], 10)}</span>
<span style="font-size: 12.5px; color: #465263">{summary_line(g['c'])}</span>
<span style="margin-left: auto; font-size: 12px; color: #6b7686">과제 {len(g['ps'])}개 · {e(g['desc'])}</span>
</summary>
<div style="overflow-x: auto; padding: 0 12px 10px">
<table class="hm" style="min-width: 760px">
{thead}
<tbody>
{rows}
</tbody>
</table>
</div>
</details>''')
page = f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>test-dashboard 첫 화면 (태그별 분류 목업)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
{helmet}
<div style="box-sizing: border-box; min-height: 100vh; background: #f4f6f9; color: #131a24; font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif; font-size: 14px; line-height: 1.5">
<header style="background: #ffffff; border-bottom: 1px solid #d9dfe7">
<div style="max-width: 1320px; margin: 0 auto; padding: 12px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">
<strong style="font-size: 15px">test-dashboard</strong>
<nav aria-label="분류 기준" style="display: flex; gap: 4px; font-size: 12.5px">
<span style="padding: 3px 10px; border-radius: 999px; border: 1px dashed #c3cad4; color: #8490a0" title="org 정보가 들어오면 켜집니다">org별 (준비 중)</span>
<span style="padding: 3px 10px; border-radius: 999px; background: #131a24; color: #ffffff; font-weight: 600">태그별</span>
<span style="padding: 3px 10px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263">전체</span>
</nav>
<span style="font-size: 12.5px; color: #6b7686">org baekchangjoon · 과제 20개 · 데이터 기준 2026-11-21</span>
<span style="margin-left: auto; font-size: 12px; color: #6e4a00; background: #fbefd3; border-radius: 6px; padding: 3px 10px">목업: 태그는 임의 분류, 값은 설계 시안의 2026-11-21 데이터</span>
</div>
</header>
<main style="max-width: 1320px; margin: 0 auto; padding: 20px 24px 48px; display: flex; flex-direction: column; gap: 16px">

<section aria-label="전체 상태" style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 14px 18px; display: flex; flex-wrap: wrap; align-items: center; gap: 10px 20px">
<h1 style="margin: 0; font-size: 15px; font-weight: 700">전체</h1>
<div role="img" aria-label="과제 20개: 위험 5, 주의 6, 측정 없음 2, 양호 7" style="flex: 1 1 420px">{band({'crit':5,'warn':6,'none':2,'good':7}, 28, True)}</div>
<span style="font-size: 13px; color: #465263">위험 5개는 모두 <b>품질 도구</b>(3)와 <b>테스트 스위트</b>(2)</span>
</section>

<section aria-label="태그별 요약" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px">
{''.join(cards)}
</section>

<div style="display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">
<section aria-label="태그별 과제" style="flex: 999 1 720px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 6px 16px">
<h2 style="margin: 0; font-size: 15px; font-weight: 700">태그별 과제 × 지표</h2>
<span style="font-size: 12px; color: #5b6676"><b style="color: #0d5c3a">✓</b> 양호 · <b style="color: #9f2323">✕</b> 위험 · <b style="color: #6e4a00">숫자</b> 주의 · ↓↑ 최근 5회 추세 · 파란 진하기는 판정 없음 · ○ 값 없음 · ● 14일 안 변경</span>
</div>
{''.join(secs)}
</section>

<aside aria-label="주목할 곳" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 12px">
<h2 style="margin: 0; font-size: 15px; font-weight: 700">주목할 곳</h2>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; align-items: center; gap: 8px"><span style="width: 24px; height: 24px; border-radius: 6px; background: #fbe3e3; color: #9f2323; font-weight: 700; text-align: center; line-height: 24px">↓</span><b style="font-size: 13px">나빠지는 곳</b></div>
<div style="font-size: 13px"><b>test-impact-analysis</b> <span class="pipe" style="color: #465263; background: #eef1f5">품질 도구</span><br><span style="color: #465263">최근 CI 5회 중 2회 실패 (이전 96%)</span></div>
<div style="font-size: 13px"><b>mock-oauth2-server-poc</b> <span class="pipe" style="color: #465263; background: #eef1f5">테스트 스위트</span><br><span style="color: #465263">최근 CI 5회 중 2회 실패 (이전 100%)</span></div>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; align-items: center; gap: 8px"><span style="width: 24px; height: 24px; border-radius: 6px; background: #fbe3e3; color: #9f2323; font-weight: 700; text-align: center; line-height: 24px">✕</span><b style="font-size: 13px">지금 깨진 곳</b></div>
<div style="font-size: 13px"><b>CEF-Browser-Playwright</b> <span class="pipe" style="color: #465263; background: #eef1f5">테스트 스위트</span><br><span style="color: #465263">기본 브랜치 최신 CI 실패</span></div>
<div style="font-size: 13px"><b>MailosaurDemo</b> <span class="pipe" style="color: #465263; background: #eef1f5">테스트 스위트</span><br><span style="color: #465263">최신 커밋 검사 실패 · 게이트 실패</span></div>
</div>
<div style="background: #ffffff; border: 1.5px dashed #c3cad4; border-radius: 12px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px">
<div style="display: flex; align-items: center; gap: 8px"><span style="width: 24px; height: 24px; border-radius: 6px; background: #e8f0fb; color: #2a63b0; font-weight: 700; text-align: center; line-height: 24px">!</span><b style="font-size: 13px">릴리스 위험</b><span style="margin-left: auto; font-size: 11px; color: #6e4a00; background: #fbefd3; border-radius: 4px; padding: 1px 6px">대리값</span></div>
<div style="font-size: 13px"><b>hotspot-analysis · test-impact-analysis</b> <span class="pipe" style="color: #465263; background: #eef1f5">품질 도구</span><br><span style="color: #465263">최근 14일 안에 바뀐 위험 과제 2개 (둘 다 Sonar 게이트 실패)</span></div>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 12px 14px; font-size: 12.5px; color: #465263; display: flex; flex-direction: column; gap: 4px">
<b style="color: #131a24; font-size: 13px">대시보드 밖 레포 52개</b>
<span>태그는 붙였지만 dashboard.yaml에 등록되지 않아 값이 없습니다. 테스트 대상·샘플 17, 인프라·개인·기타 14, 품질 도구 7, 테스트 스위트 7, AI·개발 생산성 7</span>
</div>
</aside>
</div>
</main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":1240}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''
open('canvas/project/Main.dc.html','w').write(page)
print(len(page))
