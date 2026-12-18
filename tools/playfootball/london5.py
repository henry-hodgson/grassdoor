"""Read public team scores and standings for London 5-a-side."""
from bs4 import BeautifulSoup
import datetime as dt, json, re, time
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser
from import_results import UA,save,clean,params,parse
WEB='https://5aside.org'
PORTAL='https://london5aside.spawtz.com'
OUT=Path('data/london5')
rules={}
def download(host,path):
    time.sleep(max(1.1,rules[host].crawl_delay(UA) or 0))
    with urlopen(Request(host+path,headers={'User-Agent':UA}),timeout=25) as r:
        if urlsplit(r.url).hostname!=urlsplit(host).hostname:raise ValueError('Redirect to '+str((urlsplit(r.url).hostname,urlsplit(r.url).path[:90])))
        return r.read(10000000).decode('utf-8-sig','replace')
def get(host,path):
    if host not in rules:
        rules[host]=RobotFileParser()
        try:rules[host].parse(download(host,'/robots.txt').splitlines())
        except HTTPError as e:
            if e.code!=404:raise
            rules[host].parse([])
    if not rules[host].can_fetch(UA,host+path):raise PermissionError(path)
    return download(host,path)

from collections import Counter
from import_results import CACHE, EMPTY
from compare import calculate, format_of
OFFSET=1000000
KIT=re.compile(r'\s*\((?:(?:light|dark|royal|navy|sky|black|blue|white|red|purple|yellow|green|claret|gold|orange|pink|grey|gray|maroon|turquoise|lime|shirts?|stripes?|and|/|&|-|\s)+)\)\s*$',re.I)
def side(node,key):
    a=node.select_one('a[href]')
    if not a:return None
    q=params(a['href'])
    if (q.get('divisionid'),q.get('leagueid'),q.get('seasonid'))!=key or not q.get('teamid'):return None
    return [OFFSET+q['teamid'],KIT.sub('',clean(a.get_text(' ',strip=True))).strip()]
def extract(s,key):
    rows=[]
    skip=Counter()
    day=None
    for node in s.select('h3,.home-team'):
        if node.name=='h3':
            try:day=dt.datetime.strptime(clean(node.get_text()),'%a %d %b %Y').date()
            except ValueError:day=None
            continue
        away=node.parent.select_one('.away-team')
        score=node.parent.select_one('.score')
        if not score or not away:continue
        goals=re.fullmatch(r'(\d+)\s*[-–:]\s*(\d+)',clean(score.get_text(' ',strip=True)))
        if not goals:continue
        a,b=side(node,key),side(away,key)
        if not a or not b or not day or a[0]==b[0]:skip['unresolved']+=1;continue
        if day>dt.date.today():continue
        if any(EMPTY.search(t[1]) or re.search(r'vacan|team needed|space available|team required|bye week',t[1],re.I) for t in (a,b)):
            skip['vacancies']+=1;continue
        x,y=map(int,goals.groups())
        if sorted((x,y))==[0,8]:skip['presumedWalkovers']+=1;continue
        rows.append([day.isoformat(),*a,*b,(x>y)-(x<y)])
    h=s.select_one('h3.small')
    title=clean(h.find_previous(string=lambda t:t.strip() and t.parent.name not in ['script','style','option']).strip())[:100] if h else ''
    return [title,rows,skip]
def past(tid,key):
    d,l,s=key
    file=CACHE/'london5'/'past'/f'{tid}.json'
    if file.exists():return json.loads(file.read_text())
    path=f'/SpawtzSkin/Fixtures/TeamProfile.aspx?TeamId={tid}&LeagueId={l}&SeasonId={s}&DivisionId={d}'
    t=parse(get(PORTAL,path))
    previous={}
    for href,label in t.links:
        if urlsplit(href).hostname not in ('www.5aside.org','5aside.org'):continue
        q=params(href)
        if all(k in q for k in ['division_id','league_id','season_id']):
            previous['/'.join(str(q[k]) for k in ['division_id','league_id','season_id'])]=label
    save(file,previous)
    return previous
def discover(limit):
    # Long-standing teams often provide a full sequence of previous seasons.
    seeds={}
    for file in sorted((CACHE/'london5').glob('*.json')):
        key=tuple(map(int,file.stem.split('-')))
        if len(key)!=3:continue
        _,rows,_=json.loads(file.read_text())
        for day,a,x,b,y,z in rows:
            for tid in (a-OFFSET,b-OFFSET):
                if tid not in seeds or seeds[tid][0]<day:seeds[tid]=(day,key)
    def rank(tid):
        day,(d,l,s)=seeds[tid]
        year=int(day[:4])
        return (year<2021,abs(year-2022),l not in [116,125,12,2,5,31,53,67,63],tid)
    links={};calls=0;errors=[]
    history=OUT/'history.json'
    if history.exists():links.update(json.loads(history.read_text())['links'])
    by_league={}
    for tid in sorted(seeds,key=rank):
        by_league.setdefault(seeds[tid][1][1],[]).append(tid)
    for tid in [ts[i] for i in range(len(seeds)) for ts in by_league.values() if i<len(ts)]:
        cached=(CACHE/'london5'/'past'/f'{tid}.json').exists()
        if not cached and (calls>=limit or seeds[tid][1][1] not in (51,52,65,67,68,69,102,115,116,125)):continue
        try:
            if not cached:calls+=1
            links.update(past(tid,seeds[tid][1]))
        except (ValueError,OSError) as e:
            if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):raise
            errors.append(str(e)[:100])
            if len(errors)>=5:break
    save(OUT/'history.json',dict(profiles=len(seeds),calls=calls,links=links,errors=errors))
    return links

