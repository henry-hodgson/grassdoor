"""Rebuild London competition ratings from checked team score snapshots."""
import json, sys, datetime as dt
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'playfootball'))
from compare import calculate

folder=Path('data/london-extra')
fixtures=json.loads((folder/'fixtures.json').read_text())
status=dict(date='2026-12-22',rated=0)
output=dict(status=status,leagues={},teams={},records=[],strengthVersion=1)
seen=set()
for key,league in fixtures.items():
    ids,records,games={},{},[]
    title=league['name']
    for day,h,x,y,a,src in league['matches']:
        assert dt.date.fromisoformat(day)<=dt.date.fromisoformat(status['date'])
        assert x+y>0 and sorted([x,y])!=[0,8] and h.casefold()!=a.casefold()
        sig=(day,*sorted([h.casefold(),a.casefold()]))
        assert sig not in seen
        seen.add(sig)
        sides=[]
        for name,gf,ga in [(h,x,y),(a,y,x)]:
            tid=ids.setdefault(name.casefold(),int(key)*100+len(ids))
            sides.extend([tid,name])
            rec=records.setdefault(tid,dict(provider=league['provider'],division=title,
                season='Recorded games',team=name,club=name,id=str(tid),clubId=str(tid),
                format=league['format'] or None,kind=league['kind'],p=0,w=0,d=0,l=0,gf=0,ga=0,
                source=league['sources'][src]))
            rec['p']+=1
            rec['w' if gf>ga else 'l' if gf<ga else 'd']+=1
            rec['gf']+=gf
            rec['ga']+=ga
        games.append([len(games),day,'',int(key),1,1,*sides,(x>y)-(x<y)])
    rated=calculate(dict(titles={key+'/1/1':title},games=games,status=status))
    info=rated['leagues'][int(key)]
    assert info['format']==league['format']
    output['leagues'][key]=dict(info,provider=league['provider'],sources=league['sources'])
    output['teams'][key]=rated['teams'][int(key)]
    for team in output['teams'][key]:
        team['match']='Name only'
        assert records[team['club']]['p']==team['games']
    status['rated']+=len(games)
    output['records'].extend(records.values())
assert sum(r['p'] for r in output['records'])==2*status['rated']
(folder/'comparison.json').write_text(json.dumps(output,ensure_ascii=False,separators=(',',':'))+'\n')
