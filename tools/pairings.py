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

# Increment this number to request the next bounded batch on the archive branch.
BATCH=11
LIMIT=48
import datetime as dt,re,subprocess
from import_results import Client,address,extract,profiles,clean
from collections import defaultdict

OUT=Path('data/playfootball')
def read(p):return json.loads(Path(p).read_text())

def club_records(data,rating,changed):
    # Preserve other providers and the verified multi-season West Jam score records.
    path=Path('data/club-records.json')
    d=read(path)
    dictionaries=d['dictionaries']
    divisions={rating['leagues'][i]['name'] for i in changed}
    stats=defaultdict(lambda:[0]*4)
    names={}
    for mid,day,tm,i,s,div,a,h,b,v,result in sorted(data['games'],key=lambda g:g[1]):
        if i not in changed:continue
        for tid,name,z in [(a,h,result),(b,v,-result)]:
            if tid in (42688,44810,46397):raise ValueError('Review new West Jam appearances before merging')
            key=i,tid
            stats[key][0]+=1
            stats[key][2-z]+=1
            names[key]=name
    fields=d['fields']
    assert fields[:3]==['provider','division','season']
    d['rows']=[r for r in d['rows'] if dictionaries['provider'][r[0]]!='PlayFootball' or dictionaries['division'][r[1]] not in divisions]
    src='https://github.com/henry-hodgson/grassdoor/blob/grassfloor/playfootball-archive/data/playfootball/pairs.json'
    if src not in d['sources']:d['sources'].append(src)
    for (i,tid),(p,w,draw,l) in sorted(stats.items()):
        name=names[i,tid]
        lg=rating['leagues'][i]
        record=dict(provider='PlayFootball',division=lg['name'],season=None,team=name,club=name,id=str(tid),clubId=str(tid),format=lg['format'],kind='League',p=p,w=w,d=draw,l=l,gf=None,ga=None,source=d['sources'].index(src))
        row=[]
        for field in fields:
            v=record[field]
            if field in dictionaries:
                choices=dictionaries[field]
                if v not in choices:choices.append(v)
                v=choices.index(v)
            row.append(v)
        d['rows'].append(row)
    assert sum(r[fields.index('p')] for r in d['rows'] if dictionaries['provider'][r[0]]=='PlayFootball')==2*len(data['games'])
    d['updated']=dt.date.today().isoformat()
    save(path,d)
    subprocess.run(['git','add',str(path)],check=True)

def run():
    base=read(OUT/'audited.json')
    if not (CACHE/'input.json').exists():collect(30,0)
    data=read(CACHE/'input.json')
    if len(data['games'])!=base['status']['rated']:
        collect(30,0)
        data=read(CACHE/'input.json')
    games={g[0]:g for g in data['games']}
    assert len(games)==base['status']['rated']
    linksfile=Path('tools/playfootball/archive-links.json')
    links=read(linksfile)
    report=read(OUT/'check.json')
    history=report.get('london',{})
    priority=[3785,3791,3790,3793,3907,3924,3925,3926,3142,3143,3147,3958,3903,3904,3905,3882,3883,3134,3148]
    london=re.compile(r'^(Islington|Brixton|Mile End|Archbishops|Whitechapel|Gunnersbury|Old Street|Oval|Elephant & Castle|South Kensington|Bermondsey|Battersea|Kennington|London Bridge|Blackfriars|Euston|Shoreditch|Aldgate|Kentish Town|Waterloo|Marlborough)')
    ids=[int(i) for i,v in base['leagues'].items() if v['format'] in (5,6,7) and london.match(v['name']) and int(i) not in (3784,3786,3787,3792,4003,4004)]
    ids.sort(key=lambda i:priority.index(i) if i in priority else len(priority)+base['leagues'][str(i)]['games'])
    seasons=[191,190,187,186,185,183,182,181,180,177,176,175,174,172,171,170,169,167,166,164,158]
    pending=[]
    for block in (seasons[:12],seasons[12:]):
        for i in ids:
            for s in block:
                key=f'{i}/{s}/0'
                if key not in history and key not in links:pending.append((i,s,0))
    client=Client()
    changed=set();errors=[];added=0
    for k in pending[:LIMIT]:
        i,s,_=k
        url=address(k)
        key='/'.join(map(str,k))
        try:t=client.page(url)
        except OSError as e:
            if isinstance(e,PermissionError) or getattr(e,'code',None) in (403,429):raise
            errors.append([key,str(e)[:80]])
            if len(errors)>=4:break
            continue
        title=clean(t.title)
        name=base['leagues'][str(i)]['name']
        norm=lambda v:re.sub('[^a-z0-9]','',v.lower())
        if not norm(title).startswith(norm(name)) or 'standing' not in title.lower() or 'holding' in title.lower():
            errors.append([key,title[:90]])
            continue
        rows,skip=extract(t,k)
        if any(pk[:2]!=(i,s) for _,_,pk in profiles(t)):
            errors.append([key,'season mismatch']);continue
        extra=[]
        for r in rows:
            if r[0] in games:
                old=games[r[0]]
                if old[1]!=r[1] or old[3]!=i or old[6::2]!=r[6::2]:raise ValueError(('conflict',r[0]))
                continue
            if r[6]==r[8]:raise ValueError('same team')
            games[r[0]]=r;extra.append(r)
        history[key]=dict(title=title,games=len(rows),added=len(extra),excluded=dict(skip))
        print(key,title,len(rows),len(extra),flush=True)
        if not extra:continue
        changed.add(i);added+=len(extra)
        data['titles'][key]=title
        links[key]=url
        save(CACHE/'tables'/f'{i}-{s}-0.json',[title,extra,skip,sorted(set(a for a,n,k2 in profiles(t)))])
        for label,n in skip.items():data['status'][label]=data['status'].get(label,0)+n
        for label in ('tables','discovered'):data['status'][label]+=1
    data['games']=list(games.values())
    data['status'].update(rated=len(games),date=dt.date.today().isoformat())
    rating=calculate(data)
    for i,lg in rating['leagues'].items():
        assert lg['games']>=base['leagues'][str(i)]['games']
        assert 2*lg['games']==sum(t['games'] for t in rating['teams'][i])
        if i not in changed:assert lg['games']==base['leagues'][str(i)]['games']
    assert sum(lg['games'] for lg in rating['leagues'].values())==len(games)
    summary=dict(batch=BATCH,added=added,changed=sorted(changed),errors=errors)
    summary['remaining']=sum('/'.join(map(str,k)) not in history for k in pending)
    print(summary,flush=True)
    for ref,section in history.items():
        if not section['added']:continue
        i,season,division=map(int,ref.split('/'))
        lg=rating['leagues'][i]
        lg.setdefault('archive',[]).append([season,section['added'],address((i,season,division))])
    if added:
        club_records(data,rating,changed)
        save(OUT/'pairs.json',pairs(data))
        save(OUT/'audited.json',rating)
        save(CACHE/'input.json',data)
    report.update(london=history,lastBatch=summary)
    save(OUT/'check.json',report)
    save(linksfile,links)

if __name__=='__main__':run()
