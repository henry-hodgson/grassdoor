"""Validate locally transcribed recent Arthurian scores (not a complete results feed).
The optional CSV has columns date,competition,home,away,home_goals,away_goals,source.
No downloads or inferred results. Dunn Cup is excluded (already imported separately).
"""
import csv
import datetime as dt
from collections import Counter
from urllib.parse import urlparse

LEAGUE={'Premier Division',*(f'Division {s}' for s in ['One','Two','Three','Four','Five'])}
CUPS={'Junior League Cup','David Woolcott Trophy','Derrick Moore Veterans Cup','Derrick Moore Veterans Plate'}

def load(path, through='2026-12-19'):
    rows={}
    with open(path, newline='') as f:
        for r in csv.DictReader(f):
            day=dt.date.fromisoformat(r['date'])
            if not dt.date(2023,7,1)<=day<=dt.date.fromisoformat(through):
                raise ValueError(('Out of scope date',r))
            c=r['competition']
            if c not in LEAGUE|CUPS:
                raise ValueError(('Out of scope or already imported competition',r))
            h,a=r['home'].strip(),r['away'].strip()
            x,y=int(r['home_goals']),int(r['away_goals'])
            if not h or not a or h==a or min(x,y)<0:
                raise ValueError(('Invalid score',r))
            url=r['source']
            if urlparse(url).scheme!='https' or not urlparse(url).netloc:
                raise ValueError(('Missing source',r))
            teams=tuple(sorted((h,a)))
            canonical=(x,y) if h==teams[0] else (y,x)
            key=(day,c,*teams)
            year=day.year-(day.month<7)
            match=(day.isoformat(),f'{year}/{str(year+1)[-2:]}',c,h,a,x,y)
            if key in rows:
                if rows[key][2]!=canonical:raise ValueError(('Conflicting scores',key))
                continue
            rows[key]=(match,url,canonical)
    return [(m,u) for m,u,_ in sorted(rows.values())]

def split(rows):
    return ([m for m,_ in rows if m[2] in LEAGUE],
            [m for m,_ in rows if m[2] in CUPS])

def sources(rows,comps):
    return sorted({url for m,url in rows if m[2] in comps})

if __name__=='__main__':
    import sys
    rows=load(sys.argv[1])
    print(len(rows),Counter((m[1],m[2]) for m,_ in rows))
