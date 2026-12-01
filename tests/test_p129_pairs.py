import unittest
import numpy as np
import pandas as pd
from researchlab.p129_pairs import pair_path,choose_pairs

class PairAccounting(unittest.TestCase):
    def test_gap_direction_and_terminal_loss(self):
        # Positive prior spread signals short A/long B, even though the gap reverses it.
        op=np.array([[90.,100.],[120.,100.]])
        cl=np.array([[110.,100.],[130.,100.]])
        pnl,_,fills=pair_path(op,cl,cl/100,.02,[110,100],.1,leg=100)
        self.assertEqual([f['action'] for f in fills],['entry_open','exit_terminal_close'])
        self.assertLess(fills[0]['units'][0],0)
        self.assertAlmostEqual(pnl.sum(),100*(1-130/90))

    def test_crossing_exits_next_open(self):
        op=np.array([[110.,100.],[90.,100.],[95.,100.]])
        cl=np.array([[90.,100.],[94.,100.],[100.,100.]])
        pnl,_,fills=pair_path(op,cl,cl/100,.02,[110,100],.1,leg=100)
        self.assertEqual(fills[1]['action'],'exit_open')
        self.assertEqual(fills[1]['day'],1)
        self.assertAlmostEqual(pnl.sum(),100*(1-90/110))

    def test_terminal_entry_is_not_filled(self):
        pnl,_,fills=pair_path([[110,100]],[[120,100]],[[1.2,1]],.02,[110,100],.1)
        self.assertEqual(fills,[]);self.assertEqual(pnl.sum(),0)

    def test_duplicate_pairs_and_empty_slots(self):
        c=pd.DataFrame({'A':[1,1.01,1.02],'B':[1,1.011,1.021]});v=c*100
        pairs=choose_pairs(c,v)
        self.assertEqual(len(pairs),1);self.assertEqual(pairs[0]['pair'],('A','B'))

    def test_future_price_does_not_change_earlier_fill(self):
        op=np.array([[110.,100.],[110.,100.],[110.,100.]])
        cl=np.array([[112.,100.],[113.,100.],[114.,100.]])
        _,_,a=pair_path(op,cl,cl/100,.02,[110,100],.1)
        cl[-1]=[999,100]
        _,_,b=pair_path(op,cl,cl/100,.02,[110,100],.1)
        self.assertEqual(a[0],b[0])

if __name__=='__main__':unittest.main()
