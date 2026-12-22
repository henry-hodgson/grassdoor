"""Build club records from local, permitted archive standings and existing scored/WD-L snapshots.
Usage: python tools/club_records.py ARCHIVE_DIR RECORD_INPUT_DIR OUTPUT_JSON [RECENT_CSV]
No network requests; inputs are the same local HTML used by amateur_archive.py,
FCHD's Arthurian 2020/21–2022/23 standings, PlayFootball's derived audited.json
and pairs.json from the same checkpoint, and data/vauxhall/fixtures.json.
"""
from collections import defaultdict
from pathlib import Path
import datetime as dt
import json, re, sys, unicodedata
from lxml import html
from amateur_archive import tables, sal_dated, arthur_cup

SAL='Southern Amateur League'
ARTH='Arthurian League'
PF='PlayFootball'
VX='PlayFiveASide'
L5='London 5-a-side'
F567='Football567'
def clean(name):return ' '.join(unicodedata.normalize('NFKC',name).split())
def norm(name,provider):
    name=clean(name)
    if provider==ARTH:
        name=re.sub(r'^(?:Kings College Wimbledon|King.s College Wimbledon|Kings College Wimb/)','KCS Old Boys',name,flags=re.I)
        name=re.sub(r' (?:reserves|res)$',' II',name,flags=re.I)
    return name

def club_name(name,provider):
    # The view groups explicit XI/reserve and veteran suffixes, not arbitrary fuzzy matches.
    if provider in (ARTH,SAL):
        name=re.sub(r' (?:Strollers|Amblers|Vets(?: .+)?|Veterans(?: .+)?)$','',name,flags=re.I)
        name=re.sub(r' (?:\d+(?:st|nd|rd|th)|[IVX]{1,4}|reserves|res)$','',name,flags=re.I)
    return name
def season(y):return f'{y}/{str(y+1)[-2:]}'
def row(provider,division,when,team,nums,source,kind='League',size=11,id=None,clubid=None):
    name=norm(team,provider); p,w,d,l,gf,ga=nums
    assert isinstance(p,int) and p>=0
    assert (w is None and d is None and l is None) or (all(isinstance(x,int) and x>=0 for x in (w,d,l)) and p==w+d+l), (team,nums)
    assert (gf is None and ga is None) or all(isinstance(x,int) and x>=0 for x in (gf,ga))
    ident=id or name.casefold()
    club=club_name(name,provider)
    # provider and format remain separate; no inferred cross-provider merge.
    return dict(provider=provider,division=division,season=when,team=name,club=club,id=str(ident),clubId=str(clubid or (club.casefold() if provider in (SAL,ARTH) else ident)),format=size,kind=kind,p=p,w=w,d=d,l=l,gf=gf,ga=ga,source=source)
def sal_standings(path,y):
    rows=next(r for r in tables(path) if len(r)>20 and r[0][:2]==['Senior Division 1','P'])
    division=None; result=[]
    url=f'https://www.southernamateurleague.co.uk/2020-2040/sal-{y}-{y+1}'
    for a in rows:
        if len(a)>2 and a[1]=='P':
            division=a[0]; continue
        if len(a)>=8 and all(x.isdigit() for x in a[2:8]):
            if not division:raise ValueError('No division')
            result.append(row(SAL,division,season(y),a[1],tuple(map(int,a[2:8])),url))
        elif any(a):raise ValueError(('Unrecognised SAL standing',a))
    return result

def arthur_standings(path,y):
    result=[];division=None
    source=f'https://www.fchd.info/lghist/arthur{y+1}.htm'
    pre=html.parse(str(path)).xpath('//pre')[0].text_content()
    for line in pre.splitlines():
        if line.strip()=='D5 Play-offs':break
        if re.fullmatch(r'(?:Premier Division|Division (?:One|Two|Three|Four|Five)(?: North| South)?)',line.strip()):
            division=line.strip();continue
        m=re.fullmatch(r'\s*(?:\d+\s+)?(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+-?\d+(?:\s+.*)?',line)
        if not m:continue
        if not division:raise ValueError('No division')
        name=m[1].strip()
        result.append(row(ARTH,division,season(y),name,tuple(map(int,m.groups()[1:])),source))
    assert len(result)>35,(path,len(result))
    return result

def match_summaries(matches,provider,kind,source,format=11):
    groups=defaultdict(lambda:[0]*6)
    for date,when,division,home,away,x,y in matches:
        h,a=norm(home,provider),norm(away,provider)
        if h==a:raise ValueError('Self fixture')
        for name,gf,ga in [(h,x,y),(a,y,x)]:
            r=groups[when,division,name];r[0]+=1;r[1]+=gf>ga;r[2]+=gf==ga;r[3]+=gf<ga;r[4]+=gf;r[5]+=ga
    assert sum(v[0] for v in groups.values())==2*len(matches)
    assert sum(v[4] for v in groups.values())==sum(v[5] for v in groups.values())
    return [row(provider,division,when,name,nums,source,kind,format) for (when,division,name),nums in sorted(groups.items())]

