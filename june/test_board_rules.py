"""Regression tests for the two added experimental factors. Put the patched model on PYTHONPATH."""
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D
import json
from pathlib import Path
import unittest
from board_rules import BoardSimulation, BoardLiquidity, BUILD_LIMIT
from simulation import Simulation, OPEN, START
from rdm_design import POLICIES, assumptions, external_path, future
import rdm_design


class BoardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.x=json.loads((rdm_design.ROOT/'data/rdm_main.json').read_text())[0]
        cls.path=external_path(cls.x)
        cls.policy=next(p for p in POLICIES if p.name=='common_12m')

    def make(self,typ=BoardSimulation,end=START,**kwargs):
        settings=replace(assumptions(self.x,'continuation'),**kwargs)
        return typ(future(self.x),self.policy,settings,external_path=self.path,end=end)

    def test_existing_assets_only(self):
        s=self.make()
        base=self.make(Simulation)
        self.assertEqual(s.backing(),base.backing())
        self.assertEqual(s.quote(),base.quote())
        self.assertEqual(s.liq.reserve+s.liq.unavailable_designation, D(OPEN['designated_reserve_usd_approx']))
        self.assertEqual(s.liq.reserve_cash+s.liq.free,s.liq.cash)

    def test_purpose_and_floor(self):
        s=self.make(foreign_liquidity_available=True)
        q=s.liq
        cap=q.free
        actual,short=q.pay(cap+1,'debt_principal')
        self.assertEqual(actual,cap)
        self.assertEqual(short,1)
        for kind in ('operating_payment','conversion_cash','STRC_redemption','Bitcoin_purchase','other_principal'):
            self.assertEqual(q.pay(1,kind)[0],0)
        prior=q.reserve
        available=min(prior-s.floor(),q.reserve_cash)
        self.assertGreater(available,0)
        amt,_=q.pay(available+1,'debt_coupon')
        self.assertEqual(amt,available)
        self.assertEqual(q.reserve,s.floor())
        self.assertEqual(q.replenishment_credit,amt)

    def test_pending_sales_and_replenishment(self):
        s=self.make(foreign_liquidity_available=True)
        q=s.liq
        q.pay(D('300000000'),'debt_coupon')
        credit=q.replenishment_credit
        self.assertGreater(credit,0)
        old=q.reserve
        free_before_trades=q.free
        cash=q.cash
        s.sale('replenish',credit,D(100000))
        self.assertAlmostEqual(q.reserve-old,credit,places=6)
        self.assertAlmostEqual(q.replenishment_credit,D(0),places=6)
        self.assertEqual(q.cash,cash)
        free=q.free
        s.sale('build',BUILD_LIMIT*3,D(100000))
        self.assertLessEqual(q.build_gross,BUILD_LIMIT+D('.000001'))
        self.assertAlmostEqual(q.build_gross,BUILD_LIMIT,places=5)
        self.assertLessEqual(q.free,free)
        q.settle(s.day+timedelta(days=15))
        self.assertAlmostEqual(q.free,free_before_trades,places=4)
        self.assertTrue(q.reserve>=old)

    def test_direct_receipts_keep_purpose(self):
        s=self.make(foreign_liquidity_available=True)
        q=s.liq
        s.sale('direct',D(50000000),D(100000))
        q.settle(s.day+timedelta(days=10))
        self.assertGreater(q.direct_cash,D('49999999'))
        reserve=q.reserve
        q.pay(q.free+1,'operating_payment')
        self.assertGreater(q.direct_cash,D('49999999'))
        self.assertEqual(q.pay(25,'other_interest')[0],25)
        self.assertEqual(q.direct_paid,25)
        self.assertEqual(q.reserve,reserve)

    def test_forecast_components_and_information(self):
        for typ in (Simulation,BoardSimulation):
            s=self.make(typ,put_fraction=0,planning_put_fraction=.5)
            s.day=date(2027,1,4)
            parts=s.needed(365,by_purpose=True)
            self.assertAlmostEqual(sum(parts),s.needed(365),places=5)
            s.a=replace(s.a,put_fraction=1)
            self.assertEqual(parts,s.needed(365,by_purpose=True))
            s.a=replace(s.a,planning_put_fraction=None)
            high=s.needed(365)
            s.a=replace(s.a,put_fraction=0)
            self.assertEqual(high-s.needed(365),D('1010000000'))

    def test_realized_put_still_paid(self):
        for actual in (0,.5,1):
            s=self.make(put_fraction=actual,planning_put_fraction=.5)
            s.day=date(2027,9,15)
            s.liq.record(D('1500000000'),'test_free_cash')
            before=s.debt['2028']
            s.debt_payments()
            self.assertEqual(before-s.debt['2028'],before*D(str(actual)))

    def test_same_pre_put_path_across_realizations(self):
        for typ in (Simulation,BoardSimulation):
            states=[]
            for actual in (0,1):
                s=self.make(typ,date(2027,1,4),put_fraction=actual,planning_put_fraction=.5)
                states.append(s.run()['terminal'])
            self.assertEqual(states[0],states[1])


if __name__=='__main__':
    unittest.main()
