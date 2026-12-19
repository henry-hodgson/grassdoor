import unittest
from amateur_archive import fixture, score, summarize, linked_pool, estimate
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.games=[fixture('2024-01-01','2023/24','One','A','B',(8,0)),fixture('2024-01-02','2023/24','Cup','B','C',(1,1))]
    def test_score(self):
        self.assertEqual(score('8–0'),(8,0))
        self.assertIsNone(score('W–L'))
        self.assertIsNone(score('3–2*'))
    def test_dates(self):
        teams={t['name']:t for t in summarize(self.games,True)}
        self.assertEqual(teams['A']['elo'],1516)
        self.assertEqual(sum(t['games'] for t in teams.values()),4)
        self.assertTrue(all('elo' not in t for t in summarize(self.games,False)))
    def test_static_order_independent(self):
        self.assertEqual(estimate(self.games),estimate(list(reversed(self.games))))
    def test_components(self):
        games=self.games+[fixture('2024-01-01','2023/24','Two','X','Y',(0,0))]
        groups=linked_pool('test',games,True)['groups']
        self.assertEqual([len(g['teams']) for g in groups],[3,2])
        self.assertEqual(sum(g['games'] for g in groups),3)
if __name__=='__main__': unittest.main()
