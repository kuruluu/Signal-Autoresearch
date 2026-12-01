import unittest
import pandas as pd
import numpy as np
from researchlab.p132_oil import oil_endpoints,panel,forecasts

class OilTiming(unittest.TestCase):
    def test_monthend_not_average_and_negative_interior(self):
        s=pd.Series([10,-30,20],index=pd.to_datetime(['2020-04-01','2020-04-20','2020-04-30']))
        self.assertEqual(oil_endpoints(s).oil.iloc[0],20)
    def test_stale_endpoint_rejected(self):
        with self.assertRaises(ValueError):oil_endpoints(pd.Series([10],index=pd.to_datetime(['2020-04-20'])))
    def test_two_previous_endpoints(self):
        ix=pd.period_range('2000-01',periods=4,freq='M');o=pd.DataFrame({'oil':[10,20,10,40]},index=ix)
        p=panel(o,pd.Series([1,2,3,4],index=ix))
        self.assertAlmostEqual(p.x.iloc[0],np.log(2));self.assertEqual(p.y.iloc[0],3)
        with self.assertRaises(ValueError):panel(o.iloc[[0,2,3]],pd.Series([1,3,4],index=ix[[0,2,3]]))
    def test_current_and_future_targets_cannot_change_forecast(self):
        ix=pd.period_range('2000-01',periods=8,freq='M');f=pd.DataFrame({'x':range(8),'y':[1,3,2,4,3,5,4,6]},index=ix)
        a=forecasts(f,4);f.loc[ix[4]:,'y']=10000;b=forecasts(f,4)
        self.assertAlmostEqual(a.model.iloc[0],b.model.iloc[0]);self.assertAlmostEqual(a['mean'].iloc[0],b['mean'].iloc[0])

if __name__=='__main__':unittest.main()
