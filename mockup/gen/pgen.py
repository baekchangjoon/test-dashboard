import json, html, re, hashlib, sys
sys.path.insert(0,'gen')
from interact import CSS as ICSS, JS as IJS
import factorview
import factorviews
e=html.escape
S=json.load(open('data/synth.json')); P=S['projects']; TL=dict(S['tags']); ORGS=dict(S['orgs'])
V=json.load(open('data/vdata.json')); U=V['U']; EST=V['EST']
LTA=json.load(open('data/plyt.json'))
tags=[t[0] for t in S['tags']]
ORD={'crit':0,'warn':1,'none':2,'good':3}; SL={'crit':'위험','warn':'주의','good':'양호','none':'측정 없음','unv':'검증 미대상'}
for p in P:
    h=int(hashlib.md5(p['name'].encode()).hexdigest()[:6],16)
    p['cov']=None if p['st']=='none' else (0.0 if h%5==0 else round((h%950)/10,1))
    # 30-run history, deterministic
    if p['n']:
        fails=p['n']-p['ok']; hist=[True]*p['n']
        for k in range(fails): hist[(h>>k)%max(1,p['n']-1)]=False
        if p['lastfail']: hist[-1]=False
        p['hist']=hist[-30:]
    else: p['hist']=[]
def reasons(p):
    r=[]
    if p['gate']=='ERROR': r.append('Sonar 품질 게이트 실패')
    if p['lastfail']: r.append('기본 브랜치의 최근 CI 실패')
    if p['check']: r.append('최신 커밋의 검사 실패: build')
    if p['n']>=5 and p['rate']<0.9: r.append(f"최근 CI {p['n']}회 중 {p['n']-p['ok']}회 실패")
    if p['vuln']: r.append(f"Sonar 취약점 {p['vuln']}건")
    return r
def kf(n): return '크기 미상' if not n else (f'{n/1000:.0f}k줄' if n>=10000 else f'{n/1000:.1f}k줄')
def tipv(p):
    r=reasons(p)
    return f"{p['name']} · {TL[p['tag']]} · {ORGS[p['org']]}\n{SL[p['st']]}" + (f" · {' · '.join(r)}" if r else '') + f"\n{kf(p.get('ncloc'))} · 눌러서 과제 페이지로"
def tipu(u): return f"{u['name']} · {TL[u['tag']]} · {ORGS[u['org']]}\n검증 미대상 · {u['reasonl']}\n{kf(u['ncloc'])} · 과제 페이지 없음"
# ---------- scope main app.css ----------
RAW=open('../site-gen/td/site/static/v2/app.css').read()
RAW=re.sub(r'/\*.*?\*/','',RAW,flags=re.S)
def scope_sel(sel):
    sel=sel.strip()
    if not sel: return None
    if sel.startswith('html:not(.js)'): return None
    sel=sel.replace('.js ','')
    if sel in (':root','body','html'): return '.mainv'
    if sel.startswith('main.wrap'): return '.mainv .mmain'+sel[len('main.wrap'):]
    if sel.startswith('body '): sel=sel[5:]
    return '.mainv '+sel
def scope_block(css):
    out=[]; i=0
    while i<len(css):
        j=css.find('{',i)
        if j<0: break
        head=css[i:j].strip()
        if head.startswith('@media') or head.startswith('@supports'):
            depth=1; k=j+1
            while depth and k<len(css):
                if css[k]=='{': depth+=1
                elif css[k]=='}': depth-=1
                k+=1
            out.append(head+'{'+scope_block(css[j+1:k-1])+'}'); i=k; continue
        if head.startswith('@keyframes'):
            depth=1; k=j+1
            while depth and k<len(css):
                if css[k]=='{': depth+=1
                elif css[k]=='}': depth-=1
                k+=1
            out.append(css[i:k]); i=k; continue
        k=css.find('}',j); body=css[j+1:k]
        sels=[scope_sel(s) for s in head.split(',')]; sels=[s for s in sels if s]
        if sels: out.append(','.join(sels)+'{'+body+'}')
        i=k+1
    return ''.join(out)
