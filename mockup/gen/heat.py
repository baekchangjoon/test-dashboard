import json, math, random, html, hashlib, sys
sys.path.insert(0,'gen')
from interact import DL
e=html.escape
S=json.load(open('data/synth.json')); P=S['projects']; TL=dict(S['tags']); ORGS=dict(S['orgs'])
ORD={'crit':0,'warn':1,'none':2,'good':3}; SL={'crit':'위험','warn':'주의','good':'양호','none':'측정 없음'}
tags=[t[0] for t in S['tags']]
for p in P:
    h=int(hashlib.md5(p['name'].encode()).hexdigest()[:6],16)
    p['cov']=None if p['st']=='none' else (0.0 if h%5==0 else round((h%950)/10,1))
TINT={'crit':('#fbe3e3','#9f2323'),'warn':('#fbefd3','#6e4a00'),'good':('#dcf1e6','#0d5c3a')}
SEQ=[('#eef2f7','#465263'),('#d6e4f5','#1f3f66'),('#a9c7ec','#16325a'),('#5f95d8','#ffffff'),('#2a63b0','#ffffff')]
COLS=['최근 CI','CI 성공률','CI 추세','Sonar 게이트','취약점','버그','커버리지','최근 변경']
def cells(p):
    """returns list of (kind,text) per column; kind in crit/warn/good/none/seqN/hatch/plain"""
    c=[]
    if p['n']==0: c.append(('none','○'))
    elif p['lastfail'] or p['check']: c.append(('crit','✕'))
    else: c.append(('good','✓'))
    if p['n']==0: c.append(('none','○'))
    elif p['n']<5: c.append(('none',f"{p['n']}회"))
    else: c.append(('good' if p['rate']>=0.9 else 'warn', f"{round(p['rate']*100)}%"))
    c.append(('crit','↓') if p['trend']=='down' else ('good','↑') if p['trend']=='up' else ('plain','→'))
    if p['gate'] is None: c.append(('none','○'))
    else: c.append(('crit','✕') if p['gate']=='ERROR' else ('good','✓'))
    if p['gate'] is None: c.append(('none','○'))
    else: c.append(('warn',str(p['vuln'])) if p['vuln'] else ('good','0'))
    if p['bugs'] is None: c.append(('none','○'))
    else:
        b=p['bugs']; s=0 if b==0 else 1 if b<=2 else 2 if b<=9 else 3 if b<=24 else 4; c.append((f'seq{s}',str(b)))
    if p['cov'] is None: c.append(('none','○'))
    elif p['cov']==0: c.append(('hatch','0%'))
    else:
        v=p['cov']; s=1 if v<30 else 2 if v<60 else 3 if v<80 else 4; c.append((f'seq{s}',f'{round(v)}%'))
    c.append(('dot','●') if p['days']<=14 else ('plain','·'))
    return c
def worst(p):
    return p['st']
ordered=[]
for t in tags:
    ordered+= [(t,p) for p in sorted([p for p in P if p['tag']==t], key=lambda p:(ORD[p['st']],p['name']))]
# ---------- H01 : as is (SVG table-like) ----------
RH=33; LW=230; CW=74; X0=0
def cellsvg(x,y,kind,text,w=CW-6,h=26):
    if kind in TINT: bg,fg=TINT[kind]; extra=''
    elif kind.startswith('seq'): bg,fg=SEQ[int(kind[3:])]; extra=''
    elif kind=='none': bg,fg='#ffffff','#6b7686'; extra=' stroke="#c3cad4" stroke-dasharray="3 2" stroke-width="1.2"'
    elif kind=='hatch': bg,fg='url(#hatch)','#465263'; extra=''
    elif kind=='dot': return f'<circle cx="{x+w/2}" cy="{y+h/2}" r="4" fill="#2a78d6"/>'
    else: return f'<text x="{x+w/2}" y="{y+h/2+4}" text-anchor="middle" font-size="12" fill="#a3acb9">{text}</text>'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{bg}"{extra}/><text x="{x+w/2}" y="{y+h/2+4.5}" text-anchor="middle" font-size="12" font-weight="600" fill="{fg}" font-family="ui-monospace,Menlo,monospace">{e(text)}</text>'
