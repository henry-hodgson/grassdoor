"""Arthurian all-season table. Inputs are local summaries and reviewed FA score facts."""
import json, sys, math
from collections import defaultdict
from pathlib import Path
from statistics import median

def load(p):
    return json.loads(Path(p).read_text())

def save(p,d):
    Path(p).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')

def canonical(n):
    return {'Kings College Wimbledon II':'KCS Old Boys II','Old Albanians SA':'Old Albanians',
            'Old Kingstonians KGS':'Old Kingstonians'}.get(n,n)

def divname(n):
    for i,w in enumerate('One Two Three Four Five'.split(),1):
        n=n.replace('Division '+str(i),'Division '+w)
    return n

def tier(d):
    return ('Premier One Two Three Four Five'.split()).index(d.split()[1] if d.startswith('Division') else 'Premier')

def tally(matches):
    table=defaultdict(lambda:[0]*6)
    for day,h,a,x,y in matches:
        for n,g,f in [(h,x,y),(a,y,x)]:
            row=table[n]
            row[0]+=1
            row[1 if g>f else 2 if g==f else 3]+=1
            row[4]+=g
            row[5]+=f
    return table

def main(path):
    records=load('data/club-records.json')
    columns=records['fields']
    dictionaries=records['dictionaries']
    def decode(r):
        return {k:dictionaries[k][v] if k in dictionaries else v for k,v in zip(columns,r)}
    def encode(r):
        v=[]
        for k in columns:
            x=r[k]
            if k in dictionaries:
                if x not in dictionaries[k]:dictionaries[k].append(x)
                x=dictionaries[k].index(x)
            v.append(x)
        return v
    seasons={}
    dates=[]
    played=set()
    for o in load(path):
        y,div=o['year'],divname(o['division'])
        key=(y,div)
        assert key not in seasons
        games=o['games']
        reported={canonical(n):v for n,*v in o['teams']}
        rows=[]
        for day,h,a,x,z in games:
            h,a=canonical(h),canonical(a)
            assert h!=a and h in reported and a in reported and day<='2026-12-22'
            ident=(day,h,a)
            assert ident not in played
            played.add(ident)
            rows.append([day,h,a,x,z])
        actual=tally(rows)
        expected=sum(r[0] for r in reported.values())//2
        if y==2026:
            assert reported==actual, (y,div)
        if len(rows)>expected:expected=None
        excluded=[m for m in rows if sorted(m[3:])==[0,8]]
        for m in rows:
            if m not in excluded:dates.append((m[0],div,*m[1:]))
        seasons[key]=dict(source=o['source'],table=actual,dated=len(rows),expected=expected,
                          excluded=tally(excluded),basis='Scored fixtures')
    # Supplement with published standings or club summaries only when there is no fixture list.
    keep=[]
    fresh=set(seasons)
    for rec in records['rows']:
        r=decode(rec)
        if r['provider']!='Arthurian League' or r['kind']!='League':
            keep.append(rec)
            continue
        key=int(r['season'][:4]),r['division']
        if key in fresh:continue
        name=canonical(r['team'])
        s=seasons.setdefault(key,dict(source=records['sources'][r['source']],table=defaultdict(lambda:[0]*6),
            dated=0,expected=None,excluded={},basis='Standings only' if key[0]<=2022 else 'Partial club records'))
        for j,k in enumerate(('p','w','d','l','gf','ga')):s['table'][name][j]+=r[k]
    # The old fixed-width parser missed the single space before the games column.
    seasons[2022,'Division Three']['table'].setdefault('KCS Old Boys II',[18,6,4,8,49,45])
    teams=defaultdict(list)
    coverage=[]
    for (yr,div),s in sorted(seasons.items()):
        src=s['source']
        if src not in records['sources']:records['sources'].append(src)
        when=str(yr)+'/'+str(yr+1)[-2:]
        count=sum(r[0] for r in s['table'].values())//2
        coverage.append(dict(season=when,division=div,tier=tier(div),games=count,
            expected=s['expected'],dated=s['dated'],basis=s['basis'],source=src,
            excluded=sum(r[0] for r in s['excluded'].values())//2))
        assert sum(v[1]-v[3] for v in s['table'].values())==0
        assert all(r[0]==sum(r[1:4]) for r in s["table"].values())
        for name,r in s['table'].items():
            club=name.rsplit(' ',1)[0] if name.split()[-1] in ('II','III','IV','V') else name
            keep.append(encode(dict(provider='Arthurian League',division=div,season=when,team=name,club=club,
                id=name.casefold(),clubId=club.casefold(),format=11,kind='League',source=records['sources'].index(src),
                **dict(zip(('p','w','d','l','gf','ga'),r)))))
            stats=[a-b for a,b in zip(r,s['excluded'].get(name,[0]*6))]
            if stats[0]:teams[name].append([yr,div,*stats])
    records.update(rows=keep,updated='2026-12-22')
    save('data/club-records.json',records)
    # Typical shift in performance of promoted/relegated sides per tier.
    def perf(r):
        _,_,p,w,d,*_=r
        return 400*math.log10((w+d/2+2)/(p-w-d/2+2))
    changes=[]
    for history in teams.values():
        for a,b in zip(history,history[1:]):
            step=tier(b[1])-tier(a[1])
            if b[0]==a[0]+1 and abs(step)==1 and min(a[2],b[2])>=8:
                changes.append((perf(b)-perf(a))/step)
    gap=round(median(changes))
    assert gap>0
    def base(div):return 1500+(2.5-tier(div))*gap
    elo={};peaks={};ng=defaultdict(int)
    for day,div,h,a,x,z in sorted(dates):
        for n in (h,a):
            elo.setdefault(n,base(div))
            ng[n]+=1
        delta=32*((1 if x>z else .5 if x==z else 0)-1/(1+10**((elo[a]-elo[h])/400)))
        elo[h]+=delta;elo[a]-=delta
        for n in (h,a):
            if n not in peaks or elo[n]>peaks[n][0]:peaks[n]=(elo[n],day)
    out=[]
    for n,hist in teams.items():
        p,w,d,l=[sum(r[k] for r in hist) for k in range(2,6)]
        yr,div=hist[-1][:2]
        # Regularised performance relative to the divisions faced. Two-season half-life.
        lo,hi=0,3000
        for _ in range(45):
            v=(lo+hi)/2
            err=(base(div)-v)*400/math.log(10)/200**2
            for y,level,num,win,draw,*_ in hist:
                err+=2**((y-yr)/2)*(win+draw/2-num/(1+10**((base(level)-v)/400)))
            if err>0:lo=v
            else:hi=v
        out.append(dict(name=n,division=div,season=yr,history=hist,games=p,wins=w,draws=d,losses=l,
            strength=round(v,1),dated=ng[n],elo=round(elo[n],1) if n in elo else None,
            peak=round(peaks[n][0],1) if n in peaks else None,date=peaks.get(n,[None,None])[1]))
    assert sum(r['dated'] for r in out)==2*len(dates)
    save('data/arthurian.json',dict(coverage=coverage,teams=out,gap=gap,moves=len(changes),last=max(dates)[0]))
    print(len(dates),len(out),len(changes),gap,sorted([(r['strength'],r['name']) for r in out],reverse=True)[:5])

if __name__=='__main__':main(sys.argv[1])
