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
def check():
    for name,url in [('cj',cj),('vx',vx+'fixtures-and-results'),('pf','https://portal.playfootball.net/Leagues/Standings?LeagueId=3786&SeasonId=192&DivisionId=16866')]:
        try:
            s=page(url)
            links=list(dict.fromkeys(a['href'] for a in s.select('a[href]') if re.search('team|fixture|match|season|standing|archive|division|leagueid',a['href'],re.I) and 'player' not in a['href'].lower()))
            rows=[clean(x.get_text(' ',strip=True))[:140] for x in s.select('tr') if not x.find('table') and not re.search('scorer|cards|pom:',x.get_text(),re.I)]
            if name=='vx':rows=[x for x in rows if 'pitch' in x.lower()]
            save(out/(name+'.json'),dict(title=s.title.get_text()[:140],links=links[:80],rows=rows[:20],headings=[clean(h.get_text())[:65] for h in s.select('h3')][:24]))
        except Exception as e:save(out/(name+'.json'),dict(error=str(e)[:120]))
    try:
        q=urlencode(dict(url=vx+'*',output='json',filter='statuscode:200',fl='timestamp,original',from_='2020')).replace('from_=','from=')
        raw=json.loads(get('https://web.archive.org','/cdx/search/cdx?'+q))
        save(out/'captures.json',[r for r in raw if re.search('fixtures-and-results|results-and-scorers|league-tables',r[1])][:150])
    except Exception as e:save(out/'captures.json',dict(error=str(e)[:120]))
check()
