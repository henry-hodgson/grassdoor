import unittest
from compare import calculate,form,strength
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

    def test_fixed_benchmark(self):
        for rating,expected in [(1500,.5),(1900,1/11),(1100,10/11)]:
            r=form([('2025-02-01',0,rating,10)])
            self.assertAlmostEqual(r['expected'],expected,places=4)
            self.assertAlmostEqual(r['aboveExpected'],100*(.5-expected),places=4)
            self.assertEqual(r['provisional'],0)

    def test_opponents_before_kickoff_across_divisions(self):
        games=[
            [1,'2025-01-01','12:00',1,1,1,2,'Strong',3,'Weak',1],
            [2,'2025-01-02','12:00',1,2,2,2,'Strong',1,'Mover',0],
            [3,'2025-01-03','12:00',2,1,1,1,'Mover',4,'New',0],
        ]
        data=dict(games=games,titles={k:"League 7's" for k in ['1/1/1','1/2/2','2/1/1']},status={})
        rows=calculate(data)['teams']
        before=next(t for t in rows[1] if t['club']==1)['closing']
        after=rows[2][0]['opening']
        self.assertEqual(before['opponentElo'],1516)
        self.assertGreater(before['aboveExpected'],0)
        self.assertEqual(after['aboveExpected'],0)
        self.assertEqual(after['provisional'],1)

    def test_strength(self):
        def estimate(n,elo=1500,prior=20):
            return strength([('2025-01-01',z,elo,prior) for z in [1,1,1,1,-1]*n])
        self.assertEqual(estimate(1)['confidence'],'Low')
        self.assertEqual(estimate(20)['confidence'],'High')
        self.assertLess(estimate(1)['strength'],estimate(20)['strength'])
        self.assertAlmostEqual(estimate(200)['strength'],1741,delta=2)
        self.assertGreater(estimate(3,1600)['strength'],estimate(3)['strength'])
        self.assertLess(estimate(3,prior=0)['strength'],estimate(3)['strength'])
        self.assertEqual(strength([('2025-01-01',0,1500,10)])['strength'],1500)
        self.assertLess(strength([('2025-01-01',1,1500,10)])['strength'],1800)

    def test_equal_windows(self):
        games=[[l*100+i,f'2025-0{l}-{i:02}','12:00',l,1,1,1,'Club',l+10,'Opp'+str(l),1 if i<=12 else -1]
               for l,n in [(1,12),(2,24)] for i in range(1,n+1)]
        data=dict(games=games,titles={'1/1/1':"Cup 7's",'2/1/1':"League 7's"},status={})
        rows=calculate(data)['teams']
        self.assertEqual(rows[1][0]['matched'][2]['w'],12)
        self.assertEqual(rows[2][0]['matched'][1]['last'],'2025-02-12')
        self.assertEqual(rows[1][0]['matched'][2]['strength'],rows[2][0]['matched'][1]['strength'])
        self.assertLess(rows[2][0]['strength'],rows[2][0]['matched'][1]['strength'])
