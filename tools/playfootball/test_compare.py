import unittest
from compare import calculate
from import_results import extract,parse,standings

class Tests(unittest.TestCase):
    def test_parser(self):
        html="""<a href="/Leagues/Standings?LeagueId=1&SeasonId=2&DivisionId=3 ">June</a>
        <tr><td>Wednesday 10 Dec 2025</td></tr>
        <tr><td>12:00</td><td>Pitch</td><td><a href="?TeamId=2">Foxes</a></td>
        <td><a href="#/football/67/feed">3 - 0LIVE</a></td><td><a href="?TeamId=3">Owls</a></td></tr>"""
        self.assertEqual(list(standings(parse(html)))[0][0],(1,2,3))
        for score,n in [('3 - 0',1),('8 - 0',0),('0 - 8',0),('8 - 1',1),('0 - 0',1)]:
            self.assertEqual(len(extract(parse(html.replace('3 - 0',score)),(1,2,3))[0]),n)

    def test_transfer(self):
        for a,b,x,y,month,size,carry in [(1,1,'A','B',2,7,True),(1,2,'A','a',2,7,True),
                         (44810,46397,'West Jam FC','AFC Jest Wam',2,7,True),
                         (1,2,'A','A',1,7,False),(1,1,'A','A',2,5,False)]:
            games=[[l*10+i,f'2025-0{m}-0{i}','12:00',l,1,1,t,n,l+10,'Opp'+str(l),z]
                   for l,t,n,m,z in [(1,a,x,1,1),(2,b,y,month,-1)] for i in range(1,7)]
            out=calculate(dict(games=games,titles={'1/1/1':"Cup 7's",'2/1/1':f"League {size}'s"},status={}))
            self.assertEqual(out['teams'][2][0]['start'],out['teams'][1][0]['travel'] if carry else 1500)
            self.assertEqual(out['leagues'][2]['links'],int(carry))
            self.assertNotIn('offset',out['leagues'][2])
            if carry:
                self.assertEqual(out['teams'][1][0]['closing']['w'],6)
                self.assertEqual(out['teams'][2][0]['opening']['l'],6)

    def test_late_form_does_not_change_transfer(self):
        games=[[l*100+i,f'2025-0{l}-{i:02}','12:00',l,1,1,1,'Club',l+10,'Opp'+str(l),1 if i>10 else -1]
               for l in [1,2] for i in range(1,21)]
        out=calculate(dict(games=games,titles={'1/1/1':"Cup 7's",'2/1/1':"League 7's"},status={}))
        self.assertEqual(out['teams'][1][0]['closing']['w'],10)
        self.assertEqual(out['teams'][2][0]['opening']['l'],10)
        self.assertEqual(out['teams'][2][0]['opening']['last'],'2025-02-10')
