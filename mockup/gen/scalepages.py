import json, re, sys
SYN=json.load(open('data/synth.json'))
ORGCHIPS=''.join(f'<span data-ft="org:{o}" data-hk="org:{o}" data-ftlabel="{l}" style="padding: 2px 10px; border-radius: 999px; border: 1px solid #c3cad4; font-size: 12px; color: #465263; background: #ffffff">{l}</span>' for o,l in SYN['orgs'])
sys.path.insert(0,'gen')
from interact import CSS as ICSS, JS as IJS
SV=json.load(open('data/scale_svgs.json'))
D=[
('S01','점 격자 벽','과제 하나가 칸 하나. 분류마다 위험부터 왼쪽에 줄 세운다.',
 '분류마다 빨간 칸이 몇 개이고 어디에 많은가',
 '칸 크기가 모두 같아 작은 위험 과제도 똑같이 보인다. 칸을 8px로 줄이면 1,000개도 한 화면.',
 '분류 줄을 누르면 그 분류의 히트맵, 칸을 누르면 과제 페이지. org는 줄 묶음 위에 제목 한 단계.',
 '코드 규모·중요도는 보이지 않는다. 색이 거의 유일한 신호라 흰 점(CI 악화)과 테두리로 보완한다.',
 '쉬움 · 서버 SVG · 0.5~1일',True),
('S02','위험 가중 원 지형도','hotspot-analysis식 원 묶음. 원 크기를 코드 줄 수가 아니라 위험(위험 9 · 주의 3 · 나머지 1)으로 바꿨다.',
 '어느 분류에 큰 붉은 원이 몰렸나',
 '크기를 위험에 맞춰 작은 위험 과제가 묻히지 않는다. 대신 양호 과제는 점처럼 작아진다.',
 '분류 원을 누르면 확대(hotspot-analysis와 같은 방식). org는 가장 바깥 원 한 겹.',
 '"크기 = 위험"이라는 약속을 모르면 오해한다. 원 안에 이름이 들어가지 않아 툴팁에 기댄다.',
 '중간 · d3-hierarchy 좌표를 게시 때 계산 · 1~2일',False),
('S03','트리맵','분류 = 큰 사각형, 과제 = 타일. 크기는 코드 줄 수, 위험은 굵은 테두리.',
 '큰 코드 덩어리 가운데 어디가 빨간가(영향이 큰 위험)',
 '공간을 빈틈없이 써 수백 개에서도 이름이 들어간다. 작은 위험 과제는 작은 사각형이라 묻힐 수 있다.',
 '사각형 클릭으로 분류 → 과제. org는 사각형 중첩 한 겹.',
 '코드가 큰 과제에 시선이 쏠린다. 코드 크기는 중요도가 아니다.',
 '중간 · d3 treemap · 1일',False),
('S04','선버스트(집계)','과제 하나하나 대신 개수만. 안쪽 org, 가운데 분류, 바깥 상태 비율.',
 '어느 org·분류에 위험 덩어리가 있고 몇 개인가',
 '조각 수가 org × 분류 × 상태 4개로 고정돼, 과제가 1,000개여도 모양이 같다. 개별 과제는 보이지 않는다.',
 '조각을 누르면 그 org·분류의 과제 목록. org는 이미 안쪽 고리에 있다.',
 '각도로 비율을 비교하기 어렵고, 작은 조각은 라벨이 빠진다.',
 '중간 · d3 partition · 1일',False),
('S05','위험 레이더','분류 = 부채꼴. 가운데일수록 위험(걸린 규칙 수 + CI 악화). 녹색 빛이 천천히 돈다.',
 '가운데 붉은 점이 몇 개이고 어느 부채꼴에 있나',
 '위험 과제는 가운데로 모이고, 양호 수백 개는 바깥 고리에 깔려 섞이지 않는다. 가장 위험한 과제만 이름을 띄운다.',
 '부채꼴을 누르면 분류, 점을 누르면 과제. org는 부채꼴 바깥 띠, 또는 org마다 레이더 하나.',
 '"반지름 = 규칙 수"라는 약속이 필요하다. 회전 빛은 장식이라 감속 설정이면 멈춘다. 같은 점수의 점은 겹친다.',
 '중간 · 서버 SVG + CSS 애니메이션 · 1~2일',True),
('S06','벌집 영토도','분류 = 벌집 덩어리. 위험 과제가 가운데 핵을 이룬다.',
 '영토마다 붉은 핵이 얼마나 큰가, 영토가 얼마나 큰가',
 '칸 크기가 고정이라 작은 위험도 보이고, 영토 크기로 분류 규모도 함께 보인다.',
 '영토를 누르면 분류. org는 영토를 대륙(org)별로 묶어 배치.',
 '칸의 위치는 의미가 없다(가운데 = 위험 순으로 채웠을 뿐). 지도처럼 보여 위치에 뜻이 있다고 오해할 수 있다.',
 '쉬움~중간 · 서버 SVG · 1일',False),
('S07','위험 × 활동 사분면','가로는 마지막 변경 후 지난 날, 세로는 걸린 규칙 수. 붉은 영역이 릴리스 위험의 대리값.',
 '지금 바뀌고 있는데 위험한 과제가 몇 개이고 누구인가',
 '양호 수백 개는 아래 띠에 눌리고, 위험 과제는 위로 떠 이름이 붙는다.',
 '점을 누르면 과제. org는 색을 org로 바꾸거나 org마다 작은 차트.',
 '세로가 정수라 흩뿌려야 하고, 분류 구분이 약하다. 지금 실제 데이터는 푸시 날짜가 한 날에 몰려 효과가 약하다.',
 '쉬움 · 서버 SVG · 1일',False),
('S08','분류별 CI 성공률 군집','점 하나 = 과제. 분류마다 CI 성공률 분포를 한 줄로.',
 '90% 선 왼쪽에 과제가 몇 개, 어느 분류에 많은가',
 '분포 모양으로 분류의 건강도를 비교한다. 수백 개까지 괜찮고, 1,000개를 넘으면 점이 겹친다.',
 '줄을 누르면 분류. org는 줄 묶음 한 단계.',
 'CI 한 지표만 보여 준다. Sonar 쪽은 따로 봐야 한다.',
 '쉬움 · 서버 SVG · 1일',False),
('S09','12주 흐름','분류마다 위험·주의 과제 수가 12주 동안 어떻게 바뀌었나(합성 이력).',
 '어느 분류가 나빠지는 중인가',
 '집계라 과제 수와 무관하다. 수백 개여도 패널 6개.',
 '패널을 누르면 분류. org는 패널의 행.',
 '날짜별 스냅숏이 있어야 그릴 수 있다. 2단계 정기 수집 뒤에 가능하다.',
 '쉬움 · 기존 추이 차트 코드 재사용 · 1일 + 수집 일정',True),
('S10','원인 흐름','분류에서 걸린 규칙으로 흐르는 띠. 띠 두께 = 과제 수.',
 '문제 대부분이 무엇 때문인가',
 '원인이 6개로 고정돼 과제 수와 무관하다.',
 '띠를 누르면 그 분류·원인의 과제 목록. org는 왼쪽에 기둥 하나 더(3단 흐름).',
 '과제 하나가 여러 원인에 걸려 합계가 과제 수보다 크다. 위험과 주의의 무게 차이가 두께에 안 드러난다.',
 '중간 · 서버 SVG · 1~2일',False),
]
json.dump(D,open('data/scale_meta.json','w'),ensure_ascii=False)
def nav(cur):
    a=['<nav aria-label="보기" style="display: flex; flex-wrap: wrap; align-items: center; gap: 4px; font-size: 12px">',
       '<span style="color: #6b7686; margin-right: 2px">지금 20개:</span>']
    for href,lab in (('Main.dc.html','히트맵'),('Map.dc.html','지형도'),('Ring.dc.html','품질 링')):
        a.append(f'<a href="{href}" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{lab}</a>')
    a.append('<span style="color: #6b7686; margin: 0 2px 0 8px">수백 개 10안:</span>')
    for i,d in enumerate(D,1):
        f=f'{d[0]}.dc.html'
        if f==cur: a.append(f'<span aria-current="page" style="padding: 2px 8px; border-radius: 999px; background: #2a78d6; color: #ffffff; font-weight: 700">{i}</span>')
        else: a.append(f'<a href="{f}" title="{d[1]}" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{i}</a>')
    a.append('<span style="color: #6b7686; margin: 0 2px 0 8px">히트맵 420개:</span>')
    for f,l in (('H01.dc.html','A'),('H02.dc.html','B'),('H03.dc.html','C')):
        a.append(f'<a href="{f}" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{l}</a>')
    a.append('<span style="color: #6b7686; margin: 0 2px 0 8px">범위 모호:</span>')
    for f,l in (('V01.dc.html','트리맵'),('V02.dc.html','히트맵')):
        if f==cur: a.append(f'<span aria-current="page" style="padding: 2px 8px; border-radius: 999px; background: #2a78d6; color: #ffffff; font-weight: 700">{l}</span>')
        else: a.append(f'<a href="{f}" style="padding: 2px 8px; border-radius: 999px; border: 1px solid #d9dfe7; color: #465263; text-decoration: none">{l}</a>')
    a.append('</nav>'); return ''.join(a)
