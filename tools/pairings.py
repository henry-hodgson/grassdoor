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
    current=dict(standings(client.page(ROOT)))
    queue=deque(k for k in current if k[0]==3784)
    for div in (15396,15397):
        links[f'3784/190/{div}']=f'https://www.playfootball.net/venues/oval/players-lounge/3784/{div}/190'
    # Season 190 is fully covered by the two individual tables.
    links.pop('3784/190/0',None)
    queue.extend(tuple(map(int,k.split('/'))) for k in links if k.startswith('3784/'))
    # League-wide standings for historical season identifiers used at Oval.
    queue.extend((3784,s,0) for s in (177,178,179))
    seen=set()
    log=[]
    while queue and len(seen)<85:
        k=queue.popleft()
        if k in seen:continue
        seen.add(k)
        url=address(k)
        cached=CACHE/'tables'/('-'.join(map(str,k))+'.json')
        if k[1]!=192 and cached.exists():
            title,rows,skips,_=json.loads(cached.read_text())
            dates=sorted(r[1] for r in rows)
            log.append([k,title,len(rows),skips,dates[:1],dates[-1:]])
            continue
        if not client.rules.can_fetch('GrassfloorResults/1.0',url):break
        try:
            body=client.download(url)
        except OSError as ex:
            log.append([k,str(ex)[:60]])
            if getattr(ex,'code',None) in (403,429):raise
            continue
        t=parse(body)
        title=' '.join(t.title.split())
        rows,skips=extract(t,k)
        dates=sorted(r[1] for r in rows)
        found=[key for key,label in standings(t) if key[0]==3784]
        options=[(o.get('value','')[:30],o.get_text(strip=True)[:40]) for o in BeautifulSoup(body,'html.parser').select("select option") if re.search('Season|Premier|Championship',o.get_text())]
        log.append([k,title,len(rows),skips,dates[:1],dates[-1:],found[:8],options[:30] if len(log)<6 else []])
        for f in found:
            links.setdefault('/'.join(map(str,f)),url)
            queue.append(f)
        if 'oval monday' not in title.lower() or 'standing' not in title.lower() or not rows:continue
        if not k[2] and not all(k[1]==pk[1] for _,_,pk in profiles(t)):continue
        links.setdefault('/'.join(map(str,k)),url)
        save(CACHE/'tables'/('-'.join(map(str,k))+'.json'),[title,rows,skips,sorted(set(i for i,n,_ in profiles(t)))])
    print(log,flush=True)
    save(path,links)
    save(Path('data/playfootball/check.json'),log)
    collect(15,0)
    export()
