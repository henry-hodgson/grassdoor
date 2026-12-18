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
    if (CACHE/'input.json').exists():
        export()
    else:
        collect(60,0)
        export()