def pf_records(pairs,audit):
    out=[]; games=defaultdict(lambda:[0,0,0,0]);lookup={}
    for l,teams in audit['teams'].items():
        for t in teams:
            for i in t['ids']:
                key=(str(l),i)
                if key in lookup:raise ValueError(('Duplicate raw ID',key))
                lookup[key]=t['name']
    for l,a,b,w,d,z,*dates in pairs:
        if min(w,d,z)<0 or a==b:raise ValueError('Invalid pair')
        for i,ww,dd,ll in [(a,w,d,z),(b,z,d,w)]:
            totals=games[str(l),i]
            totals[0]+=ww+dd+ll;totals[1]+=ww;totals[2]+=dd;totals[3]+=ll
    assert sum(v[0] for v in games.values())==2*audit['status']['rated']
    for (l,i),nums in sorted(games.items()):
        info=audit['leagues'][l]
        # Known rename confirmed by the user. Their two league spells stay individually filterable.
        cid=44810 if i in (42688,44810,46397) else i
        name=lookup[l,i]
        if cid==44810:name='AFC Jest Wam / West Jam'
        out.append(row(PF,info['name'],None,name,(*nums,None,None),
            'https://github.com/henry-hodgson/grassdoor/blob/grassfloor/playfootball-archive/data/playfootball/pairs.json',
            size=info['format'] or None,id=cid))
    return out

def vauxhall_records(snapshots):
    games=[];seen=set()
    for snap in snapshots:
        capture=snap['source'].split('/web/')[1][:8]
        for date,h,x,y,a in snap['matches']:
            if date.replace('-','')>=capture or sorted([x,y])==[0,8]:continue
            game=(date,h,x,y,a)
            if game in seen:continue
            seen.add(game)
            # Same game filter as established ratings pipeline, no guessing postponed scores.
            d=dt.date.fromisoformat(date); y0=d.year if d.month>=7 else d.year-1
            games.append((date,season(y0),'Vauxhall Thursday 6-a-side',h,a,x,y))
    assert len(games)==100,len(games)
    return match_summaries(games,VX,'League','https://github.com/henry-hodgson/grassdoor/blob/main/data/vauxhall/fixtures.json',6)

def count_only(london,clapham):
    out=[]
    for l,teams in london['teams'].items():
        info=london['leagues'][l]
        for t in teams:
            # Use exact ID sets from the existing per-league snapshot, never fuzzy names.
            ident=','.join(map(str,sorted(t['ids']))) or l+':'+t['name']
            out.append(row(L5,info['name'],None,t['name'],(t['games'],None,None,None,None,None),
                'https://github.com/henry-hodgson/grassdoor/blob/main/data/london5/comparison.json',
                size=info['format'] or None,id=ident))
    assert sum(r['p'] for r in out)==2*london['status']['rated']
    c=[row(F567,clapham['competition'],None,t['name'],(t['matches'],None,None,None,None,None),
           'https://github.com/henry-hodgson/grassdoor/blob/main/data/clapham-ratings.json',size=6,id=t['id']) for t in clapham['teams']]
    assert sum(r['p'] for r in c)==2*clapham['ratedMatches']
    return out+c
def build(archive,inputs,recent=None):
    out=[]
    for y in range(2020,2025):out+=sal_standings(archive/f'sal-{y}-{y+1}.html',y)
    for y in range(2020,2023):
        p=inputs/f'arthur{y+1}.htm'
        out+=arthur_standings(p,y)
    sal=sal_dated(archive/'sal-2023-2024.html')[0]
    out+=match_summaries([m for m in sal if 'Cup' in m[2]],SAL,'Cup','https://www.southernamateurleague.co.uk/2020-2040/sal-2023-2024')
    cup=arthur_cup(sorted(archive.glob('arthurian-cup-*.html')))[0]
    slugs=['2020-21-old-foresters','2021-22-old-reptonians','2022-23-old-reptonians','2023-24-old-reptonians','2024-25-old-foresters','2025-26-old-reptonians','2026-27-competition']
    for slug in slugs:
        year=slug[:7].replace('-','/')
        out+=match_summaries([m for m in cup if m[1]==year],ARTH,'Cup','https://www.arthurianleague.co.uk/'+slug+'.html')
    assert sum(r['p'] for r in out if r['provider']==ARTH and r['kind']=='Cup')==2*len(cup)
    if recent:
        from arthurian_recent import load, LEAGUE
        grouped=defaultdict(list)
        for m,url in load(recent):
            grouped['League' if m[2] in LEAGUE else 'Cup',url].append(m)
        for (kind,url),matches in sorted(grouped.items()):
            out+=match_summaries(matches,ARTH,kind,url)
    out+=pf_records(json.loads((inputs/'pairs.json').read_text()),json.loads((inputs/'playfootball.json').read_text()))
    out+=vauxhall_records(json.loads((inputs/'vauxhall.json').read_text()))
    out+=count_only(json.loads((inputs/'london5.json').read_text()),json.loads((inputs/'clapham.json').read_text()))
    return out
def main(archives,inputs,out,recent=None):
    rows=build(Path(archives),Path(inputs),recent)
    providers=defaultdict(list)
    for r in rows:providers[r['provider']].append(r)
    for provider,rs in providers.items():
        print(provider,len(rs),sum(r['p'] for r in rs),'team appearances',sum(r['p'] for r in rs if r['gf'] is not None),'goal-covered appearances')
    # Condensed aggregate records only; no raw fixture database.
    fields=['provider','division','season','team','club','id','clubId','format','kind','p','w','d','l','gf','ga','source']
    sources=list(dict.fromkeys(r['source'] for r in rows))
    for r in rows:r['source']=sources.index(r['source'])
    # Dictionary-encode repetitive text columns so the snapshot stays small.
    dictionaries={}
    for f in ('provider','division','season','team','club','id','clubId','kind'):
        values=list(dict.fromkeys(r[f] for r in rows))
        index={v:i for i,v in enumerate(values)}
        dictionaries[f]=values
        for r in rows:r[f]=index[r[f]]
    data=dict(version=1,updated='2026-12-19',fields=fields,sources=sources,dictionaries=dictionaries,rows=[[r[f] for f in fields] for r in rows])
    Path(out).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
if __name__=='__main__':main(*sys.argv[1:])

