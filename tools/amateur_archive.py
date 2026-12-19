"""Build derived 11-a-side rankings from locally saved, permissioned archive pages.

Usage: python tools/amateur_archive.py PATH_TO_SOURCES OUTPUT_JSON [RECENT_CSV]
Requires lxml and pdftotext -layout to prepare the Arthurian annual's .txt.
No download/client code; source pages are not redistributed. Dates are never imputed.
"""
import collections, datetime as dt, json, math, re, sys
from pathlib import Path
from lxml import html

SCORE = re.compile(r'(?<!\w)(\d+)\s*[-–—―]\s*(\d+)(?!\w)')
TOKEN = re.compile(r'(?<!\w)(?:\d+\s*[-–—―]\s*\d+|[WL]\s*[-–—―]\s*[WL])(?!\w)')
DIV = re.compile(r'^(?:Senior|Intermediate|Junior|Vets|Veterans)\b.*(?:Division|Cup|Plate|Trophy)|^(?:Premier Division|Division [A-Za-z]+)$',re.I)
WALK = re.compile(r'^[WL]\s*[-–—―]\s*[WL]$',re.I)
def txt(node): return ' '.join(node.text_content().split())
def tables(path):
    for t in html.parse(str(path)).xpath('//table'):
        rows = t.xpath('./tr|./tbody/tr|./thead/tr')
        if rows: yield [[txt(c) for c in r.xpath('./td|./th')] for r in rows]
def score(t):
    m = SCORE.fullmatch(t.strip())
    return tuple(map(int,m.groups())) if m else None
def fixture(date,season,division,home,away,goals):
    assert home and away and home!=away
    return (date,season,division,home,away,*goals)
def sal_dated(path):
    data, admin, uncertain = [],0,0
    rows=next(r for r in tables(path) if r[0] and re.match(r'^(Saturday|Sunday) \d',r[0][0]))
    date=division=None
    seen=set()
    for row in rows:
        if len(row)==1:
            try:
                date=dt.datetime.strptime(row[0],'%A %d %B %Y').date().isoformat()
                division=None
            except ValueError: division=row[0]
        elif len(row)==3 and date and division:
            home,away,value=row
            if not ('Division' in division or 'Cup' in division): continue
            g=score(value)
            if g:
                item=fixture(date,'2023/24',division,home,away,g)
                if item not in seen: data.append(item); seen.add(item)
            elif WALK.fullmatch(value): admin+=1
            else: uncertain+=1
    return data,admin,uncertain
def sal_grid(path):
    data,admin,uncertain=[],0,0
    rows=next(r for r in tables(path) if len(r)>10 and r[0][0]=='Senior Division 1' and r[0][1]!='P')
    i=0
    while i<len(rows):
        row=rows[i]
        if not row or not DIV.match(row[0]): i+=1;continue
        div=row[0]; n=len([c for c in row[1:] if c]); members=rows[i+1:i+n+1]
        if not n or any(len(r)<n+1 for r in members): raise ValueError((div,n))
        for j,r in enumerate(members):
            assert r[j+1]=='⚽',(div,j,r)
            for k,cell in enumerate(r[1:n+1]):
                if j==k: continue
                # Some triple-round-robin grids contain 2 results in one cell.
                tokens=TOKEN.findall(cell)
                if not tokens:
                    if cell: uncertain+=1
                    continue
                if TOKEN.sub('',cell).strip():
                    uncertain+=1
                    continue
                for t in tokens:
                    g=score(t)
                    if g: data.append(fixture(None,'2024/25',div,r[0],members[k][0],g))
                    else:admin+=1
        i+=n+1
    return data,admin,uncertain
def arthur_grid(path):
    rows=Path(path).read_text().splitlines()
    headers=[(i,re.search(r'(Premier Division|Division (?:One|Two|Three|Four|Five))\s+Pld',l)) for i,l in enumerate(rows)]
    data,admin,uncertain=[],0,0
    for i,m in headers:
        if not m:continue
        div=m.group(1); cut=m.start(); n={'Premier Division':10,'Division One':10,'Division Two':10,'Division Three':10,'Division Four':9,'Division Five':8}[div]
        # Standings are printed beside the grid. The first n rows are its home-team labels;
        # every non-diagonal cell must contain exactly one numeric or walkover token.
        members=[]
        for line in rows[i+1:i+n+1]:
            left=line[:cut]; matches=list(TOKEN.finditer(left))
            if len(matches)!=n-1:raise ValueError((div,len(matches),line))
            name=left[:matches[0].start()].strip()
            name=re.sub(r' (?:reserves|res)$',' II',name)
            if name=='Kings College Wimb/ II':name='KCS Old Boys II'
            members.append((name,[x.group() for x in matches]))
        assert len(set(x[0] for x in members))==n
        for j,(name,tokens) in enumerate(members):
            for k,t in zip([k for k in range(n) if k!=j],tokens):
                g=score(t)
                if g:data.append(fixture(None,'2022/23',div,name,members[k][0],g))
                else:admin+=1
    return data,admin,uncertain
