import json, html, sys
d = json.load(open('data/data.json'))
ORDER = {'crit':0,'warn':1,'none':2,'good':3}
LABEL = {'crit':'위험','warn':'주의','good':'양호','none':'측정 없음'}
d.sort(key=lambda r:(ORDER[r['st']], r['name'].lower()))
TINT = {'crit':('#fbe3e3','#9f2323'),'warn':('#fbefd3','#6e4a00'),'good':('#dcf1e6','#0d5c3a')}
SEQ = [('#eef2f7','#465263'),('#d6e4f5','#1f3f66'),('#a9c7ec','#16325a'),('#5f95d8','#ffffff'),('#2a63b0','#ffffff')]
SYM = {'crit':'✕','warn':'▲','good':'✓'}
e = html.escape
def cell(kind, text, title, cls=''):
    t = f' title="{e(title)}"'
    if kind in TINT:
        bg, fg = TINT[kind]
        return f'<td class="c"{t}><div class="cell" style="background: {bg}; color: {fg}">{text}</div></td>'
    if kind == 'none':
        return f'<td class="c"{t}><div class="cell empty">{text}</div></td>'
    if kind == 'hatch':
        return f'<td class="c"{t}><div class="cell hatch">{text}</div></td>'
    if kind.startswith('seq'):
        bg, fg = SEQ[int(kind[3:])]
        return f'<td class="c"{t}><div class="cell" style="background: {bg}; color: {fg}">{text}</div></td>'
    return f'<td class="c"{t}><div class="cell">{text}</div></td>'
def trend(h):
    if len(h) < 6: return None
    last, prev = h[-5:], h[:-5]
    lr, pr = sum(last)/5, sum(prev)/len(prev)
    if 5-sum(last) >= 2 and pr - lr >= 0.2: return ('down', lr, pr)
    if lr - pr >= 0.2: return ('up', lr, pr)
    return ('flat', lr, pr)
rows = []
for r in d:
    sq, h, n, ok = r['sq'], r['hist'], r['n'], r['ok']
    st = r['st']
    c = []
    c.append(f'<th scope="row" class="nm"><span class="dot s-{st}" aria-hidden="true"></span><span class="pn">{e(r["name"])}</span>{"<span class=\"pipe\">파이프라인</span>" if r["name"]=="spring-petclinic" else ""}</th>')
    c.append(f'<td class="c" title="{e(LABEL[st] + (": " + r["why"] if r["why"] else ""))}"><span class="st s-{st}">{LABEL[st]}</span></td>')
    # 최근 CI
    failed_check = '검사 실패' in (r['why'] or '')
    if not h: c.append(cell('none','○','최근 CI 기록 없음'))
    elif h[-1]==0 or failed_check: c.append(cell('crit','✕','최신 실행 실패' if h[-1]==0 else '최신 커밋 검사 실패: build-and-test'))
    else: c.append(cell('good','✓','최신 실행 성공'))
    # 성공률
    if n == 0: c.append(cell('none','○','CI 실행 없음'))
    elif n < 5: c.append(cell('none', f'{n}회', f'표본 부족: 최근 {n}회 중 {ok}회 성공(5회 미만은 판정 안 함)'))
    else:
        rate = ok/n
        c.append(cell('good' if rate>=0.9 else 'warn', f'{round(rate*100)}%', f'CI 성공률 {rate*100:.1f}% ({ok} / {n}회), 기준 90%'))
    # 추세
    t = trend(h)
    if t is None: c.append(cell('', '<span class="dim">·</span>', '이력 6회 미만: 추세 없음'))
    elif t[0]=='down': c.append(cell('crit','↓', f'최근 5회 성공 {t[1]*100:.0f}%, 이전 {len(h)-5}회 {t[2]*100:.0f}%'))
    elif t[0]=='up': c.append(cell('good','↑', f'최근 5회 성공 {t[1]*100:.0f}%, 이전 {len(h)-5}회 {t[2]*100:.0f}%'))
    else: c.append(cell('', '<span class="dim">→</span>', f'최근 5회 성공 {t[1]*100:.0f}%, 이전 {len(h)-5}회 {t[2]*100:.0f}%'))
    # 게이트
    if not sq: c.append(cell('none','○','Sonar 연결 없음'))
    elif sq['gate']=='ERROR': c.append(cell('crit','✕','Sonar 품질 게이트 실패'))
    else: c.append(cell('good','✓','Sonar 품질 게이트 통과'))
    # 취약점
    if not sq: c.append(cell('none','○','Sonar 연결 없음'))
    elif sq['vuln']>0: c.append(cell('warn', str(sq['vuln']), f'Sonar 취약점 {sq["vuln"]}건, 1건 이상이면 주의'))
    else: c.append(cell('good','0','Sonar 취약점 0건'))
    # 버그
    if not sq: c.append(cell('none','○','Sonar 연결 없음'))
    else:
        b = sq['bugs']; step = 0 if b==0 else 1 if b<=2 else 2 if b<=9 else 3 if b<=24 else 4
        c.append(cell(f'seq{step}', str(b), f'Sonar 버그 {b}건(판정 기준 없음, 많을수록 진함)'))
    # 커버리지
    if not sq or sq['cov'] is None: c.append(cell('none','○','커버리지 값 없음'))
    elif sq['cov']==0: c.append(cell('hatch','0%','Sonar 커버리지 0.0%: 커버리지 리포트를 보내지 않았을 수 있음'))
    else:
        v = sq['cov']; step = 1 if v<30 else 2 if v<60 else 3 if v<80 else 4
        c.append(cell(f'seq{step}', f'{round(v)}%', f'Sonar 커버리지 {v}%(판정 기준 없음, 높을수록 진함)'))
    # 최근 변경
    p = r['pushed']
    if p >= '2026-11-07': c.append(cell('', '<span class="act" aria-label="최근 14일 안에 변경"></span>', f'최근 푸시 {p}(14일 안)'))
    else: c.append(cell('', '<span class="dim">·</span>', f'최근 푸시 {p}'))
    rows.append((r['name'], '<tr>' + ''.join(c) + '</tr>'))
json.dump(dict(rows), open('data/rows.json','w'), ensure_ascii=False)
print(len(rows))
