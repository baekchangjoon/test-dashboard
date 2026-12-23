import json, html, math, sys
sys.path.insert(0,'gen')
from interact import KA, reset, DL, CSS as ICSS, JS as IJS
e=html.escape
S=json.load(open('data/synth.json')); P=S['projects']; TL=dict(S['tags']); ORGS=dict(S['orgs'])
V=json.load(open('data/vdata.json')); U=V['U']; EST=V['EST']
LY=json.load(open('data/vlayout.json'))
tags=[t[0] for t in S['tags']]
BY={p['name']:p for p in P}; BU={u['name']:u for u in U}
C={'crit':'#d93a3a','warn':'#e3a52c','good':'#a9d5bd','none':'#ffffff'}
SL={'crit':'위험','warn':'주의','good':'양호','none':'측정 없음','unv':'검증 미대상'}
ORD={'crit':0,'warn':1,'none':2,'good':3}
def kfmt(n): return '미상' if not n else (f'{n/1000:.0f}k' if n>=10000 else f'{n/1000:.1f}k')
def vtip(p):
    b=[f"{p['name']} · {TL[p['tag']]} · {ORGS[p['org']]} · {SL[p['st']]}", f"코드 {p['ncloc']:,}줄" if p.get('ncloc') else '크기 미상(분류 중앙값 크기로 그림)']
    if p['n']: b.append(f"CI {p['ok']}/{p['n']}회")
    if p['gate']: b.append(f"게이트 {'실패' if p['gate']=='ERROR' else '통과'}")
    return ' · '.join(b)
def utip(u):
    return f"{u['name']} · {TL[u['tag']]} · {ORGS[u['org']]} · 검증 미대상\n사유: {u['reasonl']}\n" + (f"코드 {u['ncloc']:,}줄" if u['ncloc'] else '크기 미상(분류 중앙값 크기로 그림)')
def counts(t):
    vs=[p for p in P if p['tag']==t]; us=[u for u in U if u['tag']==t]
    c={k:sum(1 for p in vs if p['st']==k) for k in ORD}
    return vs,us,c
