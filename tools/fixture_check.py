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

root='https://playfiveaside.com'
report={}
for url in [root+'/active-leagues',root+'/',root+'/active-leagues/stockwell-wednesday/fixtures-and-results','https://www.football567.com/','https://www.football567.com/league/1009/Clapham-Junction-4G-6-a-side-Football-on-Tuesdays/fixtures','https://www.powerleague.com/location/vauxhall']:
    try:
        doc=page(url)
        report[url]=dict(links=list(dict.fromkeys((a['href'],clean(a.get_text(' ',strip=True))[:90]) for a in doc.select('a[href]') if 'league' in a['href'].lower() or 'result' in a['href'].lower()))[:350],headings=[clean(n.get_text(' ',strip=True))[:80] for n in doc.select('h1,h2,h3')][:15],rows=[[clean(c.get_text(' ',strip=True))[:60] for c in n.select('td')[:4]] for n in doc.select('tr')[:4]])
    except Exception as e:report[url]=str(e)[:150]
save(out/'sites.json',report)