def arthur_cup(paths):
    data,admin,uncertain=[],0,0
    seen=set()
    for p in paths:
        season=p.stem[-7:].replace('-','/')
        for rows in tables(p):
            for row in rows:
                if len(row)!=6:continue
                d=None
                for form in ('%d.%b.%Y','%d.%m.%Y','%d.%b'):
                    try:
                        d=dt.datetime.strptime(row[0].strip(),form)
                        if form=='%d.%b':
                            start=int(season[:4])
                            d=d.replace(year=start if d.month>=7 else start+1)
                        break
                    except ValueError:continue
                if d is None or d.date()>dt.date(2026,12,19):continue
                date=d.date().isoformat()
                home,away,value=row[1],row[5],row[3]
                if not home or not away:continue
                # AET scores and drawn scorelines before a penalty shootout are documented.
                # A dagger or other unexplained annotation is excluded for manual review.
                value=re.sub(r'\s+(?:AET|aet)$','',value).strip()
                value=re.sub(r'\s*\(\d+\s*[-–—―]\s*\d+\)$','',value).strip()
                g=score(value)
                if g:
                    f=fixture(date,season,'Arthur Dunn Cup',home,away,g)
                    if f not in seen: data.append(f);seen.add(f)
                elif WALK.fullmatch(value):admin+=1
                else:uncertain+=1
    return data,admin,uncertain

def estimate(matches):
    # All ratings within a season/division, independent relative strength.
    # Fixed regularized Bradley–Terry (draw=half outcome) and zero-centered scale.
    ratings=collections.defaultdict(float); counts=collections.Counter()
    for _,_,_,h,a,x,y in matches:counts.update([h,a])
    scale=400/math.log(10)
    prior=(scale/200)**2
    for _ in range(500):
        grad={n:-prior*v for n,v in ratings.items()}
        for _,_,_,h,a,x,y in matches:
            p=1/(1+math.exp(ratings[a]-ratings[h]))
            err=(1 if x>y else 0 if x<y else .5)-p
            grad[h]=grad.get(h,0)+err;grad[a]=grad.get(a,0)-err
        step=max((abs(v)/ (counts[n]+prior) for n,v in grad.items()),default=0)
        for n,g in grad.items():ratings[n]+=g/(counts[n]+prior)
        if step<1e-7:break
    return {n:round(1500+scale*ratings[n]) for n in counts}
def summarize(matches, dated):
    teams=collections.defaultdict(lambda: {'games':0,'wins':0,'draws':0,'losses':0,'elo':1500.,'peak':1500.})
    rr=estimate(matches)
    for _,_,_,h,a,x,y in sorted(matches,key=lambda m:((m[0] or ''),m[3],m[4],m[5],m[6])):
        p,q=teams[h],teams[a]
        outcome=1 if x>y else .5 if x==y else 0
        for t,win in [(p,outcome),(q,1-outcome)]:
            t['games']+=1;t['wins']+=win==1;t['draws']+=win==.5;t['losses']+=win==0
        if dated:
            adjustment=32*(outcome-1/(1+10**((q['elo']-p['elo'])/400)))
            p['elo']+=adjustment;q['elo']-=adjustment
            for t in (p,q):t['peak']=max(t['peak'],t['elo'])
    out=[]
    for name,t in teams.items():
        t['name']=name;t['strength']=rr[name]
        for key in ('elo','peak'):
            if dated:t[key]=round(t[key],1)
            else:del t[key]
        out.append(t)
    assert sum(t['games'] for t in out)==2*len(matches)
    return sorted(out,key=lambda t:(-t['strength'],t['name']))