# ---------- V01 treemap ----------
def treemap(key):
    sid=key
    out=[f'<defs><pattern id="uh-{sid}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#f1f3f6"/><rect width="2.5" height="7" fill="#d5dbe3"/></pattern></defs>']
    L=LY[key]; reset()
    for n in L:
        if n['depth']==1:
            t=n['name']; vs,us,c=counts(t); known=len(vs)+len(us)
            out.append(f'<rect x="{n["x0"]}" y="{n["y0"]}" width="{n["x1"]-n["x0"]:.1f}" height="{n["y1"]-n["y0"]:.1f}" fill="#e9edf2"/>')
            out.append(f'<text data-ft="tag:{t}" data-hk="tag:{t}" data-ftlabel="{e(TL[t])}" style="cursor: pointer" x="{n["x0"]+5}" y="{n["y0"]+14}" font-size="12" font-weight="700" fill="#131a24">{e(TL[t])} <tspan font-weight="500" fill="#9f2323">위험 {c["crit"]}</tspan> <tspan font-weight="500" fill="#9a6a00">주의 {c["warn"]}</tspan></text>')
            scope=f'추정 전체 약 {EST[t]}' if EST[t] else '전체 규모 모름'
            out.append(f'<text x="{n["x0"]+5}" y="{n["y0"]+28}" font-size="10.5" fill="#465263">파악 {known} · 검증 {len(vs)} · 미대상 {len(us)} · <tspan fill="#6b7686">{scope}</tspan></text>')
        elif n['depth']==2 and n['name'].startswith('u:'):
            w=n['x1']-n['x0']; h=n['y1']-n['y0']
            out.append(f'<rect x="{n["x0"]-1}" y="{n["y0"]-1}" width="{w+2:.1f}" height="{h+2:.1f}" fill="none" stroke="#8490a0" stroke-dasharray="3 2" stroke-width="1"/>')
    for n in L:
        if n['depth']!=3: continue
        w=n['x1']-n['x0']; h=n['y1']-n['y0']
        if w<=0 or h<=0: continue
        nm=n['name']
        if nm.startswith('est:'):
            t=nm[4:]; vs,us,c=counts(t); miss=EST[t]-len(vs)-len(us)
            out.append(f'<g class="fin" style="animation-delay: 900ms" data-k="tag:{t} est:1" data-tip="{e(TL[t])} · 미파악(추정) 약 {miss}개\n추정 출처: 조직 과제 목록(예시). 크기는 개수 × 중앙값으로 그렸다."><rect x="{n["x0"]}" y="{n["y0"]}" width="{w:.1f}" height="{h:.1f}" fill="#ffffff" stroke="#8490a0" stroke-width="1.2" stroke-dasharray="5 4"/><text x="{n["x0"]+w/2:.1f}" y="{n["y0"]+h/2-2:.1f}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#5b6676">미파악(추정)</text><text x="{n["x0"]+w/2:.1f}" y="{n["y0"]+h/2+13:.1f}" text-anchor="middle" font-size="11" fill="#6b7686">약 {miss}개</text></g>')
            continue
        if nm in BY:
            p=BY[nm]; st=p['st']
            strk=' stroke="#9aa3af" stroke-dasharray="2 2"' if (st=='none' or not p.get('ncloc')) else ''
            out.append(f'<rect x="{n["x0"]}" y="{n["y0"]}" width="{w:.1f}" height="{h:.1f}" fill="{C[st]}"{strk}{KA(p,vtip(p),extra_k="v:yes")}></rect>')
            if w>64 and h>15:
                out.append(f'<text x="{n["x0"]+4}" y="{n["y0"]+12}" font-size="9.5" fill="{"#ffffff" if st=="crit" else "#131a24"}" pointer-events="none">{e(nm[:int(w/5.6)])}</text>')
        else:
            u=BU[nm]
            strk=' stroke="#8490a0" stroke-dasharray="2 2"' if not u['ncloc'] else ' stroke="#c3cad4"'
            out.append(f'<rect x="{n["x0"]}" y="{n["y0"]}" width="{w:.1f}" height="{h:.1f}" fill="url(#uh-{sid})"{strk}{KA(u,utip(u),extra_k="v:no r:"+u["reason"])}></rect>')
            if w>64 and h>15:
                out.append(f'<text x="{n["x0"]+4}" y="{n["y0"]+12}" font-size="9.5" fill="#5b6676" pointer-events="none">{e(nm[:int(w/5.6)])}</text>')
    return f'<svg role="img" aria-label="트리맵: 검증 과제는 색, 검증 미대상은 회색 빗금{", 미파악 추정 포함" if key=="est" else ""}" viewBox="0 0 880 640" style="width: 100%; height: auto; display: block">{"".join(out)}</svg>'
TM_BASE=treemap('base'); TM_EST=treemap('est')
# ---------- V02 heatmap ----------
H=json.load(open('data/heat_summ.json'))
exec(open('gen/heat.py').read().split('# ---------- H01')[0])  # cells(), COLS, TINT, SEQ, P with cov
def cellc(x,y,kind,text,w,h=26):
    if kind=='dot': return f'<circle cx="{x+w/2}" cy="{y+h/2}" r="4" fill="#2a78d6"/>'
    if kind=='plain': return f'<text x="{x+w/2}" y="{y+h/2+4}" class="tp">{text}</text>'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="k-{kind}"/><text x="{x+w/2}" y="{y+h/2+4.5}" class="tk t-{kind}">{e(text)}</text>'
DOT={'crit':'#cf3d3d','warn':'#b97a00','good':'#16855a','none':'#8490a0'}
RH=33; NW=200; SZ=96; CW=72; X0=NW+SZ
def szbar(x,y,n):
    if not n:
        return f'<rect x="{x}" y="{y+9}" width="66" height="8" rx="4" fill="none" stroke="#9aa3af" stroke-dasharray="3 2"/><text x="{x+72}" y="{y+17}" font-size="10.5" fill="#8490a0">미상</text>'
    L=max(4,min(66,(math.log10(n)-3)/2.4*66))
    return f'<rect x="{x}" y="{y+9}" width="66" height="8" rx="4" fill="#eef1f5"/><rect x="{x}" y="{y+9}" width="{L:.1f}" height="8" rx="4" fill="#5b6676"/><text x="{x+72}" y="{y+17}" font-size="10.5" fill="#465263" font-family="ui-monospace,Menlo,monospace">{kfmt(n)}</text>'
