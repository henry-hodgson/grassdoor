import json,re,sys,datetime as dt
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlencode
sys.path.insert(0,'tools/playfootball')
from london5 import get,BeautifulSoup,clean
from import_results import save
out=Path('data/fixture-check')
out.mkdir(exist_ok=True,parents=True)
def page(url):
    host='https://'+urlsplit(url).hostname
    return BeautifulSoup(get(host,url[len(host):]),'html.parser')
cj='https://www.football567.com/league/1009/Clapham-Junction-4G-6-a-side-Football-on-Tuesdays/fixtures'
vx='https://playfiveaside.com/active-leagues/vauxhall-thursday/'

def index(pattern):
    q=urlencode(dict(url=pattern,output='json',filter='statuscode:200',fl='timestamp,original',limit=5000))
    return json.loads(get('https://web.archive.org','/cdx/search/cdx?'+q))[1:]
def archive():
    data=[];errors={};extra={}
    for name,pattern in [('pf','portal.playfootball.net/Leagues/Standings*'),('dir','portal.playfootball.net/ActionController/LeagueList*'),('cj','www.football567.com/league/1009/*')]:
        try:
            source=index(pattern)
            extra[name]=[r for r in source if not re.search('player|profile|@|token|user',r[1],re.I) and (name!='pf' or re.fullmatch(r'https?://portal.playfootball.net/Leagues/Standings\?[A-Za-z0-9=&]+',r[1],re.I))]
        except Exception as e:extra[name]=str(e)[:100]
    save(out/'sources.json',extra)
    known=json.loads(Path('data/vauxhall/fixtures.json').read_text())
    for stamp,url in json.loads((out/'captures.json').read_text()):
        if 'league-tables' in url or any(stamp in row['source'] for row in known):continue
        link='https://web.archive.org/web/'+stamp+'id_/'+url
        try:
            s=page(link)
            matches=[];date=None
            for node in s.select('h3,tr'):
                if node.name=='h3':
                    try:date=dt.datetime.strptime(clean(node.get_text(' ',strip=True)),'%A, %B %d, %Y').date()
                    except ValueError:date=None
                    continue
                if not date or date.strftime('%Y%m%d')>=stamp[:8] or date.weekday()!=3:continue
                cells=[clean(c.get_text(' ',strip=True)) for c in node.find_all('td',recursive=False)]
                if len(cells)<4 or 'pitch' not in cells[0].lower():continue
                score=re.fullmatch(r'(\d+)\s*:\s*(\d+)',cells[2])
                if not score:continue
                x,y=map(int,score.groups())
                if x+y and max(len(cells[1]),len(cells[3]))<75:matches.append([date.isoformat(),cells[1],x,y,cells[3]])
            data.append(dict(source=link.replace('id_/','/'),matches=matches))
        except Exception as e:
            errors[stamp]=str(e)[:75]
            if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
    save(out/'vxmore.json',dict(data=data,errors=errors))
archive()
