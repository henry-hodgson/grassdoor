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
from compare import calculate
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
def collect():
    soup=BeautifulSoup(get(WEB,'/results/'),'html.parser')
    current={(int(o['value']),int(o['data-league_id']),int(o['data-season_id'])):clean(o.text) for o in soup.select('#division_switch option[data-league_id]')}
    directory=parse(get(PORTAL,'/ActionController/LeagueList'))
    for r in directory.rows:
        for cell,links in r:
            for href,name in links:
                if 'Standings' not in href:continue
                q=params(href)
                key=q['divisionid'],q['leagueid'],q['seasonid']
                current.setdefault(key,r[0][0].split(' - ')[0])
    labels={k[1]:v.split(':')[0].strip() for k,v in current.items()}
    keys=dict.fromkeys([*current,*(tuple(map(int,key.split('/'))) for key in json.loads(Path(__file__).with_name('london5-links.json').read_text()))])
    stats=Counter()
    games=[];titles={};coverage={};seen=set()
    for key in keys:
        d,l,s=key
        path='/results/?'+urlencode(dict(division_id=d,league_id=l,season_id=s))
        token='/'.join(map(str,key))
        file=CACHE/'london5'/('-'.join(map(str,key))+'.json')
        try:
            if not file.exists():
                source=BeautifulSoup(get(WEB,path),'html.parser')
                if not source.select_one('#division_switch'):raise ValueError('Missing results form')
                save(file,extract(source,key))
            label,rows,skipped=json.loads(file.read_text())
        except (ValueError,OSError) as e:
            if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):raise
            coverage[token]=dict(error=str(e)[:100]);stats['errors']+=1;continue
        stats['tables']+=1
        stats.update(skipped)
        league=OFFSET+l
        title=labels.get(l,label.split(':')[0].strip())
        coverage[token]=[label,len(rows),skipped]
        titles[f'{league}/{s}/{d}']=title
        for date,a,x,b,y,z in rows:
            signature=(league,date,a,b,z)
            if signature in seen:stats['duplicates']+=1;continue
            seen.add(signature)
            games.append([100000000+len(games),date,'',league,s,d,a,x,b,y,z])
    if not games:raise RuntimeError('No verified results')
    status=dict(stats,listed=len(current),rated=len(games),date=dt.date.today().isoformat())
    save(OUT/'coverage.json',dict(status=status,tables=coverage))
    return dict(games=games,titles=titles,status=status)

if __name__=='__main__':
    data=collect()
    output=calculate(data)
    save(OUT/'comparison.json',output)
