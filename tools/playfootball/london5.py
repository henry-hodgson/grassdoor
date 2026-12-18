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
report={}
for host,path in [(WEB,'/results/'),(WEB,'/results/?division_id=2871&league_id=125&season_id=1043'),(WEB,'/tables/'),(PORTAL,'/Leagues/Standings?SportId=0&VenueId=0&LeagueId=75&SeasonId=1023&DivisionId=2856')]:
    try:
        s=BeautifulSoup(get(host,path),'html.parser')
        report[path]=[s.title.text, [str(x)[:170] for x in s.select('form#division_switch input,option[selected],h3')][:6],str(s.select_one('.home-team'))[:230],sorted(set(urlsplit(a.get('href','')).path for a in s.select('a') if any(w in a.get('href','').lower() for w in ['season','league','spawtz'])))[:15]]
    except Exception as e:report[path]=str(e)
report['rules']=str(rules[PORTAL])[:800]
save(OUT/'check.json',report)
