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
    from import_results import Client,ROOT,standings,parse,address,extract,seeds,profiles
    from bs4 import BeautifulSoup
    from collections import deque
    import re
    path=Path('tools/playfootball/archive-links.json')
    links=json.loads(path.read_text())
    client=Client()
    from import_results import UA,team,EMPTY
    old=json.loads((CACHE/'input.json').read_text())
    known={row[0] for row in old['games']}
    checks=[];matches={};new={}
    for league,seasonids in [(3792,[164,166,167,169,170,171,172,174,175,176,177,180,181,182,183]),(3786,[180,181,182,183,185,186,187,190,191,192])]:
        for season in seasonids:
            k=(league,season,0)
            try:t=client.page(address(k))
            except OSError as ex:
                if getattr(ex,'code',0) in (403,429) or isinstance(ex,PermissionError):raise
                checks.append([k,str(ex)[:60]])
                continue
            title=' '.join(t.title.split())
            if ('elephant' if league==3792 else 'oval wednesday') not in title.lower():continue
            rows,skip=extract(t,k)
            rated={r[0]:r for r in rows}
            extra=[r for r in rows if r[0] not in known]
            if extra and not (CACHE/'tables'/('-'.join(map(str,k))+'.json')).exists() and all(pk[1]==season for _,_,pk in profiles(t)):
                key='/'.join(map(str,k))
                links[key]=address(k)
                save(CACHE/'tables'/('-'.join(map(str,k))+'.json'),[title,extra,{},sorted(set(i for i,n,_ in profiles(t)))])
                new[key]=len(extra)
            checks.append([k,title,len(rows),len(extra),skip])
            for r in t.rows:
                if len(r)!=5:continue
                a,b=team(r[2]),team(r[4])
                if not a or not b:continue
                if not any(i in (44810,46397) or re.search(r'west\s*jam|jest\s*wam',n,re.I) for i,n in [a,b]):continue
                score=re.fullmatch(r'(\d+)\s*[-–]\s*(\d+)\s*(?:LIVE)?',r[3][0])
                mid=next((int(m[1]) for u,_ in r[3][1] if (m:=re.search(r'/football/(\d+)',u))),None)
                if not score or not mid:continue
                x,y=map(int,score.groups())
                if mid in rated:matches[mid]=[rated[mid][1],league,season,*a,x,y,*b,mid in known]
                elif sorted((x,y))==[0,8]:matches[mid]=['excluded',league,season]
                else:matches[mid]=['other',league,season]
    save(Path('data/playfootball/check.json'),dict(checks=checks,matches=matches,extra=new))
    save(path,links)
    if new:
        collect(15,0)
        export()
