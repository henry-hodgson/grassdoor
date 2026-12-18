"""Rebuild partial Vauxhall Thursday ratings from dated public snapshots."""
import json, datetime as dt
from pathlib import Path
from compare import calculate

folder = Path('data/vauxhall')
snapshots = json.loads((folder/'fixtures.json').read_text())
league = 2000001
games, titles, ids, seen = [], {}, {}, set()
results = []
for season, snapshot in enumerate(snapshots,1):
    stamp = snapshot['source'].split('/web/')[1][:8]
    titles[f'{league}/{season}/1'] = 'Vauxhall Thursday 6-a-side (Lollard Street)'
    for date,home,x,y,away in snapshot['matches']:
        if date.replace('-','') >= stamp or sorted([x,y]) == [0,8]:
            continue
        assert dt.date.fromisoformat(date).weekday()==3 and home!=away
        for team in (home,away):
            assert (date,team) not in seen
            seen.add((date,team))
            ids.setdefault(team,2000001+len(ids))
        games.append([len(games),date,'',league,season,1,ids[home],home,ids[away],away,(x>y)-(x<y)])
        if 'West Jam' in (home,away):
            results.append([date,home,x,y,away,snapshot['source']])
output = calculate(dict(games=games,titles=titles,status=dict(rated=len(games))))
for row in output['teams'][league]:
    row['match']='Name only'
output['jam']=sorted(results)
(folder/'comparison.json').write_text(json.dumps(output,ensure_ascii=False)+'\n')