MAINCSS=re.sub(r'@media \(prefers-color-scheme:dark\)\{.*?\}\}','',scope_block(RAW),count=1,flags=re.S)+'.mainv{zoom:1.15;background:var(--bg);color:var(--ink);font:14px/1.55 "Pretendard","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif;border-radius:14px;overflow:hidden;border:1px solid var(--line)}@media (max-width:600px){.mainv{zoom:1}}'
# ---------- page shell (bigger) ----------
def nav(cur):
    src=open('gen/heatpages.py').read()
    a=['<nav aria-label="보기" style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px; font-size: 14px">']
    for f,l in (('P01.dc.html','새 첫 화면'),):
        if f==cur: a.append(f'<span aria-current="page" style="padding: 4px 12px; border-radius: 999px; background: #2a78d6; color: #ffffff; font-weight: 700">{l}</span>')
        else: a.append(f'<a href="{f}" style="padding: 4px 12px; border-radius: 999px; border: 1px solid #c3cad4; color: #465263; text-decoration: none">{l}</a>')
    a.append('<span style="color: #6b7686; margin-left: 8px">이전 비교안:</span><a href="S01.dc.html" style="padding: 4px 12px; border-radius: 999px; border: 1px solid #c3cad4; color: #465263; text-decoration: none">10안</a><a href="H02.dc.html" style="padding: 4px 12px; border-radius: 999px; border: 1px solid #c3cad4; color: #465263; text-decoration: none">히트맵</a><a href="V01.dc.html" style="padding: 4px 12px; border-radius: 999px; border: 1px solid #c3cad4; color: #465263; text-decoration: none">범위 모호</a>')
    a.append('</nav>'); return ''.join(a)