def collect(links):
    soup=BeautifulSoup(get(WEB,'/results/'),'html.parser')
    current={(int(o['value']),int(o['data-league_id']),int(o['data-season_id'])):clean(o.text) for o in soup.select('#division_switch option[data-league_id]')}
    directory=parse(get(PORTAL,'/ActionController/LeagueList'))
    for r in directory.rows:
        for cell,anchors in r:
            for href,name in anchors:
                if 'Standings' not in href:continue
                q=params(href)
                key=q['divisionid'],q['leagueid'],q['seasonid']
                current.setdefault(key,r[0][0].split(' - ')[0])
    labels={k[1]:v.split(':')[0].strip() for k,v in current.items()}
    keys=dict.fromkeys([*current,*(tuple(map(int,key.split('/'))) for key in json.loads(Path(__file__).with_name('london5-links.json').read_text()))])
    for token,label in sorted(links.items()):
        d,l,s=map(int,token.split('/'))
        name=label.split(' - ')[0]
        if re.search(r"[567][- ]a[- ]side",label,re.I):
            name+=' '+re.search(r"[567][- ]a[- ]side",label,re.I)[0] if not re.search(r"[567][- ]a[- ]side",name,re.I) else ''
        if name:labels.setdefault(l,name)
        if re.search(r'202[12]',label) or (400<=s<600) or (l in (51,52,65,67,68,69,102,115,116,125) and '2023' in label):keys[d,l,s]=None
    for league_id,title in {"8":"Battersea (Harris Academy) Monday 5-a-side","9":"Battersea (Harris Academy) Wednesday Premiership 5-a-side","13":"Clapham North Tuesday League","28":"Clapham Junction Thursday","35":"Brixton Sunday Premiership","63":"Brixton EGA Thursday 5-a-side","65":"London Bridge Monday Premiership","67":"London Bridge (Marl. Gardens) Tuesday Championship 5-a-side","69":"London Bridge Thursday (MG) Tier 2","70":"Brixton MLC Monday 5-a-side","76":"Battersea Wednesday Championship","84":"Shoreditch Thursday Premiership 5-a-side","129":"Kings Cross (Calthorpe Garden)"}.items():
        if int(league_id) not in labels or 'a-side' in title:
            labels[int(league_id)]=title
    formats={}
    for token,label in links.items():
        size=format_of(label)
        if size:formats.setdefault(int(token.split('/')[1]),set()).add(size)
    for league,sizes in formats.items():
        if len(sizes)==1 and league in labels and not format_of(labels[league]):
            labels[league]+=f' {next(iter(sizes))}-a-side'
    # Process every linked division, prioritising gaps at the reference venues.
    pending=[tuple(map(int,t.split('/'))) for t in links]
    for d,l,s in sorted(pending,key=lambda k:(k[1] not in (51,52,65,67,68,69,102,115,116,125),-k[2])):
        if d and l and s:keys[d,l,s]=None
    stats=Counter()
    yearCounts=Counter()
    west=[]
    games=[];titles={};coverage={};seen=set()
    import os
    max_new=int(os.getenv("MAX_NEW","100000"))
    fetched=0
    for key in keys:
        d,l,s=key
        path='/results/?'+urlencode(dict(division_id=d,league_id=l,season_id=s))
        token='/'.join(map(str,key))
        file=CACHE/'london5'/('-'.join(map(str,key))+'.json')
        try:
            if not file.exists():
                if fetched>=max_new:
                    stats["pending"]+=1
                    continue
                fetched+=1
                source=BeautifulSoup(get(WEB,path),'html.parser')
                if not source.select_one('#division_switch'):raise ValueError('Missing results form')
                save(file,extract(source,key))
            label,rows,skipped=json.loads(file.read_text())
        except (ValueError,OSError) as e:
            if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):raise
            if stats['errors']>=8:raise
            coverage[token]=dict(error=str(e)[:100]);stats['errors']+=1;continue
        stats['tables']+=1
        stats.update(skipped)
        league=OFFSET+l
        title=labels.get(l,'Archived league '+str(l))
        coverage[token]=[title,len(rows),skipped]
        titles[f'{league}/{s}/{d}']=title
        for date,a,x,b,y,z in rows:
            if any(re.search(r'^bye\b|^team name tbc|^tbc$|^no (game|fixture)',n,re.I) for n in [x,y]):
                stats['byes']+=1;continue
            if any(re.search(r'west.{0,5}jam|jest.{0,5}wam|westham|west ham|jam fc|we[s5]t\s*j|\bjam\b',n,re.I) for n in [x,y]):west.append([token,title,date,a,x,b,y,z])
            signature=(league,date,a,b,z)
            if signature in seen:stats['duplicates']+=1;continue
            seen.add(signature)
            yearCounts[date[:4]]+=1
            games.append([100000000+len(games),date,'',league,s,d,a,x,b,y,z])
    if not games:raise RuntimeError('No verified results')
    status=dict(stats,listed=len(current),rated=len(games),date=dt.date.today().isoformat())
    save(OUT/'coverage.json',dict(status=status,tables=coverage,years=yearCounts,west=west))
    return dict(games=games,titles=titles,status=status)

if __name__=='__main__':
    import sys
    data=collect(discover(int(sys.argv[1]) if len(sys.argv)>1 else 0))
    output=calculate(data)
    save(OUT/'comparison.json',output)
