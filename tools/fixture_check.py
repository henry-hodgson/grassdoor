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
# Verify early Vauxhall archive captures for West Jam without collecting scorer names.
log={}
for stamp,url in json.loads((out/'captures.json').read_text()):
    if stamp[:4] not in ('2021','2022') or (stamp[:6]>='202107' and 'league-tables' not in url):continue
    try:
        doc=page('https://web.archive.org/web/'+stamp+'id_/'+url)
        data=[]
        day=None
        for node in doc.select('h3,tr'):
            if node.name=='h3':
                try:day=dt.datetime.strptime(clean(node.get_text(' ',strip=True)),'%A, %B %d, %Y').date()
                except ValueError:day=None
                continue
            cells=[clean(c.get_text(' ',strip=True)) for c in node.find_all('td',recursive=False)]
            if len(cells)<4 or not re.search(r'west\s*jam|jest\s*wam',' '.join(cells[:4]),re.I):continue
            if 'league-tables' in url:data.append(cells[:7])
            elif day and day.strftime('%Y%m%d')<stamp[:8] and 'pitch' in cells[0].lower():data.append([day.isoformat(),*cells[1:4]])
        log[stamp]=data
    except Exception as e:
        log[stamp]=str(e)[:70]
        if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
save(out/'early-vauxhall.json',log)
