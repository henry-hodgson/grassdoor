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
        if urlsplit(r.url).hostname!=urlsplit(host).hostname:raise ValueError('Unexpected redirect')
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
try:
    soup=BeautifulSoup(get(WEB,'/results/'),'html.parser')
    report['form']=[str(x)[:210] for x in soup.select('form,select,input:not([type=hidden]),option') if x.name!='option' or 'tabard' in x.text.lower()][:25]
    a=soup.find('a',href=re.compile('TeamProfile',re.I))
    if a:report['markup']=str(a.parent.parent)[:600]
    report['options']=len(soup.select('option'))
except Exception as e:report['WEB']=str(e)
try:
    t=parse(get(PORTAL,'/ActionController/LeagueList'))
    links=[u for u,n in t.links if 'standings' in u.lower()]
    report['links']=[len(links),links[:2]]
    t=parse(get(PORTAL,links[0].strip()))
    report['standings']=[t.title,str([r for r in t.rows if len(r)==5][:1])[:580],len(t.rows),rules[PORTAL].can_fetch(UA,PORTAL+'/Leagues/TeamProfile')]
except Exception as e:report['portal']=str(e)
save(OUT/'source.json',report)
