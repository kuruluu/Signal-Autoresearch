import json
import unittest
from unittest.mock import Mock
from paperlab.core import Config
from paperlab.preflight import inspect

class PreflightTest(unittest.TestCase):
    def test_read_only(self):
        b=Mock(spec=['account','clock','calendar','positions','open_orders','asset'])
        b.account.return_value=dict(status='ACTIVE',cash='10000',equity='10000',buying_power='10000',account_blocked=False,trading_blocked=False)
        b.clock.return_value={'timestamp':'2026-12-18T07:00:00-05:00'}
        b.calendar.return_value=[dict(date='2026-12-18',open='09:30',close='13:00')]
        b.positions.return_value=b.open_orders.return_value=[]
        b.asset.return_value={'class':'us_equity','tradable':True,'status':'active'}
        with open('config.json') as f:
            c=Config(**json.load(f))
        self.assertFalse(inspect(b,c)['account_blockers'])
        b.positions.return_value=[{}]
        b.account.return_value['cash']='0'
        self.assertEqual(len(inspect(b,c)['account_blockers']),2)
