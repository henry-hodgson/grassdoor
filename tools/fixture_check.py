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

archive='https://web.archive.org'
captures=json.loads((out/'inner-list.json').read_text())
previous=json.loads((out/'inner-results.json').read_text())
import signal
def timeout(*args):raise TimeoutError('archive timeout')
signal.signal(signal.SIGALRM,timeout)
eligible=["acton-tuesday-7-aside-football","bermondsey-wednesday-6-aside-4g","euston-monday-4g","euston-thursday-5-aside","euston-tuesday-early-4g","fulham-premiership","kings-cross-wednesday-4g","london-bridge-mixed-league-champ","london-bridge-mixed-prem","london-bridge-thursday-prem","old-street-monday","shoreditch-tuesday-4g","stockwell--vauxhall-6aside","stockwell-tuesday","stockwell-wednesday","camden-tuesday-5-a-side","camden-tuesday-5aside","waterloo-fiveaside-tuesday","waterloo-fiveaside-thursday","liverpool-st-corporate-5aside","vauxhall-monday-5-a-side","old-street-monday-fiveaside","vauxhall--waterloo-sixaside","euston-tuesday-4g","london-bridge-thursday-5-aside-champ","shoreditch-monday-4g","brixton-monday-4g","brixton-thursday","hackney-tuesday-premiership-7-a-side-5","borough-wednesday-4g","russell-square-wednesday"]
import time
start=time.monotonic()
found={}
used=set()
for stamp,url in sorted(captures,key=lambda x:(x[1].endswith("fixtures-and-results"),x[0]),reverse=True):
    if time.monotonic()-start>160 or len(found)>=42:break
    name=url.split('/')[4]
    if name not in eligible or stamp in previous:continue
    if name in used:continue
    used.add(name)
    try:
        signal.alarm(7)
        doc=page(archive+'/web/'+stamp+'id_/'+url)
        signal.alarm(0)
        data=[];day=None
        for node in doc.select('h3,tr'):
            if node.name=='h3':
                try:day=dt.datetime.strptime(clean(node.get_text(' ',strip=True)),'%A, %B %d, %Y').date()
                except ValueError:day=None
                continue
            if not day or day.strftime('%Y%m%d')>=stamp[:8]:continue
            c=[clean(t.get_text(' ',strip=True)).removeprefix('PAY ') for t in node.find_all('td',recursive=False)[:4]]
            if len(c)!=4 or 'pitch' not in c[0].lower():continue
            m=re.fullmatch(r'(\d+)\s*:\s*(\d+)',c[2])
            if m:data.append([str(day),c[1],int(m[1]),int(m[2]),c[3]])
        found[stamp]=[url,data]
    except Exception as e:
        signal.alarm(0)
        found[stamp]=[url,str(e)[:80]]
        if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
save(out/'inner-more.json',found)