EW=X0+CW*len(COLS)
def head():
    h=[f'<text x="0" y="16" font-size="11.5" font-weight="600" fill="#5b6676">과제 · org</text><text x="{NW}" y="16" font-size="11.5" font-weight="600" fill="#5b6676">크기(코드 줄)</text>']
    h+= [f'<text x="{X0+i*CW+CW/2-3}" y="16" text-anchor="middle" font-size="11.5" font-weight="600" fill="#5b6676">{cn}</text>' for i,cn in enumerate(COLS)]
    h.append(f'<line x1="0" y1="26" x2="{EW}" y2="26" stroke="#d9dfe7"/>'); return ''.join(h)
def vrows(ps,y0=32,ri0=0):
    o=[]; y=y0
    for ri,p in enumerate(ps):
        st=p['st']
        r=[f'<g class="rin" style="animation-delay: {min(ri+ri0,28)*30}ms" data-k="p:{e(p["name"])} tag:{p["tag"]} st:{st} v:yes" data-tip="{e(vtip(p))}"><rect x="0" y="{y-2}" width="{EW}" height="{RH}" class="rbg"/>',
           f'<circle cx="8" cy="{y+13}" r="4.5" fill="{DOT[st]}"{" class=\"blinkf\"" if st=="crit" else ""}/><text x="20" y="{y+17}" class="tn">{e(p["name"])}</text><text x="{NW-8}" y="{y+17}" text-anchor="end" font-size="10.5" fill="#6b7686">{ORGS[p["org"]]}</text>',szbar(NW,y,p.get('ncloc'))]
        for i,(k,tx) in enumerate(cells(p)): r.append(cellc(X0+i*CW,y,k,tx,CW-6))
        r.append('</g>'); o.append(''.join(r)); y+=RH
    return o,y
def urows(us,sid):
    o=[]; y=4
    for ri,u in enumerate(us):
        o.append(f'<g class="rin" style="animation-delay: {min(ri,28)*30}ms" data-k="p:{e(u["name"])} tag:{u["tag"]} st:unv v:no r:{u["reason"]}" data-tip="{e(utip(u))}"><rect x="0" y="{y-2}" width="{EW}" height="{RH}" class="rbg"/><circle cx="8" cy="{y+13}" r="4.5" fill="none" stroke="#8490a0" stroke-width="1.5"/><text x="20" y="{y+17}" font-size="12.5" font-weight="600" fill="#5b6676">{e(u["name"])}</text><text x="{NW-8}" y="{y+17}" text-anchor="end" font-size="10.5" fill="#6b7686">{ORGS[u["org"]]}</text>{szbar(NW,y,u["ncloc"])}<rect x="{X0}" y="{y}" width="{CW*len(COLS)-6}" height="26" rx="6" fill="url(#uh2-{sid})"/><text x="{X0+10}" y="{y+17}" font-size="11.5" fill="#465263">검증 안 함 · {e(u["reasonl"])}</text></g>')
        y+=RH
    return o,y
EXPS={}
for t in tags:
    vs,us,c=counts(t)
    rk=sorted([p for p in vs if p['st'] in ('crit','warn')],key=lambda p:(ORD[p['st']],-(p.get('ncloc') or 0)))
    o,y=vrows(rk)
    vsvg=f'<svg role="img" aria-label="{e(TL[t])} 위험·주의 과제" viewBox="0 0 {EW} {y}" style="width: 100%; height: auto; display: block"><defs><pattern id="hatch-{t}" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="#eef2f7"/><rect width="5" height="10" fill="#dfe5ee"/></pattern></defs>{head()}{"".join(o).replace("url(#hatch)",f"url(#hatch-{t})")}</svg>'
    usort=sorted(us,key=lambda u:(-(u['ncloc'] or 0)))
    o2,y2=urows(usort,t)
    usvg=f'<svg role="img" aria-label="{e(TL[t])} 검증 미대상 과제" viewBox="0 0 {EW} {y2}" style="width: 100%; height: auto; display: block"><defs><pattern id="uh2-{t}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#f1f3f6"/><rect width="2.5" height="7" fill="#dde2e9"/></pattern></defs>{"".join(o2)}</svg>'
    good=sorted([p for p in vs if p['st'] in ('good','none')],key=lambda p:-(p.get('ncloc') or 0))
    EXPS[t]=(vsvg,len(rk),usvg,len(us),good)
json.dump({'TM_BASE':TM_BASE,'TM_EST':TM_EST,'EXPS':EXPS},open('data/vviz.json','w'),ensure_ascii=False)
print(len(TM_BASE),len(TM_EST),{t:(EXPS[t][1],EXPS[t][3]) for t in tags})
