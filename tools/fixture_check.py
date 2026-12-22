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
log={}
for stamp,url in sorted(json.loads((out/'captures.json').read_text()),key=lambda r:r[0][:4]!='2022'):
    if stamp[:4]<'2022' or 'league-tables' in url or stamp in ['20220522194321','20230127041552','20231202181237','20240615102435']:continue
    try:
        doc=page(archive+'/web/'+stamp+'id_/'+url)
        rows=[];day=None
        for n in doc.select('h3,tr'):
            if n.name=='h3':
                try:day=str(dt.datetime.strptime(clean(n.get_text(' ',strip=True)),'%A, %B %d, %Y').date())
                except ValueError:day=None
                continue
            cells=[clean(c.get_text(' ',strip=True))[:65] for c in n.find_all('td',recursive=False)[:4]]
            if len(cells)<4:continue
            if day and 'pitch' in cells[0].lower():rows.append([day,*cells[1:]])
            elif 'league-tables' in url and cells[0].isdigit():rows.append(cells)
        log[stamp]=rows
        save(out/'lollard-scores.json',log)
    except Exception as e:
        log[stamp]=str(e)[:120]
        if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
save(out/'lollard-scores.json',log)
