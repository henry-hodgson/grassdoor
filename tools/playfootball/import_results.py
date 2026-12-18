"""Collect public PlayFootball results. No authentication, personal profiles or speculative IDs."""
import argparse, collections, datetime as dt, html.parser, json, os, re, sys, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.robotparser import RobotFileParser

BASE='https://portal.playfootball.net'
ROOT=BASE+'/ActionController/LeagueList'
OUT=Path('data/playfootball')
UA='GrassfloorResults/1.0 (+https://github.com/henry-hodgson/grassdoor)'
CACHE=Path(os.getenv('GRASSFLOOR_CACHE','.grassfloor-cache'))
EMPTY=re.compile(r'call\s*now|#market road\s*\d|^vacant$|^bye$|^team wanted',re.I)
def save(p,x):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    tmp.replace(p)
def clean(x): return ' '.join(x.split())

class Table(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]; self.rows=[]; self.row=None; self.cell=None; self.a=None
        self.title=''; self.t=False
    def handle_starttag(self,tag,attrs):
        if tag=='title': self.t=True
        if tag=='tr': self.row=[]
        if tag in ('td','th'): self.cell=['',[]]
        if tag=='a': self.a=[dict(attrs).get('href') or '','']
    def handle_data(self,s):
        if self.t: self.title+=s
        if self.cell is not None: self.cell[0]+=s
        if self.a is not None: self.a[1]+=s
    def handle_endtag(self,tag):
        if tag=='title': self.t=False
        if tag=='a' and self.a is not None:
            self.a[1]=clean(self.a[1])
            self.links.append(self.a)
            if self.cell is not None:self.cell[1].append(self.a)
            self.a=None
        if tag in ('td','th') and self.cell is not None:
            self.cell[0]=clean(self.cell[0])
            if self.row is not None:self.row.append(self.cell)
            self.cell=None
        if tag=='tr' and self.row is not None:
            self.rows.append(self.row);self.row=None
def parse(body):
    t=Table();t.feed(body);return t
def params(href):
    return {k.lower():int(v[0]) for k,v in parse_qs(urlsplit(href).query).items() if v[0].strip().isdigit()}
def link(href,kind):
    u=urlsplit(urljoin(BASE,href))
    if u.hostname!='portal.playfootball.net' or u.path.lower().removesuffix('.aspx')!='/leagues/'+kind.lower():return
    q=params(href)
    if not all(k in q for k in ('leagueid','seasonid','divisionid')):return
    return (q['leagueid'],q['seasonid'],q['divisionid'])
def standings(t):
    for href,name in t.links:
        k=link(href,'Standings')
        if k:yield k,name
def profiles(t):
    for href,name in t.links:
        k=link(href,'TeamProfile')
        if k and name and not EMPTY.search(name):
            tid=params(href).get('teamid')
            if tid:yield tid,name,k
def team(c):
    for u,n in c[1]:
        tid=params(u).get('teamid')
        if tid and n:return tid,n
def extract(t,key):
    day=None;games=[];skipped=collections.Counter()
    for r in t.rows:
        if len(r)==1:
            for fmt in ('%A %d %b %Y','%A %d %B %Y'):
                try: day=dt.datetime.strptime(r[0][0],fmt).date().isoformat();break
                except ValueError:pass
        if len(r)!=5:continue
        score=re.fullmatch(r'(\d+)\s*[-–]\s*(\d+)\s*(?:LIVE)?',r[3][0])
        if not score:continue
        a,b=team(r[2]),team(r[4])
        mid=next((m[1] for u,_ in r[3][1] if (m:=re.search(r'/football/(\d+)',u))),None)
        if day and day>dt.date.today().isoformat():continue
        if not day or not a or not b or not mid:
            skipped['unresolved']+=1;continue
        if EMPTY.search(a[1]) or EMPTY.search(b[1]):
            skipped['vacancies']+=1;continue
        x,y=map(int,score.groups())
        if sorted((x,y))==[0,8] or mid=='680638':
            skipped['presumedWalkovers']+=1;continue
        games.append([int(mid),day,r[0][0],*key,*a,*b,(x>y)-(x<y)])
    return games,skipped

def address(k,tid=None):
    l,s,d=k
    page='TeamProfile' if tid else 'Standings'
    return f'{BASE}/Leagues/{page}?LeagueId={l}&SeasonId={s}&DivisionId={d}'+(f'&VenueId=0&TeamId={tid}' if tid else '')

class Client:
    def __init__(self):
        self.last=0;self.delay=1.05;self.rules=RobotFileParser()
        try:self.rules.parse(self.download(BASE+'/robots.txt').splitlines())
        except HTTPError as e:
            if e.code!=404:raise
            self.rules.parse([])
        self.delay=max(self.delay,self.rules.crawl_delay(UA) or 0)
    def download(self,u):
        time.sleep(max(0,self.delay+self.last-time.monotonic()))
        self.last=time.monotonic()
        with urlopen(Request(u,headers={'User-Agent':UA}),timeout=25) as r:
            if urlsplit(r.url).hostname!='portal.playfootball.net':raise ValueError('Unexpected redirect')
            return r.read(12000000).decode('utf-8-sig','replace')
    def page(self,u):
        if not self.rules.can_fetch(UA,u):raise PermissionError('Disallowed by robots.txt')
        return parse(self.download(u))