json.dump({'nav_main':nav('Main.dc.html')},open('data/scale_nav.json','w'),ensure_ascii=False)
CSS=ICSS
def card(t,b): return f'<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 10px 14px; display: flex; flex-direction: column; gap: 4px; font-size: 13px"><b style="font-size: 12.5px; color: #5b6676">{t}</b><span style="color: #131a24">{b}</span></div>'
legend='<div style="display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 12px; color: #465263"><span data-ft="st:crit" data-hk="st:crit" data-ftlabel="위험"><i style="display: inline-block; width: 11px; height: 11px; border-radius: 3px; background: #d93a3a; vertical-align: -1px"></i> 위험</span><span data-ft="st:warn" data-hk="st:warn" data-ftlabel="주의"><i style="display: inline-block; width: 11px; height: 11px; border-radius: 3px; background: #e3a52c; vertical-align: -1px"></i> 주의</span><span data-ft="st:good" data-hk="st:good" data-ftlabel="양호"><i style="display: inline-block; width: 11px; height: 11px; border-radius: 3px; background: #a9d5bd; vertical-align: -1px"></i> 양호(일부러 옅게)</span><span data-ft="st:none" data-hk="st:none" data-ftlabel="측정 없음"><i style="display: inline-block; width: 11px; height: 11px; border-radius: 3px; border: 1px solid #9aa3af; vertical-align: -1px"></i> 측정 없음</span></div>'
pages={}
for i,(k,title,idea,q5,scale,drill,risk,impl,rec) in enumerate(D,1):
    s=SV[k]['svg']; th=SV[k]['theme']
    vb=re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)"',s).groups(); w,h=float(vb[2]),float(vb[3])
    maxw=900 if k!='S04' else 640
    svgh=h*min(maxw,900)/w
    bg={'light':'#ffffff','dark':'#0e1520','radar':'#06120d'}[th]
    tcol='#131a24' if th=='light' else '#e6edf5'
    border='1px solid #d9dfe7' if th=='light' else '1px solid #0e1520'
    FB={1:('최선호','#0d5c3a','#dcf1e6'),3:('최선호','#0d5c3a','#dcf1e6'),6:('보통','#465263','#eef1f5'),2:('눈 아픔','#6e4a00','#fbefd3'),4:('눈 아픔','#6e4a00','#fbefd3'),5:('눈 아픔','#6e4a00','#fbefd3'),10:('눈 아픔','#6e4a00','#fbefd3'),7:('취향 아님','#465263','#eef1f5'),8:('취향 아님','#465263','#eef1f5'),9:('취향 아님','#465263','#eef1f5')}
    fl,fc,fb=FB[i]
    badge=f'<span style="font-size: 11.5px; font-weight: 700; color: {fc}; background: {fb}; border-radius: 6px; padding: 2px 8px">피드백: {fl}</span>'
    body=f'''<section aria-label="{title}" style="flex: 999 1 720px; min-width: 0; background: {bg}; border: {border}; border-radius: 14px; padding: 16px 18px; display: flex; flex-direction: column; gap: 10px">
<div style="display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 12px">
<h1 style="margin: 0; font-size: 17px; color: {tcol}">{i}. {title}</h1>{badge}
<span style="font-size: 12.5px; color: {"#5b6676" if th=="light" else "#9fb0c3"}">{idea}</span>
</div>
<div style="display: flex; flex-wrap: wrap; align-items: center; gap: 6px 14px; font-size: 12.5px; color: {"#465263" if th=="light" else "#c3cfdc"}"><span>위험 <b style="color: {"#9f2323" if th=="light" else "#ff8a8a"}; font-size: 15px" data-count="33">33</b> · 주의 <b style="color: {"#9a6a00" if th=="light" else "#ffc34d"}; font-size: 15px" data-count="73">73</b> · 과제 <b style="font-size: 15px" data-count="420">420</b></span><span style="color: {"#6b7686" if th=="light" else "#8fa0b5"}">마우스를 올리거나 탭하면 강조 · 분류 이름이나 범례를 누르면 거르기</span><button type="button" class="fbadge" data-clearfilter="1" style="display: none"></button></div>
<div style="max-width: {maxw}px; width: 100%; margin: 0 auto">{s}</div>
</section>
<aside aria-label="평가" style="flex: 1 1 300px; min-width: 0; display: flex; flex-direction: column; gap: 10px">
{card("5초 안에 답하는 것", q5)}
{card("수백 개일 때", scale)}
{card("드릴다운과 org", drill)}
{card("주의할 점", risk)}
{card("구현", impl)}
<div style="background: #ffffff; border: 1px solid #d9dfe7; border-radius: 12px; padding: 10px 14px; display: flex; flex-direction: column; gap: 6px"><b style="font-size: 12.5px; color: #5b6676">범례 · 누르면 그 상태만</b>{legend}<b style="font-size: 12.5px; color: #5b6676; margin-top: 4px">org · 누르면 그 org만</b><div style="display: flex; flex-wrap: wrap; gap: 6px">{ORGCHIPS}</div></div>
</aside>'''
    H=int(max(svgh+80,720)+170)
    IJS_ESC=IJS
    html=f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<title>대담한 안 {i}: {title} (목업)</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0;background:#f4f6f9}}