def cellc(x,y,kind,text,w=CW-6,h=26):
    if kind=='dot': return f'<circle cx="{x+w/2}" cy="{y+h/2}" r="4" fill="#2a78d6"/>'
    if kind=='plain': return f'<text x="{x+w/2}" y="{y+h/2+4}" class="tp">{text}</text>'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="k-{kind}"/><text x="{x+w/2}" y="{y+h/2+4.5}" class="tk t-{kind}">{e(text)}</text>'
def tipof(p):
    c=cells(p); return f"{p['name']} · {TL[p['tag']]} · {ORGS[p['org']]} · {SL[p['st']]}\n" + ' · '.join(f'{COLS[i]} {c[i][1]}' for i in range(7))
def KR(p,i,blinkrow=False):
    return f' class="rin" style="animation-delay: {min(i,28)*30}ms" data-k="p:{e(p["name"])} tag:{p["tag"]} st:{p["st"]}" data-tip="{e(tipof(p))}"'
DOT={'crit':'#cf3d3d','warn':'#b97a00','good':'#16855a','none':'#8490a0'}
SHOW=len(ordered)
out=[]; hd=[]
W=LW+CW*(len(COLS)+1)
hd.append(f'<text x="0" y="16" font-size="11.5" font-weight="600" fill="#5b6676">과제</text>')
for i,cn in enumerate(['상태']+COLS):
    hd.append(f'<text x="{LW+i*CW+CW/2-3}" y="16" text-anchor="middle" font-size="11.5" font-weight="600" fill="#5b6676">{cn}</text>')
hd.append(f'<line x1="0" y1="26" x2="{W}" y2="26" stroke="#d9dfe7"/>')
H01HEAD=f'<svg aria-hidden="true" viewBox="0 0 {W} 28" style="width: 100%; height: auto; display: block">{"".join(hd)}</svg>'
y=4; prev=None; shown=0; bandy={}; ri=0
for t,p in ordered:
    if t!=prev:
        c={k:sum(1 for q in P if q['tag']==t and q['st']==k) for k in ORD}
        bandy[t]=y
        out.append(f'<g data-ft="tag:{t}" data-hk="tag:{t}" data-ftlabel="{e(TL[t])}"><rect x="0" y="{y}" width="{W}" height="30" fill="#eef1f5"/><text x="8" y="{y+20}" font-size="13" font-weight="700" fill="#131a24">{e(TL[t])} · {sum(c.values())}개 <tspan font-weight="500" fill="#6b7686">· 누르면 이 분류만</tspan></text></g>')
        y+=34; prev=t
    st=p['st']
    lbl=SL[st]
    row=[f'<g{KR(p,ri)}><rect x="0" y="{y-2}" width="{W}" height="{RH}" class="rbg"/>',
         f'<circle cx="8" cy="{y+13}" r="4.5" fill="{DOT[st]}"/><text x="20" y="{y+17}" class="tn">{e(p["name"])}</text>',
         f'<rect x="{LW+4}" y="{y+2}" width="{CW-14}" height="22" rx="11" fill="#ffffff" stroke="{DOT[st]}"{" class=\"blink\"" if st=="crit" else ""}/><text x="{LW+CW/2-3}" y="{y+17}" class="ts" fill="{DOT[st]}">{lbl}</text>']
    for i,(k,tx) in enumerate(cells(p)):
        row.append(cellc(LW+(i+1)*CW,y,k,tx))
    row.append('</g>')
    out.append(''.join(row))
    y+=RH; shown+=1; ri+=1
FULLH=y+6
defs='<defs><pattern id="hatch" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="#eef2f7"/><rect width="5" height="10" fill="#dfe5ee"/></pattern></defs>'
H01=f'<svg role="img" aria-label="과제 420개를 처음 히트맵 그대로 그린 표" viewBox="0 0 {W} {FULLH}" style="width: 100%; height: auto; display: block">{defs}{"".join(out)}</svg>'
H01H=FULLH; H01W=W
# minimap of all rows
mm=[]; my=0; MW=46; SC=900/ FULLH  # map full height onto 900? use 1px per row instead
rowsy=[]; cur=None; yy=0
for t,p in ordered:
    if t!=cur: yy+=4; cur=t
    rowsy.append((yy,p)); yy+=1.2
