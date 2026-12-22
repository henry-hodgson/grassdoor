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
# Check alternative public result and table pages for archived Vauxhall Thursday seasons.
report={}
for pattern in ['playfiveaside.com/active-leagues/vauxhall-thursday*','playfiveaside.com/active-leagues/oval-thursday*','playfiveaside.com/active-leagues/*']:
    try:
        rows=index(pattern)
        report[pattern]=[[stamp,url] for stamp,url in rows if '2021'<=stamp[:4]<='2023' and re.search('vauxhall|oval|lollard|west-jam',url,re.I) and re.search('results|fixtures|tables|standings|west-jam',url,re.I) and '?' not in url]
    except Exception as e:
        report[pattern]=str(e)[:80]
        if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
save(out/'vauxhall-index.json',report)
