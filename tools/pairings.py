import json,sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,'tools/playfootball')
from import_results import CACHE,save,collect
from compare import calculate

def pairs(data):
    # Aggregate by league and opponents. Team keys stay local to the provider.
    grouped={}
    for _,day,_,league,_,_,a,_,b,_,result in sorted(data['games'],key=lambda r:r[1]):
        if a>b:a,b,result=b,a,-result
        row=grouped.setdefault((league,a,b),[0,0,0,day,day])
        row[1-result]+=1
        row[4]=day
    return [[*k,*r] for k,r in grouped.items()]
if __name__=='__main__':
    def export():
        data=json.loads((CACHE/'input.json').read_text())
        if data['status']['rated']<10539:raise ValueError('Incomplete cache')
        save(Path('data/playfootball/pairs.json'),pairs(data))
        save(Path('data/playfootball/audited.json'),calculate(data))
    from import_results import Client,ROOT,standings,parse
    import time
    from urllib.request import Request,urlopen
    from urllib.robotparser import RobotFileParser
    from import_results import UA
    from urllib.parse import urlencode
    path=Path('tools/playfootball/archive-links.json')
    links=json.loads(path.read_text())
    links.update({"3309/186/14883":"https://portal.playfootball.net/Leagues/Statistics?DivisionId=14883&LeagueId=3309&Level=Division&SeasonId=186&VenueId=0","3884/165/0":"https://portal.playfootball.net/Leagues/Fixtures?DivisionId=0&LeagueId=3884&SeasonId=165&SportId=0&VenueId=0"})
    log=[]
    root='https://web.archive.org'
    robots=RobotFileParser()
    def page(path):
        url=root+path
        if path!='/robots.txt' and not robots.can_fetch(UA,url):raise PermissionError(path)
        time.sleep(max(1.5,robots.crawl_delay(UA) or 0))
        with urlopen(Request(url,headers={'User-Agent':UA}),timeout=18) as r:
            if not r.url.startswith(root+'/'):raise ValueError("Unexpected domain")
            return r.read(6000000).decode('utf8','replace')
    try:
        from urllib.error import HTTPError
        try:robots.parse(page('/robots.txt').splitlines())
        except HTTPError as e:
            if e.code!=404:raise
            robots.parse([])
        params=urlencode(dict(url=ROOT,output='json',fl='timestamp,original',filter='statuscode:200',collapse='timestamp:6'))
        archived=json.loads(page('/cdx/search/cdx?'+params))[1:]
        log.append(len(archived))
        for stamp,url in archived[-55:]:
            if url.split('://')[-1]!=ROOT.split('://')[-1]:continue
            source='/web/'+stamp+'id_/'+url
            try:
                t=parse(page(source))
                before=len(links)
                for k,label in standings(t):links.setdefault('/'.join(map(str,k)),root+source)
                log.append([stamp,len(links)-before])
            except (OSError,ValueError) as e:
                log.append(str(e)[:80])
                if getattr(e,'code',None) in (403,429) or isinstance(e,PermissionError):break
    except Exception as e:log.append(str(e)[:100])
    save(path,links)
    save(Path('data/playfootball/check.json'),log)
    collect(65,0)
    export()