MH=yy+4
for yy,p in rowsy:
    col={'crit':'#cf3d3d','warn':'#e0a030','good':'#d6ebdf','none':'#e6eaf0'}[p['st']]
    mm.append(f'<rect x="0" y="{yy:.1f}" width="{MW}" height="1.2" fill="{col}"/>')
first_screen_rows=int((900-200)/RH)  # rows visible in a 900px viewport after header
vis_end=rowsy[min(first_screen_rows,len(rowsy)-1)][0]
RATIO=MH/FULLH
BOXH=760
mm.append(f'<rect data-mmview="1" data-ratio="{RATIO:.6f}" x="-3" y="0" width="{MW+6}" height="{BOXH*RATIO:.1f}" fill="#2a78d6" fill-opacity="0.08" stroke="#2a78d6" stroke-width="2"/>')
cur=None
for (yy,p) in rowsy:
    if p['tag']!=cur:
        cur=p['tag']; mm.append(f'<text data-scrollto="{bandy[cur]}" x="{MW+8}" y="{yy+8:.1f}" font-size="10.5" fill="#2a78d6" text-decoration="underline">{e(TL[cur])}</text>')
MINI=f'<svg role="img" aria-label="420행 전체 축소 지도" viewBox="-4 -4 150 {MH+8:.0f}" style="width: 150px; height: auto; display: block">{"".join(mm)}</svg>'
json.dump({'H01HEAD':H01HEAD,'bandy':bandy,'RATIO':RATIO,'H01':H01,'H01H':H01H,'H01W':H01W,'MINI':MINI,'FULLH':FULLH,'first_rows':first_screen_rows,'shown':SHOW},open('data/heat_h01.json','w'),ensure_ascii=False)
# ---------- H02 : category x metric summary + expanded with good rows folded ----------
def fail_kind(p,i):
    k,_=cells(p)[i]; return k
CRITCOL={0,2,3}  # columns where crit counts
summ=[]
for t in tags:
    ps=[p for p in P if p['tag']==t]
    row=[]
    for i,cn in enumerate(COLS[:5]):
        bad=sum(1 for p in ps if fail_kind(p,i) in ('crit','warn'))
        sev='crit' if i in CRITCOL else 'warn'
        row.append((bad,len(ps),sev))
    nocov=sum(1 for p in ps if p['cov']==0)
    row.append((nocov,len(ps),'hatch'))
    c={k:sum(1 for p in ps if p['st']==k) for k in ORD}
    summ.append((t,c,row))
json.dump({'summ':summ,'cols':COLS[:5]+['커버리지 0%']},open('data/heat_summ.json','w'),ensure_ascii=False)
# expanded rows per tag: crit+warn rows shown, none+good folded
EXP={}; FOLD={}; EXW=LW+CW*len(COLS)
for t in tags:
    ps=[p for p in P if p['tag']==t]
    exp=[p for p in sorted(ps,key=lambda p:(ORD[p['st']],p['name'])) if p['st'] in ('crit','warn')]
    ex=[f'<text x="0" y="16" font-size="11.5" font-weight="600" fill="#5b6676">과제 · org</text>']+[f'<text x="{LW+i*CW+CW/2-3}" y="16" text-anchor="middle" font-size="11.5" font-weight="600" fill="#5b6676">{cn}</text>' for i,cn in enumerate(COLS)]+[f'<line x1="0" y1="26" x2="{EXW}" y2="26" stroke="#d9dfe7"/>']; y=32
    for ri,p in enumerate(exp):
        st=p['st']
        row=[f'<g{KR(p,ri)}><rect x="0" y="{y-2}" width="{EXW}" height="{RH}" class="rbg"/>',
             f'<circle cx="8" cy="{y+13}" r="4.5" fill="{DOT[st]}"{" class=\"blinkf\"" if st=="crit" else ""}/><text x="20" y="{y+17}" class="tn">{e(p["name"])}</text>',
             f'<text x="{LW-6}" y="{y+17}" text-anchor="end" font-size="11" fill="#6b7686">{ORGS[p["org"]]}</text>']
        for i,(k,tx) in enumerate(cells(p)):
            row.append(cellc(LW+i*CW,y,k,tx))
        row.append('</g>'); ex.append(''.join(row))
        y+=RH
    EXP[t]=(f'<svg role="img" aria-label="{e(TL[t])} 분류의 위험·주의 과제" viewBox="0 0 {EXW} {y}" style="width: 100%; height: auto; display: block"><defs><pattern id="hatch-{t}" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="10" height="10" fill="#eef2f7"/><rect width="5" height="10" fill="#dfe5ee"/></pattern></defs>{"".join(ex).replace("k-hatch", "k-hatch").replace("url(#hatch)", f"url(#hatch-{t})")}</svg>', len(exp), y)
    FOLD[t]=[(p['name'],p['st'],tipof(p)) for p in sorted(ps,key=lambda p:p['name']) if p['st'] in ('good','none')]
