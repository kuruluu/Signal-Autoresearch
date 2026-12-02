import unittest
import numpy as np
import pandas as pd
from researchlab.p174_causal import targets,rebalance,simulate


class CausalRiskParity(unittest.TestCase):
    def history(self):
        dates=pd.date_range('2010-01-01',periods=90,freq='BME')
        n=np.arange(len(dates));r=np.c_[.01+.04*np.sin(n),.002+.015*np.cos(n*.7)]
        return pd.DataFrame(100*np.cumprod(1+r,axis=0),index=dates,columns=['SPY','IEF'])

    def test_warmup_and_next_month_target(self):
        c=self.history();s=targets(c)
        self.assertEqual(min(s),c.index[36].to_period('M')+1)
        self.assertFalse(c.index[35].to_period('M')+1 in s)
        self.assertTrue(all((w>=0).all() and w.sum()<=2+1e-12 for w in s.values()))

    def test_future_prices_cannot_change_prior_targets(self):
        c=self.history();a=targets(c);cut=c.index[55];d=c.copy();d.loc[d.index>cut]*=np.array([7.,.1]);b=targets(d)
        for month in a:
            if month<=cut.to_period('M')+1:np.testing.assert_array_equal(a[month],b[month])

    def test_first_next_open_including_overnight_gap(self):
        dates=pd.to_datetime(['2020-01-31','2020-02-03','2020-02-04'])
        op=pd.DataFrame([[100,100],[200,100],[200,100]],index=dates,columns=['SPY','IEF']);cl=op.copy()
        schedule={pd.Period('2020-01'):[0,1],pd.Period('2020-02'):[1,0]}
        ledger,fills,_=simulate(op,cl,schedule,apr=0,bps=0,commission=0,liquidate=False)
        self.assertEqual(fills[1]['date'],'2020-02-03')
        self.assertEqual(fills[1]['units'][0],50.)
        np.testing.assert_allclose(ledger.equity,10000)

    def test_fees_and_terminal_liquidation_conserve_wealth(self):
        cash,units,fee,notional,tickets=rebalance(10000,np.zeros(2),np.array([100,50]),np.array([.6,.4]))
        self.assertAlmostEqual(cash+units@np.array([100,50])+fee,10000,places=7)
        self.assertAlmostEqual(fee,notional*.0005+2,places=7)
        self.assertEqual(tickets,2)
        dates=pd.to_datetime(['2020-01-02','2020-01-03']);bars=pd.DataFrame(100.,index=dates,columns=['SPY','IEF'])
        led,fills,_=simulate(bars,bars,{pd.Period('2020-01'):[.6,.4]})
        self.assertEqual(len(fills),2)
        self.assertAlmostEqual(led.equity.iloc[-1]+led.fees.sum(),10000,places=7)
        self.assertAlmostEqual(led.cash.iloc[-1],led.equity.iloc[-1])
        np.testing.assert_allclose(led.cash+led.gross,led.equity,rtol=0,atol=1e-7)
        self.assertEqual(led.gross.iloc[-1],0)

    def test_weekend_financing_uses_calendar_days(self):
        dates=pd.to_datetime(['2020-01-31','2020-02-03']);bars=pd.DataFrame(100.,index=dates,columns=['SPY','IEF'])
        schedule={pd.Period('2020-01'):[2,0],pd.Period('2020-02'):[2,0]}
        led,_,_=simulate(bars,bars,schedule,apr=.08,bps=0,commission=0,liquidate=False)
        expected=10000*((1+.08/365)**3-1)
        self.assertAlmostEqual(led.financing.sum(),expected,places=7)
        self.assertAlmostEqual(led.equity.iloc[-1],10000-expected,places=7)

    def test_maintenance_failure_is_preserved(self):
        dates=pd.to_datetime(['2020-01-02','2020-01-03']);op=pd.DataFrame(100.,index=dates,columns=['SPY','IEF']);cl=op.copy();cl.iloc[-1,0]=55
        led,_,breaches=simulate(op,cl,{pd.Period('2020-01'):[2,0]},apr=0,bps=0,commission=0,liquidate=False)
        self.assertAlmostEqual(led.equity.iloc[-1],1000)
        self.assertTrue(any(x['reason']=='maintenance' for x in breaches))

if __name__=='__main__':unittest.main()