def collect(minutes,limit):
    start=time.monotonic()
    client=Client();directory=client.page(ROOT)
    current=dict(standings(directory))
    print("Directory",directory.title[:120],len(directory.links),len(directory.rows),[urlsplit(u).path[:70] for u,n in directory.links if "standing" in u.lower()][:3],flush=True)
    if not current:print("Directory unavailable, checking previously documented tables")
    print('Standings links',len(current),flush=True)
    queue=collections.deque();known=set();teams=set()
    def add(k):
        if k not in known:known.add(k);queue.append((k,None))
    def priority(k):
        label=current.get(k,'')
        return ('holding' in label.lower(),k[1]>192,k[0] not in (3786,3792,4004,4003),k)
    for l,s,d in seeds():add((l,s,d))
    for k in sorted(current,key=priority):add(k)
    index_path=Path(__file__).with_name('archive-links.json')
    for record in json.loads(index_path.read_text()):add(tuple(map(int,record.split('/'))))
    games={};titles={};log=collections.Counter();failures=[];requests=0
    def snapshot():
        status=dict(log,listed=len(current),discovered=len(known),pending=len(queue),errors=len(failures),rated=len(games),date=dt.date.today().isoformat())
        save(CACHE/'input.json',dict(games=list(games.values()),titles=titles,status=status))
        print(status,flush=True)
    try:
        while queue and time.monotonic()-start<60*minutes and (not limit or requests<limit):
            k,tid=queue.popleft()
            path=CACHE/('profiles/'+str(tid)+'.json' if tid else 'tables/'+'-'.join(map(str,k))+'.json')
            if path.exists():data=json.loads(path.read_text())
            else:
                requests+=1
                try:
                    t=client.page(address(k,tid))
                    if tid:
                        data=[list(key) for key,label in standings(t)]
                    else:
                        if 'standing' not in t.title.lower():raise ValueError('No standings title')
                        rows,skip=extract(t,k)
                        
                        data=[clean(t.title),rows,skip,sorted(set(i for i,n,_ in profiles(t)))]
                    save(path,data)
                except (OSError,ValueError) as e:
                    print('Fetch failed',k,tid,str(e)[:160],flush=True);failures.append([k,tid])
                    if isinstance(e,PermissionError) or getattr(e,'code',None) in (403,429) or len(failures)>=100:
                        log['halted']=1
                        break
                    continue
            if tid:
                log['profiles']+=1
                for key in data:
                    key=tuple(key)
                    if key not in known:known.add(key);queue.appendleft((key,None))
            else:
                title,rows,skip,ids=data
                titles['/'.join(map(str,k))]=title
                log['tables']+=1;log.update(skip)
                if 'holding league' in title.lower() or 'holding season' in title.lower():
                    log['holdingTables']+=1
                    continue
                for row in rows:
                    old=games.get(row[0])
                    if old and old[1:3]+old[6:]!=row[1:3]+row[6:]:log["conflicts"]+=1
                    games.setdefault(row[0],row)
                for i in ids:
                    if i not in teams:
                        teams.add(i)
                        if client.rules.can_fetch(UA,address(k,i)):queue.append((k,i))
                        else:log['profilesExcluded']+=1
            if (log['profiles']+log['tables'])%500==0:snapshot()
    finally:snapshot()
    if log['halted']:raise RuntimeError('Import halted by remote response or error limit')
    if not games:raise ValueError('No verified games')
def seeds():
    for l,group in [(3786,'158/11843 164/11934/11935 166/12226/12227 167/12411/12412 169/12598/12599 170/12794/12795 171/12964/12965 172/13156/13157 174/13384/13385 175/13569/13570 176/13846/13847 180/14042/14043 181/14237/14238 182/14460/14461 183/14640/14641 185/14878/14879 186/15068/15069 187/15247/15248 190/15486/15487 191/16660/16661 192/16866/16867'),(3792,'164/11954 166/12202/12295 167/12326 169/12554 170/12817 171/13042 174/13291 175/13541/0 176/13684 177/13758 180/13909 181/14175 182/0 183/14434'),(4004,'185/15273 190/15485 191/16704 192/16880'),(4003,'185/15272 190/15393 191/16621 192/16766')]:
        for pair in group.split():
            s,*div=map(int,pair.split('/'))
            for d in div:yield l,s,d
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--minutes',type=float,default=330);p.add_argument('--limit',type=int,default=0)
    a=p.parse_args();collect(a.minutes,a.limit)
