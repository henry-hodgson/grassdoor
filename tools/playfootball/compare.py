"""Replay results by format and summarise results around transfers."""
from collections import defaultdict
from itertools import combinations
import re, json, unicodedata
from import_results import CACHE, OUT, save, clean

def format_of(title):
    m=re.search(r"\b(11|[4-9])\s*(?:['’]?s\b|[- ]?a[- ]?side)",title,re.I)
    return int(m[1]) if m else 0

def strength(window):
    """Regularised performance Elo using pre-match opponent ratings."""
    from math import log
    scale=400/log(10)
    rows=[((z+1)/2,opp,0.5 if prior<10 else 1.0) for _,z,opp,prior in window]
    # Gaussian prior on strength, keeping perfect records finite.
    def expected(rating,opp):
        return 1/(1+10**((opp-rating)/400))
    lo,hi=0.,4000.
    for _ in range(32):
        r=(lo+hi)/2
        residual=sum(w*(score-expected(r,opp)) for score,opp,w in rows)
        if residual>(r-1500)*scale/200**2:
            lo=r
        else:
            hi=r
    rating=(lo+hi)/2
    # Information relative to a 50/50 game with an established opponent.
    info=0.
    for _,opp,w in rows:
        prob=expected(rating,opp)
        info+=4*w*prob*(1-prob)
    return dict(strength=round(rating),confidence='High' if info>=30 else 'Medium' if info>=10 else 'Low')

def form(window):
    # Evaluate a fixed reference side against each opponent before kickoff.
    n=len(window)
    expected=sum(1/(1+10**((elo-1500)/400)) for _,_,elo,_ in window)
    outcomes=[z for _,z,_,_ in window]
    wins,draws=outcomes.count(1),outcomes.count(0)
    return dict(**strength(window),first=window[0][0],last=window[-1][0],
                w=wins,d=draws,l=outcomes.count(-1),
                opponentElo=round(sum(row[2] for row in window)/n),
                provisional=sum(row[3]<10 for row in window),
                expected=round(expected,4),
                aboveExpected=round(100*(wins+draws/2-expected)/n,4))

def calculate(data):
    titles={k:re.split(r' - Season | - Current Standings',v,flags=re.I)[0] for k,v in data['titles'].items()}
    games=sorted(data['games'],key=lambda g:(g[1],g[2],g[0]))
    names=defaultdict(set)
    spans={}
    leagues={}
    ids=defaultdict(set)
    def identity(i):return 44810 if i in (42688,46397) else i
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
    results=defaultdict(list)
    garden=defaultdict(list)
    garden_ratings=defaultdict(lambda:1500.)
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
        for side,opp,outcome in [(i,j,z),(j,i,-z)]:
            prior=history[opp][l]['games']-1
            results[l,side].append((day,outcome,local[l,opp],prior))
        # The original Marlborough leaderboard combines both Monday sessions.
        if l in (4003,4004):
            prior_games={i:len(garden[i]),j:len(garden[j])}
            for side,opp,outcome in [(i,j,z),(j,i,-z)]:
                garden[side].append((day,outcome,garden_ratings[opp],prior_games[opp]))
            update(garden_ratings,i,j,z)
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
                     match='Name inferred' if inferred else 'Confirmed rename' if len({42688,44810,46397}&allids)>1 else 'Overlap · separate' if any(identity(i) in uncertain for i in allids) else 'Team ID')
            series=results[l,(f,k)]
            r.update(strength(series))
            if l in (4003,4004):
                pooled=garden[f,k]
                r['combinedMonday']=dict(**strength(pooled),games=len(pooled))
            if len(records)>1:
                r['matched']={}
                for m,other in records.items():
                    if l==m:continue
                    n=min(len(series),other['games'])
                    if r['last']<other['first']:
                        r['matched'][m]=form(series[-n:])
                    elif other['last']<r['first']:
                        r['matched'][m]=form(series[:n])
                r.update(opening=form(series[:10]),closing=form(series[-10:]))
            rows[l].append(r)
        for (l,a),(m,b) in combinations(records.items(),2):
            n=min(a['games'],b['games'])
            if n<5:continue
            edges[l].append(m)
            edges[m].append(l)
            counts[l].add(k)
            counts[m].add(k)
    for l,info in leagues.items():
        seen=set()
        todo=[l]
        while todo:
            v=todo.pop()
            if v not in seen:
                seen.add(v)
                todo.extend(edges[v])
        info.update(group=min(seen),links=len(counts[l]),direct=sorted(set(edges[l])))
    return dict(status=data['status'],leagues=leagues,teams=rows,strengthVersion=1)
if __name__=='__main__':
    result=calculate(json.loads((CACHE/'input.json').read_text()))
    print(len(result['leagues']),'leagues',sum(l['links']>0 for l in result['leagues'].values()),'connected')
    save(OUT/'comparison.json',result)
    save(OUT/'coverage.json',{k:v for k,v in result.items() if k!='teams'})