a{{color:#2a78d6}}a:hover{{color:#1d5aa6}}
{CSS}
</style>
</helmet>
<div data-scroller="1" style="box-sizing: border-box; height: 100vh; overflow-y: auto; overscroll-behavior-y: contain; background: #f4f6f9; color: #131a24; font-family: 'Pretendard','Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif; font-size: 14px; line-height: 1.5">
<header style="background: #ffffff; border-bottom: 1px solid #d9dfe7">
<div style="max-width: 1320px; margin: 0 auto; padding: 10px 24px; display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px">
<strong style="font-size: 15px">test-dashboard</strong>
{nav(k+".dc.html")}
<span style="margin-left: auto; font-size: 12px; color: #6e4a00; background: #fbefd3; border-radius: 6px; padding: 3px 10px">합성 데이터: 과제 420개 · 분류 6개 · org 3개</span>
</div>
</header>
<main ref="{{{{ setRoot }}}}" class="viz{" dk" if th!="light" else ""}" style="max-width: 1320px; margin: 0 auto; padding: 20px 24px 48px; display: flex; flex-wrap: wrap; gap: 16px; align-items: flex-start">
<div class="tipbox" data-tipbox="1" aria-hidden="true"></div>
{body}
</main>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":{H}}}}}'>
{IJS_ESC}
</script>
</body>
</html>
'''
    open(f'canvas/project/{k}.dc.html','w').write(html); pages[k]=H
json.dump(pages,open('data/scale_heights.json','w'))
print(pages)
