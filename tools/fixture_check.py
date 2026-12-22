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
q=urlencode(dict(url='playfiveaside.com/active-leagues/*',output='json',filter='statuscode:200',fl='timestamp,original',limit=20000))
rows=json.loads(get(archive,'/cdx/search/cdx?'+q))[1:]
captures=[[s,u] for s,u in rows if re.fullmatch(r'https?://(?:www\.)?playfiveaside\.com/active-leagues/[\w-]+/(?:fixtures-and-results|results-and-scorers)/?',u)]
save(out/'inner-list.json',captures)
import time
start=time.monotonic()
found={}
used=set()
for stamp,url in sorted(captures,reverse=True):
    if time.monotonic()-start>160 or len(found)>=42:break
    name=url.split('/')[4]
    if not re.search('stockwell|fulham|euston|bermondsey|london-bridge|kings-cross|old-street|shoreditch|waterloo|camden|brixton|pimlico|paddington|haggerston|clapham|islington|marylebone|victoria|whitechapel|canada-water|battersea|stratford',name):continue
    if name in used:continue
    used.add(name)
    try:
        doc=page(archive+'/web/'+stamp+'id_/'+url)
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
        found[stamp]=[url,str(e)[:80]]
        if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
save(out/'inner-results.json',found)
