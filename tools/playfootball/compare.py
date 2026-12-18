"""Replay results by format and estimate differences between connected leagues."""
from collections import defaultdict
from itertools import combinations
import re, json, unicodedata
from datetime import date
from import_results import CACHE, OUT, save, clean

def format_of(title):
    m=re.search(r"\b(11|[4-9])\s*(?:['’]?s\b|[- ]?a[- ]?side)",title,re.I)
    return int(m[1]) if m else 0

def calculate(data):
    titles={k:re.split(r' - Season | - Current Standings',v,flags=re.I)[0] for k,v in data['titles'].items()}
    games=sorted(data['games'],key=lambda g:(g[1],g[2],g[0]))
    names=defaultdict(set)
    spans={}
    leagues={}
    ids=defaultdict(set)
    def identity(i):return 44810 if i==46397 else i
    for mid,day,tm,l,s,d,a,x,b,y,z in games:
        title=titles[f'{l}/{s}/{d}']
        league=leagues.setdefault(l,dict(name=title,format=format_of(title),games=0,first=day))
        league.update(last=day,games=league['games']+1)
        for i,n in [(a,x),(b,y)]:
            k=identity(i)
            ids[k].add(i)
            names[clean(unicodedata.normalize('NFKC',n)).casefold()].add(k)
            rec=spans.setdefault(k,dict(first=day,played=set()))
            rec['last']=day
            rec['played'].add(l)
    # A transfer must follow the earlier registration. Reject entire ambiguous groups.
    links={}
    uncertain=set()
    for group in names.values():
        if len(group)<2:continue
        seq=sorted(group,key=lambda k:spans[k]['first'])
        if any(spans[i]['last']>=spans[j]['first'] or spans[i]['played']==spans[j]['played'] or
               i in links or j in links for i,j in zip(seq,seq[1:])):
            uncertain.update(group)
        else:
            for i in seq:links[i]=seq[0]
    blocked={links[i] for i in uncertain if i in links}
    def club(i):
        k=identity(i)
        return k if links.get(k) in blocked else links.get(k,k)
    local=defaultdict(lambda:1500.)
    shared=defaultdict(lambda:1500.)
    history=defaultdict(dict)
    def update(pool,i,j,z):
        delta=32*((1+z)/2-1/(1+10**((pool[j]-pool[i])/400)))
        pool[i]+=delta
        pool[j]-=delta
    for mid,day,tm,l,s,d,a,x,b,y,z in games:
        f=leagues[l]['format'] or -l
        i,j=(f,club(a)),(f,club(b))
        if i==j:raise ValueError('Identity collision '+str(mid))
        for key,n,tid in [(i,x,a),(j,y,b)]:
            r=history[key].setdefault(l,dict(first=day,peak=1500.,date=day,games=0,start=round(shared[key]),ids=set()))
            r.update(name=n,last=day,games=r['games']+1)
            r['ids'].add(tid)
        update(shared,i,j,z)
        update(local,(l,i),(l,j),z)
        for key in (i,j):
            r=history[key][l]
            r.update(elo=round(local[l,key]),travel=round(shared[key]))
            if local[l,key]>r['peak']:r.update(peak=local[l,key],date=day)
    edges=defaultdict(list)
    rows=defaultdict(list)
    counts=defaultdict(set)
    for (f,k),records in history.items():
        allids=set().union(*(r['ids'] for r in records.values()))
        inferred=len({identity(i) for i in allids})>1
        for l,r in records.items():
            r.update(peak=round(r['peak']),ids=sorted(r['ids']),club=k,other=[m for m in records if m!=l],
                     match='Name inferred' if inferred else 'Confirmed rename' if {44810,46397}<=allids else 'Overlap · separate' if any(identity(i) in uncertain for i in allids) else 'Team ID')
            rows[l].append(r)
        for (l,a),(m,b) in combinations(records.items(),2):
            n=min(a['games'],b['games'])
            if n<5:continue
            gap=max(0,(date.fromisoformat(b['first'])-date.fromisoformat(a['last'])).days)
            w=min(n/15,1)*(.35 if inferred else 1)/(len(records)-1)/(1+gap/365)
            # strength(l) + local(l) = strength(m) + local(m)
            diff=b['elo']-a['elo']
            edges[l].append((m,w,diff))
            edges[m].append((l,w,-diff))
            counts[l].add(k)
            counts[m].add(k)
    offsets=dict.fromkeys(leagues,0.)
    for _ in range(150):
        change=0
        for l in leagues:
            val=sum(w*(offsets[m]+d) for m,w,d in edges[l])/(1+sum(w for m,w,d in edges[l]))
            change=max(change,abs(val-offsets[l]))
            offsets[l]=val
        if change<.001:break
    for l,info in leagues.items():
        seen=set()
        todo=[l]
        while todo:
            v=todo.pop()
            if v not in seen:
                seen.add(v)
                todo.extend(m for m,w,d in edges[v])
        info.update(group=min(seen),links=len(counts[l]),offset=round(offsets[l]),direct=sorted(set(m for m,w,d in edges[l])))
    return dict(status=data['status'],leagues=leagues,teams=rows)
if __name__=='__main__':
    result=calculate(json.loads((CACHE/'input.json').read_text()))
    print(len(result['leagues']),'leagues',sum(l['links']>0 for l in result['leagues'].values()),'connected')
    save(OUT/'comparison.json',result)
    save(OUT/'coverage.json',{k:v for k,v in result.items() if k!='teams'})