def group_data(label,provider,source,record,dated):
    matches,admin,uncertain=record
    groups=collections.defaultdict(list)
    for m in matches:groups[(m[1],m[2])].append(m)
    out=[]
    for (season,division),sub in sorted(groups.items()):
        days=[m[0] for m in sub if m[0]]
        out.append(dict(season=season,division=division,games=len(sub),first=min(days) if days else None,last=max(days) if days else None,teams=summarize(sub,dated)))
    return dict(label=label,provider=provider,sources=source,dated=dated,games=len(matches),walkovers=admin,unparsed=uncertain,groups=out)
def linked_pool(label,matches,dated):
    # Do not pretend disconnected groups share a scale. Open-age cups supply bridges.
    graph=collections.defaultdict(set)
    for _,_,_,h,a,*_ in matches:
        graph[h].add(a);graph[a].add(h)
    components=[]
    remaining=set(graph)
    while remaining:
        todo=[min(remaining)];component=set()
        while todo:
            n=todo.pop()
            if n in component:continue
            component.add(n);todo.extend(graph[n]-component)
        remaining-=component;components.append(component)
    components.sort(key=lambda c:(-len(c),min(c)))
    out=[]
    for i,component in enumerate(components):
        sub=[m for m in matches if m[3] in component]
        days=[m[0] for m in sub if m[0]]
        out.append(dict(season=matches[0][1],division=f'Connected pool {i+1}',games=len(sub),first=min(days) if dated else None,last=max(days) if dated else None,teams=summarize(sub,dated)))
    return dict(label=label,dated=dated,games=len(matches),groups=out)

def main(src,out,recent=None):
    p=Path(src)
    sal='https://www.southernamateurleague.co.uk/2020-2040/'
    au='https://www.arthurianleague.co.uk/'
    cup_slugs=['2020-21-old-foresters','2021-22-old-reptonians','2022-23-old-reptonians','2023-24-old-reptonians','2024-25-old-foresters','2025-26-old-reptonians','2026-27-competition']
    datasets=[
        group_data('SAL 2023/24 dated results','Southern Amateur League',[sal+'sal-2023-2024'],sal_dated(p/'sal-2023-2024.html'),True),
        group_data('SAL 2024/25 score grids','Southern Amateur League',[sal+'sal-2024-2025'],sal_grid(p/'sal-2024-2025.html'),False),
        group_data('Arthurian 2022/23 score grids','Arthurian League',['https://www.fchd.info/lghist/2022-23_Arthurian.pdf'],arthur_grid(p/'arthurian-2022-23.txt'),False),
        group_data('Arthur Dunn Cup dated results','Arthurian League',[au+s+'.html' for s in cup_slugs],arthur_cup([p/f'arthurian-cup-{s[:7]}.html' for s in cup_slugs]),True)]
    sal_open=[m for m in sal_dated(p/'sal-2023-2024.html')[0] if not re.match(r'Vets|Veterans',m[2],re.I)]
    arth_league=arthur_grid(p/'arthurian-2022-23.txt')[0]
    arth_cup=[m for m in arthur_cup([p/'arthurian-cup-2022-23.html'])[0]]
    pools=[linked_pool('SAL 2023/24 · open-age league + cups',sal_open,True),
           linked_pool('Arthurian 2022/23 · league + Arthur Dunn Cup',arth_league+arth_cup,False)]
    if recent:
        from arthurian_recent import load, split, sources, LEAGUE, CUPS
        rows=load(recent)
        league,cups=split(rows)
        for label,comps,matches in [('Arthurian recent league results',LEAGUE,league),('Arthurian recent cups',CUPS,cups)]:
            d=group_data(label,'Arthurian League',sources(rows,comps),(matches,0,0),True)
            d['partial']=True
            datasets.append(d)
        dunn=arthur_cup([p/f'arthurian-cup-{s[:7]}.html' for s in cup_slugs])[0]
        recent_open=league+[m for m in cups if 'Veterans' not in m[2]]+[m for m in dunn if m[0]>='2023-07-01']
        pool=linked_pool('Arthurian recent connected league + cups',recent_open,True)
        pool['partial']=True
        for g in pool['groups']:g['season']='2023/24–2026/27'
        pools.append(pool)
    obj={'version':1,'scope':'2020/21 onwards','dataThrough':'2026-12-19','datasets':datasets,'pools':pools}
    for d in datasets:print(d['label'],d['games'],len(d['groups']),'walkovers',d['walkovers'],'unparsed',d['unparsed'])
    Path(out).write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':main(*sys.argv[1:])