PCSS='''body{margin:0;background:#f4f6f9}
a{color:#1d5aa6}
.pg{font-size:16px;line-height:1.55}
.seg{display:inline-flex;border:1px solid #8490a0;border-radius:999px;overflow:hidden}
.seg button{font:600 15px system-ui;min-height:44px;padding:0 18px;border:0;background:#ffffff;color:#465263;cursor:pointer}
.seg button[aria-pressed="true"]{background:#131a24;color:#ffffff}
.viz:not(.t-main) .only-main{display:none}.viz.t-main .no-main{display:none}
.chipb{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:0 14px;border-radius:999px;border:1px solid #c3cad4;background:#ffffff;font-size:15px;color:#2b3542}
.chipb.fl,.chipb[aria-pressed="true"]{border-color:#131a24}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px;width:100%}
.ccard{background:#ffffff;border:1px solid #d9dfe7;border-radius:14px;padding:14px 16px;display:flex;flex-direction:column;gap:8px;min-width:0}
.dots{display:flex;flex-wrap:wrap;gap:4px}
.dt{display:block;width:22px;height:22px;border-radius:5px;box-sizing:border-box}
.d-crit{background:#d93a3a;border:2px solid #7a1414}.d-warn{background:#e3a52c}.d-good{background:#a9d5bd}.d-none{background:#ffffff;border:1.5px dashed #8490a0}
.d-unv{background:repeating-linear-gradient(135deg,#f1f3f6 0 3px,#cfd6df 3px 5px);border:1px solid #9aa3af}
.viz .dt.hl,.viz .tile.hl{outline:3px solid #131a24;outline-offset:1px;z-index:2}
.ringb2{animation:ring2 2.6s ease-in-out infinite}
@keyframes ring2{0%,100%{box-shadow:0 0 0 0 rgba(207,61,61,0)}50%{box-shadow:0 0 0 3px rgba(207,61,61,.35)}}
.tm{position:relative;width:100%;aspect-ratio:1000/620;min-height:320px}
.viz [data-go]{cursor:pointer}
.tile{position:absolute;box-sizing:border-box;border-radius:3px;overflow:hidden;font-size:13px;line-height:1.25;padding:3px 5px;text-decoration:none;color:#131a24;white-space:nowrap;text-overflow:ellipsis}
.big{font-size:17px}
.tbl{border-collapse:collapse;width:100%;font-size:15px}
.tbl th{font-size:13px;color:#5b6676;text-align:left;font-weight:600;padding:8px;border-bottom:1px solid #d9dfe7;white-space:nowrap}
.tbl td{padding:9px 8px;border-bottom:1px solid #eef1f5;white-space:nowrap}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-size:13px;font-weight:700}
.szb{display:inline-block;width:80px;height:9px;border-radius:5px;background:#eef1f5;vertical-align:middle;position:relative;overflow:hidden}
.szb i{position:absolute;left:0;top:0;bottom:0;background:#5b6676;border-radius:5px}
.szb.unk{background:none;border:1px dashed #9aa3af}
details>summary{list-style:none;cursor:pointer}details>summary::-webkit-details-marker{display:none}
details[open]>summary .car{transform:rotate(90deg)}.car{display:inline-block;transition:transform .2s}
@media (max-width:600px){.pg{font-size:16px}.dt{width:24px;height:24px}.cards{grid-template-columns:1fr}.seg button{padding:0 12px}}
@media (prefers-reduced-motion:reduce){.ringb2{animation:none!important}}
'''
MOUNT_AT='componentDidMount() {\nconst root = this.root;\nif (!root) return;\n'
assert IJS.count(MOUNT_AT)==1 and IJS.count('componentWillUnmount() {')==1
PJS=IJS.replace(MOUNT_AT,MOUNT_AT+'this.mountFactorMaps(root);\n').replace('componentWillUnmount() {',factorview.script()+'\n'+factorviews.script()+'\ncomponentWillUnmount() {\nif (this.fv) this.fv.end();')
# 화면이 보인 다음, 스크롤 위치를 되돌리기 전에 시안을 그린다.
SHOW_AT='if (scroller) scroller.scrollTop = pos[this.cur] || 0;'
assert PJS.count(SHOW_AT)==1
PJS=PJS.replace(SHOW_AT,'this.showFactorViews(root, scroller, actual);\n'+SHOW_AT)
def page(k,title,h,body,extra_css=''):
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>{title} (목업)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{factorview.FONTS}
<style>
{PCSS}
{ICSS}
.viz [data-k]{{transition:opacity .2s}}
.viz.filt .mainv tr.proj[data-k]:not(.fl){{display:none}}
.ent.ringb2{{animation:pop .55s cubic-bezier(.2,.8,.2,1) backwards,ring2 2.6s ease-in-out .9s infinite}}
{extra_css}
{factorview.CSS}
</style>
</helmet>
<div class="pg" data-scroller="1" style="box-sizing: border-box; height: 100vh; overflow-y: auto; overscroll-behavior-y: contain; background: #f4f6f9; color: #131a24; font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif">
<header style="background: #ffffff; border-bottom: 1px solid #d9dfe7">
<div style="max-width: 1320px; margin: 0 auto; padding: 12px 20px; display: flex; flex-wrap: wrap; align-items: center; gap: 10px 18px">
<strong style="font-size: 18px">test-dashboard</strong>
{nav(k)}
<span style="margin-left: auto; font-size: 14px; color: #6e4a00; background: #fbefd3; border-radius: 6px; padding: 4px 12px">합성 데이터: 검증 420 · 검증 미대상 170</span>
</div>
</header>
<main ref="{{{{ setRoot }}}}" class="viz" style="max-width: 1320px; margin: 0 auto; padding: 20px 20px 56px; display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">
<div class="tipbox" data-tipbox="1" aria-hidden="true" style="font-size: 14px; max-width: 320px"></div>
{body}
</main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{h}}}}}'>
{PJS}
</script>
</body>
</html>
'''
def counts(t):
    vs=[p for p in P if p['tag']==t]; us=[u for u in U if u['tag']==t]
    return vs,us,{k:sum(1 for p in vs if p['st']==k) for k in ORD}
def scopeline(t):
    vs,us,c=counts(t); n=len(vs)+len(us)
    return f'파악 {n} · 검증 {len(vs)} · 미대상 {len(us)} · ' + (f'추정 전체 약 {EST[t]}' if EST[t] else '전체 규모 모름')
def chip(key,lab,sw=''): return f'<span class="chipb" data-ft="{key}" data-hk="{key}" data-ftlabel="{lab}">{sw}{lab}</span>'
def sw(cls): return f'<i class="dt {cls}" style="width: 16px; height: 16px; display: inline-block"></i>'
CHIPS=f'''<div style="display: flex; flex-wrap: wrap; gap: 8px; align-items: center">{chip("st:crit","위험",sw("d-crit"))}{chip("st:warn","주의",sw("d-warn"))}{chip("st:good","양호",sw("d-good"))}{chip("st:none","측정 없음",sw("d-none"))}{chip("st:unv","검증 미대상",sw("d-unv"))}<span style="width: 8px"></span>{chip("org:org-a","org A")}{chip("org:org-b","org B")}{chip("org:org-c","org C")}<button type="button" class="fbadge" data-clearfilter="1" style="display: none; font-size: 15px; min-height: 40px; padding: 0 14px"></button></div>'''
KPI='''<div style="display: flex; flex-wrap: wrap; gap: 6px 22px; align-items: baseline; font-size: 16px; color: #465263"><span>위험 <b class="big" style="color: #9f2323; font-size: 26px" data-count="33">33</b></span><span>주의 <b style="color: #9a6a00; font-size: 26px" data-count="73">73</b></span><span>검증 <b style="font-size: 22px; color: #131a24" data-count="420">420</b></span><span>미대상 <b style="font-size: 22px; color: #5b6676" data-count="170">170</b></span><span>파악 <b style="font-size: 22px; color: #131a24" data-count="590">590</b></span></div>'''
import math
def pct(x,d=0): return f'{x*100:.{d}f}%'
def pj(p):
    r=reasons(p)
    f=[p['name'],SL[p['st']],' · '.join(r) if r else '판정 규칙에 걸린 항목이 없습니다',f"{TL[p['tag']]} · {ORGS[p['org']]} (합성 과제)",
       pct(p['rate']) if p['n'] else '—', f"{p['ok']} / {p['n']}회" if p['n'] else '', '연결 없음' if p['gate'] is None else ('실패' if p['gate']=='ERROR' else '통과'),
       '측정 없음' if p['cov'] is None else f"{p['cov']:.1f}%", '—' if p['gate'] is None else str(p['vuln']), '—' if p['gate'] is None else str(p['bugs'] or 0),
       ''.join('1' if o else '0' for o in p['hist']), p['st']]
    return e('|'.join(x.replace('|','/') for x in f))
GOP=lambda n: f'data-go="proj/{e(n)}"'
cards=[]
for t in tags:
    vs,us,c=counts(t)
    vs=sorted(vs,key=lambda p:(ORD[p['st']],p['name'])); us=sorted(us,key=lambda u:u['name'])
    dots=[]
    for i,p in enumerate(vs):
        bl=' ringb2' if p['st']=='crit' else ''
        dots.append(f'<a role="link" tabindex="0" {GOP(p["name"])} data-pj="{pj(p)}" class="dt d-{p["st"]} ent{bl}" style="animation-delay: {i*4}ms{", 900ms" if bl else ""}" data-k="p:{e(p["name"])} tag:{t} st:{p["st"]} org:{p["org"]} v:yes" data-tip="{e(tipv(p))}" aria-label="{e(p["name"])} {SL[p["st"]]}"></a>')
    udots=''.join(f'<span class="dt d-unv ent" style="animation-delay: {(len(vs)+i)*4}ms" data-k="p:{e(u["name"])} tag:{t} st:unv org:{u["org"]} v:no r:{u["reason"]}" data-tip="{e(tipu(u))}"></span>' for i,u in enumerate(us))
    cards.append(f"""<section class="ccard" aria-label="{e(TL[t])}">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 12px"><a role="link" tabindex="0" data-go="cat/{t}" style="font-size: 19px; font-weight: 800; color: #131a24; text-decoration: none" data-hk="tag:{t}">{e(TL[t])}</a><span style="font-size: 15px; font-weight: 700; color: #9f2323">위험 {c["crit"]}</span><span style="font-size: 15px; font-weight: 700; color: #9a6a00">주의 {c["warn"]}</span><a role="link" tabindex="0" data-go="cat/{t}" style="margin-left: auto; font-size: 14px; font-weight: 600; padding: 6px 12px; border: 1px solid #c3cad4; border-radius: 999px; text-decoration: none; color: #1d5aa6">크기로 보기 ›</a></div>
<span style="font-size: 14px; color: #5b6676">{scopeline(t)}</span>
<div class="dots">{"".join(dots)}</div>
<div style="display: flex; align-items: center; gap: 8px; font-size: 13.5px; color: #5b6676; margin-top: 2px"><span style="flex: 1 1 auto; border-top: 1px dashed #c3cad4"></span>검증 미대상 {len(us)}<span style="flex: 1 1 auto; border-top: 1px dashed #c3cad4"></span></div>
<div class="dots">{udots}</div>
</section>""")
SEG='<div class="seg" role="group" aria-label="첫 화면 보기"><button type="button" data-go="home" data-seg-route="home" aria-pressed="true">점 격자 벽</button><button type="button" data-go="list" data-seg-route="list" aria-pressed="false">지금 대시보드</button></div>'
HEAD=f'<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 10px 16px"><h1 style="margin: 0; font-size: 28px; letter-spacing: -0.02em">품질 현황</h1>{SEG}{factorview.ENTRY}{factorviews.ENTRY}<span style="font-size: 14px; color: #6b7686">기본은 점 격자 벽. 브라우저 뒤로 가기로 이전 화면에 돌아간다</span></div>'
HOME=f"""<div data-view="home" style="display: flex; flex-direction: column; gap: 14px">
{HEAD}
{KPI}
{CHIPS}
<span style="font-size: 14.5px; color: #5b6676">칸 하나 = 과제 하나. 누르면 과제 페이지로 간다(휴대폰은 한 번 눌러 이름 확인, 한 번 더 누르면 이동). 분류 이름이나 '크기로 보기'를 누르면 분류 상세(트리맵)로.</span>
<div class="cards">{"".join(cards)}</div>
<p style="margin: 0; font-size: 14.5px; color: #465263">이 화면의 범위: 품질 PMO가 파악한 과제 590개(회사 전체 아님). 비율은 파악한 과제 기준.</p>
</div>"""
rows=[]
order=sorted(P,key=lambda p:(ORD[p['st']],p['name'].lower()))
for p in order:
    lv=p['st']; r=reasons(p)
    ci=f'{pct(p["rate"])}<small>{p["ok"]} / {p["n"]}회</small>' if p['n'] else '<span class="dim">측정 없음</span>'
    gate='<span class="dim">연결 없음</span>' if p['gate'] is None else ('<b class="bad">실패</b>' if p['gate']=='ERROR' else '통과')
    cov='<span class="dim">측정 없음</span>' if p['cov'] is None else f'{p["cov"]:.1f}%'
    iss='<span class="dim">—</span>' if p['gate'] is None else f'{p["bugs"] or 0} · {p["vuln"]}'
    hist=''.join('<i></i>' if o else '<i class="f"></i>' for o in p['hist'])
    histc=f'<div class="hist" title="왼쪽이 오래된 실행">{hist}</div>' if hist else '<span class="dim">측정 없음</span>'
    why=" · ".join(r) if r else '<span class="dim">—</span>'
    rows.append(f'<tr class="proj" data-k="p:{e(p["name"])} tag:{p["tag"]} st:{lv} org:{p["org"]} v:yes" data-status="{lv}"><td data-col="status"><span class="caret" aria-hidden="true">▸</span><span class="st s-{lv}">{SL[lv]}</span></td><td data-col="project" class="nm"><a class="proj-link" role="link" tabindex="0" {GOP(p["name"])}>{e(p["name"])}</a><small>{e(TL[p["tag"]])} · {ORGS[p["org"]]}</small></td><td data-col="why" class="why">{why}</td><td class="n">{ci}</td><td>{gate}</td><td class="n">{cov}</td><td class="n">{iss}</td><td>{histc}</td><td class="n">{p["days"]}일 전</td></tr>')
cnt={k:sum(1 for p in P if p['st']==k) for k in ORD}
tot_ok=sum(p['ok'] for p in P); tot_n=sum(p['n'] for p in P)
gates=[p for p in P if p['gate']]; gpass=sum(1 for p in gates if p['gate']=='OK'); covnz=sum(1 for p in P if p['cov']); covm=sum(1 for p in P if p['cov'] is not None)
fchips='<button type="button" class="chip" data-clearfilter="1">전체 <b class="count">420</b></button>'+''.join(f'<button type="button" class="chip s-{lv}" data-ft="st:{lv}" data-ftlabel="{SL[lv]}" aria-pressed="false">{SL[lv]} <b class="count">{cnt[lv]}</b></button>' for lv in ('crit','warn','good','none'))
LIST=f"""<div data-view="list" style="display: none; flex-direction: column; gap: 14px">
{HEAD}
<div class="mainv"><div class="top"><div class="wrap"><strong>test-dashboard</strong><span class="meta">과제 420개 · 데이터 기준 2026-12-23</span></div></div>
<div class="wrap mmain">
<div class="home-head"><div class="eyebrow">전체 품질 현황</div><h1>과제 420개 중 <em>{cnt["crit"]}개가 위험</em>, <i>{cnt["warn"]}개가 주의</i>입니다</h1><p class="lede">{cnt["none"]}개는 CI·Sonar·파이프라인 기록이 모두 없어 판정할 수 없습니다.</p></div>
<div class="sum"><div class="sum-item"><span>전체 CI 성공률</span><b>{pct(tot_ok/tot_n,1)}</b><small>{tot_ok:,} / {tot_n:,}회</small></div><div class="sum-item"><span>Sonar 게이트 통과</span><b>{gpass} / {len(gates)}</b><small>과제</small></div><div class="sum-item"><span>Sonar 커버리지 측정</span><b>{covnz} / {covm}</b><small>0%가 아닌 과제</small></div><div class="sum-item"><span>측정 없음 과제 수</span><b>{cnt["none"]}</b><small>개</small></div></div>
<div class="tools">{fchips}<input type="search" placeholder="과제 이름으로 거르기 (목업에서는 동작 안 함)" aria-label="과제 이름으로 거르기"></div>
<div class="scroll"><table id="projects"><thead><tr><th>상태</th><th>과제</th><th>왜 이 상태인가</th><th class="n">CI 성공률</th><th>Sonar 게이트</th><th class="n">커버리지</th><th class="n">버그 · 취약점</th><th>최근 CI 이력</th><th class="n">최근 변경</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<footer class="foot"><div id="rules"><b>상태 판정 규칙</b><ul><li>위험: Sonar 게이트 실패 / 최근 CI 실패 / 최신 커밋의 검사 실패</li><li>주의: 최근 CI 5회 이상 중 성공률 90% 미만 / Sonar 취약점 1건 이상</li><li>측정 없음: CI·Sonar·파이프라인 기록이 모두 없음</li></ul></div></footer>
</div></div>
<p style="margin: 0; font-size: 14px; color: #6b7686">main 템플릿(home.html.j2)과 app.css를 그대로 옮기고 같은 합성 데이터를 넣었다. 지금 대시보드에는 검증 미대상 개념이 없어 검증 420개만 나온다. 글자는 15% 키웠다.</p>
</div>"""
C={'crit':'#d93a3a','warn':'#e3a52c','good':'#a9d5bd','none':'#ffffff'}
def szb(n):
    if not n: return '<span class="szb unk"></span> <span style="color: #8490a0; font-size: 13px">미상</span>'
    L=max(5,min(100,(math.log10(n)-3)/2.4*100)); return f'<span class="szb"><i style="width: {L:.0f}%"></i></span> <span style="font-size: 13px; color: #465263">{kf(n)}</span>'
PILL={'crit':('#fbe3e3','#9f2323'),'warn':('#fbefd3','#6e4a00'),'good':('#dcf1e6','#0d5c3a'),'none':('#eef1f5','#5b6676')}
def pill(st):
    b,f=PILL[st]; return f'<span class="pill" style="background: {b}; color: {f}">{SL[st]}</span>'
BACK='<button type="button" data-back="1" style="font: 700 15px system-ui; min-height: 40px; padding: 0 16px; border: 1px solid #c3cad4; border-radius: 999px; background: #ffffff; color: #1d5aa6; cursor: pointer">‹ 뒤로</button>'
def tm(t,key,vs,us,BYN,BYU):
    o=[]
    for n in LTA[t][key]:
        if n['depth']!=2: continue
        x=n['x0']/10; y=n['y0']/6.2; w=(n['x1']-n['x0'])/10; h=(n['y1']-n['y0'])/6.2
        pos=f'left: {x:.2f}%; top: {y:.2f}%; width: {w:.2f}%; height: {h:.2f}%'
        nm=n['name']; lab=e(nm) if (w>7 and h>5) else ''
        if nm=='est':
            miss=EST[t]-len(vs)-len(us)
            o.append(f'<span class="tile fin" style="{pos}; background: #ffffff; border: 2px dashed #8490a0; display: flex; flex-direction: column; align-items: center; justify-content: center; white-space: normal; text-align: center" data-k="tag:{t} est:1" data-tip="미파악(추정) 약 {miss}개\n추정 출처: 조직 과제 목록(예시). 크기는 개수 × 중앙값."><b style="font-size: 15px; color: #465263">미파악(추정)</b><span style="font-size: 14px; color: #6b7686">약 {miss}개</span></span>')
        elif nm in BYN:
            p=BYN[nm]; st=p['st']; fg='#ffffff' if st=='crit' else '#131a24'
            bd='border: 2px solid #7a1414' if st=='crit' else ('border: 1.5px dashed #8490a0' if (st=='none' or not p.get('ncloc')) else 'border: 1px solid #ffffff')
            rb=' ringb2' if st=='crit' else ''
            o.append(f'<a role="link" tabindex="0" {GOP(nm)} class="tile ent{rb}" style="{pos}; background: {C[st]}; color: {fg}; {bd}" data-k="p:{e(nm)} tag:{t} st:{st} org:{p["org"]} v:yes" data-tip="{e(tipv(p))}">{lab}</a>')
        else:
            u=BYU[nm]; bd='border: 1.5px dashed #8490a0' if not u['ncloc'] else 'border: 1px solid #c3cad4'
            o.append(f'<span class="tile ent" style="{pos}; background: repeating-linear-gradient(135deg,#f1f3f6 0 4px,#d5dbe3 4px 7px); color: #5b6676; {bd}" data-k="p:{e(nm)} tag:{t} st:unv org:{u["org"]} v:no r:{u["reason"]}" data-tip="{e(tipu(u))}">{lab}</span>')
    return f'<div class="tm">{"".join(o)}</div>'
CATS=[]
for t in tags:
    vs,us,c=counts(t); BYN={p['name']:p for p in vs}; BYU={u['name']:u for u in us}
    rk=sorted([p for p in vs if p['st'] in ('crit','warn')],key=lambda p:(ORD[p['st']],-(p.get('ncloc') or 0)))
    trs=''.join(f'<tr data-k="p:{e(p["name"])} tag:{t} st:{p["st"]} org:{p["org"]} v:yes" data-tip="{e(tipv(p))}"><td>{pill(p["st"])}</td><td><a role="link" tabindex="0" {GOP(p["name"])} style="font-weight: 700; color: #1d5aa6">{e(p["name"])}</a> <span style="color: #6b7686; font-size: 13px">{ORGS[p["org"]]}</span></td><td>{szb(p.get("ncloc"))}</td><td style="white-space: normal; min-width: 220px; color: #465263">{" · ".join(reasons(p))}</td><td>{pct(p["rate"]) if p["n"] else "—"}</td><td>{"실패" if p["gate"]=="ERROR" else ("통과" if p["gate"] else "—")}</td></tr>' for p in rk)
    good=sorted([p for p in vs if p['st'] in ('good','none')],key=lambda p:-(p.get('ncloc') or 0))
    gch=''.join(f'<a role="link" tabindex="0" {GOP(p["name"])} class="chipb" style="min-height: 34px; font-size: 14px; margin: 3px; text-decoration: none" data-k="p:{e(p["name"])} tag:{t} st:{p["st"]} org:{p["org"]} v:yes" data-tip="{e(tipv(p))}">{e(p["name"])} <span style="color: #8490a0; font-size: 12.5px">{kf(p.get("ncloc"))}</span></a>' for p in good)
    usr=sorted(us,key=lambda u:-(u['ncloc'] or 0))
    uch=''.join(f'<span class="chipb" style="min-height: 34px; font-size: 14px; margin: 3px; background: #f7f8fa; color: #5b6676" data-k="p:{e(u["name"])} tag:{t} st:unv org:{u["org"]} v:no r:{u["reason"]}" data-tip="{e(tipu(u))}">{e(u["name"])} <span style="font-size: 12.5px">{kf(u["ncloc"])} · {e(u["reasonl"])}</span></span>' for u in usr)
    rc={r:sum(1 for u in us if u['reason']==r) for r in ('plan','excl','none')}
    if EST[t]:
        estbtn='<button type="button" class="tgl" data-toggle="t-est" aria-pressed="false" data-on="미파악(추정) 숨기기" data-off="미파악(추정) 보기" style="font-size: 15px; min-height: 40px; padding: 0 16px">미파악(추정) 보기</button>'
        tmhtml=f'<div class="no-est">{tm(t,"base",vs,us,BYN,BYU)}</div><div class="only-est">{tm(t,"est",vs,us,BYN,BYU)}</div>'
    else:
        estbtn='<span style="font-size: 14px; color: #6b7686">추정 출처 없음: 전체 규모 모름</span>'
        tmhtml=tm(t,'base',vs,us,BYN,BYU)
    CATS.append(f"""<div data-view="cat/{t}" style="display: none; flex-direction: column; gap: 14px">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px">{BACK}<h1 style="margin: 0; font-size: 28px">{e(TL[t])}</h1><span style="font-size: 17px; font-weight: 700; color: #9f2323">위험 {c["crit"]}</span><span style="font-size: 17px; font-weight: 700; color: #9a6a00">주의 {c["warn"]}</span></div>
<span style="font-size: 15px; color: #465263">{scopeline(t)}</span>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px"><b style="font-size: 18px">크기로 보기</b><span style="font-size: 14.5px; color: #5b6676">칸 크기 = 코드 줄 수. 왼쪽은 검증(상태 색), 가운데 빗금은 검증 미대상.</span>{estbtn}</div>
{tmhtml}
<span style="font-size: 14px; color: #6b7686">색 칸을 누르면 과제 페이지로. 점선 테두리 = 크기를 몰라 분류 중앙값 크기로 그린 칸.</span>
</div>
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 14px; padding: 14px 16px; display: flex; flex-direction: column; gap: 10px">
<b style="font-size: 18px">위험·주의 {len(rk)}개 <span style="font-weight: 500; font-size: 14.5px; color: #5b6676">위험 → 주의, 같은 상태 안에서는 큰 과제부터</span></b>
<div style="overflow-x: auto"><table class="tbl"><thead><tr><th>상태</th><th>과제</th><th>크기</th><th>왜 이 상태인가</th><th>CI 성공률</th><th>Sonar 게이트</th></tr></thead><tbody>{trs}</tbody></table></div>
<details style="border: 1.5px dashed #c3cad4; border-radius: 10px; padding: 8px 14px"><summary style="font-size: 15.5px; color: #465263; min-height: 32px"><span class="car" aria-hidden="true">▸</span> 양호·측정 없음 {len(good)}개 접힘 (큰 과제부터)</summary><div style="margin-top: 6px">{gch}</div></details>
<details style="border: 1.5px dashed #9aa3af; border-radius: 10px; padding: 8px 14px; background: #f7f8fa"><summary style="font-size: 15.5px; color: #465263; min-height: 32px"><span class="car" aria-hidden="true">▸</span> 검증 미대상 {len(us)}개 접힘 · 예정 {rc["plan"]} · 대상 아님 {rc["excl"]} · 사유 미기재 {rc["none"]}</summary><div style="margin-top: 6px">{uch}</div></details>
</div>
<p style="margin: 0; font-size: 14px; color: #6b7686">첫 화면은 과제마다 같은 크기라 '몇 개가 아픈가'를 본다. 분류 안에서는 '큰 과제 중 어디가 아픈가'를 트리맵으로 본다.</p>
</div>""")
def spark(seed,base,amp):
    pts=[base+amp*math.sin(i/3+seed)+(i%4)*amp/6 for i in range(30)]
    lo,hi=min(pts),max(pts)
    return ' '.join(f'{i*100/29:.1f},{24-(v-lo)/(hi-lo+1e-9)*22:.1f}' for i,v in enumerate(pts)), (100, 24-(pts[-1]-lo)/(hi-lo+1e-9)*22)
sp1,d1=spark(1,90,4); sp2,d2=spark(2,50,6)
def SP(sp,d): return f'<svg class="sp" viewBox="0 0 100 26" preserveAspectRatio="none" aria-hidden="true"><polyline points="{sp}"/><circle cx="{d[0]}" cy="{d[1]:.1f}" r="2.4"/></svg>'
kpis=(f'<div class="card kpi"><div><span>CI 성공률</span><b data-f="rate">—</b><small data-f="rsub"></small></div>{SP(sp1,d1)}</div>'
      '<div class="card kpi" data-fgate="1"><div><span>Sonar 품질 게이트</span><b data-f="gate">—</b></div></div>'
      f'<div class="card kpi"><div><span>Sonar 커버리지</span><b data-f="cov">—</b></div>{SP(sp2,d2)}</div>'
      '<div class="card kpi" data-fvuln="1"><div><span>열린 취약점</span><b data-f="vuln">—</b></div></div>'
      '<div class="card kpi"><div><span>버그</span><b data-f="bugs">—</b></div></div>')
hist=''.join(f'<i data-h="{k}"></i>' for k in range(30))
tabs=''.join(f'<button type="button" role="tab" aria-selected="{"true" if i==0 else "false"}">{l}</button>' for i,l in enumerate(['한눈에','추이','코드 품질']))
PROJ=f"""<div data-view="proj" style="display: none; flex-direction: column; gap: 12px">
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; font-size: 15px">{BACK}<span style="color: #5b6676">main의 과제 페이지(project.html.j2) 구조와 app.css를 그대로 옮겼다. 실제 주소는 projects/과제이름/index.html. 이름·상태·KPI 값은 누른 과제의 합성 값이다.</span></div>
<div class="mainv"><div class="top"><div class="wrap"><span class="crumb"><a role="link" tabindex="0" data-go="home">과제</a> › <b data-f="name">과제</b></span><span class="st s-good" data-fst="1" data-f="stl">양호</span><span class="meta">최근 수집 2026-12-23 · 수집 30일치</span></div></div>
<div class="wrap mmain"><div class="proj-page">
<div class="proj-hero"><div class="eyebrow">과제 품질 현황</div><h1 data-f="head"></h1><p class="lede" data-f="lede"></p><div class="tabs" role="tablist">{tabs}</div></div>
<section class="panel"><div class="q"><span class="tab-name">한눈에</span><h2>이 과제는 지금 어떤 상태인가</h2></div>
<div class="guide tab-guide"><b>이 탭 읽는 법</b> · 위 문장이 결론이고, 아래 다섯 칸이 근거입니다. 칸 아래 작은 선은 최근 30회 수집의 흐름입니다. 더 알고 싶은 항목은 위 탭에서 들어갑니다.</div>
<div class="grid g5">{kpis}</div>
<div class="card"><h3>최근 CI 이력</h3><div class="hist" data-fhist="1" title="왼쪽이 오래된 실행">{hist}</div><p class="sub dim">왼쪽이 오래된 실행입니다. 빨간 칸이 실패입니다.</p><p class="sub dim">파이프라인을 아직 돌리지 않아 테스트별 커버리지·hotspot·TIA 리포트가 없습니다.</p></div>
</section></div></div></div>
<p style="margin: 0; font-size: 14px; color: #6b7686">목업에는 '한눈에' 탭만 그렸다. 작은 추세선은 모양만 보여 주는 예시다. 생성 테스트가 있는 과제라면 <a role="link" tabindex="0" data-go="factor/order-api">팩터 역추출 지도(예시)</a>나 <a role="link" tabindex="0" data-go="views">팩터 시각화 10가지</a>로 이어진다.</p>
</div>"""
body=f"""<section aria-label="새 첫 화면" style="flex: 1 1 100%; min-width: 0; display: flex; flex-direction: column; gap: 14px">
{HOME}
{LIST}
{"".join(CATS)}
{PROJ}
{factorview.views(BACK)}
{factorviews.views(BACK)}
</section>"""
open('canvas/project/P01.dc.html','w').write(page('P01.dc.html','새 첫 화면: 점 격자 벽 ↔ 지금 대시보드',1900,body,MAINCSS))
import os; print('P01', os.path.getsize('canvas/project/P01.dc.html'))