qt=[p for p in P if p['tag']=='quality-tools']
exp=[p for p in qt if p['st'] in ('crit','warn')]
folded={'good':sum(1 for p in qt if p['st']=='good'),'none':sum(1 for p in qt if p['st']=='none')}
EXH=EXP['quality-tools'][2]
json.dump({'EXP':EXP,'FOLD':FOLD,'n':len(exp),'folded':folded,'EXW':EXW,'EXH':EXH},open('data/heat_h02.json','w'),ensure_ascii=False)
# ---------- H03 : dense barcode heatmap (rows=metrics, cols=projects) ----------
CWD=2.0; GAPT=10; LBLW=96
out=[]; x=LBLW; RHd=20
colsx=[]
for t in tags:
    ps=sorted([p for p in P if p['tag']==t],key=lambda p:(ORD[p['st']],p['name']))
    x0=x
    for p in ps:
        colsx.append((x,p)); x+=CWD
    c={k:sum(1 for p in ps if p['st']==k) for k in ORD}
    out.append(f'<text data-ft="tag:{t}" data-hk="tag:{t}" data-ftlabel="{e(TL[t])}" x="{x0}" y="12" font-size="11.5" font-weight="700" fill="#131a24" text-decoration="underline">{e(TL[t])}</text><text x="{x0}" y="25" font-size="10.5" fill="#9f2323" font-weight="700">위험 {c["crit"]} <tspan fill="#9a6a00">주의 {c["warn"]}</tspan></text>')
    x+=GAPT
TW=x
rows=['상태']+COLS[:5]+['커버리지']
FILL={'crit':'#d93a3a','warn':'#e3a52c','good':'#cfe9da','none':'#ffffff','plain':'#f3f5f8','dot':'#2a78d6','hatch':'#c9d2de'}
for ri,rn in enumerate(rows):
    yy=36+ri*(RHd+4)
    out.append(f'<text x="{LBLW-8}" y="{yy+14}" text-anchor="end" font-size="11.5" fill="#465263">{rn}</text>')
for x,p in colsx:
    g=[f'<g class="fin" style="animation-delay: {(x-LBLW)/(TW-LBLW)*900:.0f}ms" data-k="p:{e(p["name"])} tag:{p["tag"]} st:{p["st"]}" data-tip="{e(tipof(p))}">',f'<rect x="{x-0.2:.1f}" y="30" width="{CWD+0.2:.1f}" height="{len(rows)*(RHd+4)+4}" fill="transparent"/>']
    for ri in range(len(rows)):
        yy=36+ri*(RHd+4)
        if ri==0: k=p['st']
        else:
            k=cells(p)[ri-1 if ri<6 else 6][0]
            if k.startswith('seq'): k='good' if ri==6 else 'plain'
        bl=' class="blinkf"' if (ri==0 and k=='crit') else ''
        g.append(f'<rect x="{x:.1f}" y="{yy}" width="{CWD-0.3:.1f}" height="{RHd}" fill="{FILL.get(k,"#f3f5f8")}"{bl}/>')
    g.append('</g>'); out.append(''.join(g))
H03H=36+len(rows)*(RHd+4)+10
H03=f'<svg role="img" aria-label="밀집 히트맵: 세로 줄 하나가 과제 하나" viewBox="0 0 {TW} {H03H}" style="width: 100%; height: auto; display: block" shape-rendering="crispEdges">{"".join(out)}</svg>'
json.dump({'H03':H03,'TW':TW,'H03H':H03H},open('data/heat_h03.json','w'),ensure_ascii=False)
print('H01',H01W,H01H,len(H01),'FULLH',FULLH,'firstrows',first_screen_rows,'| H02 rows',len(exp),folded,EXH,'| H03',TW,H03H,len(H03))
