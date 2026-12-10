"""Purpose-specific June 29 authority, applied to two archived 12-month policies."""
from mechanics import Liquidity
from simulation import Simulation, D, Z, EPS, OPEN, ORDER, TERMS, is_open, money

BUILD_LIMIT = D('1250000000')
UNIT_LIMIT = D('100000')
INTEREST = {'debt_coupon', 'call_accrued_interest', 'other_interest'}


def covered(kind):
    return kind in INTEREST or kind in {k+'_dividend' for k in ORDER}


class BoardLiquidity(Liquidity):
    """Designation is a tag within existing assets. Settlement uses the core ledger."""
    def initialize_tags(self, sim):
        self.sim = sim
        total = money(OPEN['designated_reserve_usd_approx'])
        self.reserve_treasury = min(total, self.treasury)
        self.reserve_cash = min(total-self.reserve_treasury, self.cash)
        self.unavailable_designation = total-self.reserve_treasury-self.reserve_cash
        self.direct_cash = Z
        self.tagged_receivables = []
        self.drawn = Z
        self.reimbursed = Z
        self.replenishment_credit = Z
        self.build_gross = Z
        self.sale_net = {k:Z for k in ('build','replenish','direct')}
        self.direct_paid = Z

    def incoming(self, tag):
        return sum((n for _,n,t in self.tagged_receivables if t==tag), Z)

    @property
    def reserve(self):
        return self.reserve_cash+self.reserve_treasury+self.incoming('reserve')

    @property
    def free(self):
        return max(Z,self.usable-self.reserve_cash-self.direct_cash)

    def permitted_reserve_cash(self):
        return max(Z,min(self.reserve_cash,self.reserve-self.sim.floor()))

    def available(self, kind):
        if covered(kind):
            return min(self.usable,self.free+self.direct_cash+self.permitted_reserve_cash())
        return self.free

    def pay(self, amount, kind, distribution=False):
        amount = money(amount)
        cap = self.available(kind)
        eligible_reserve = self.permitted_reserve_cash() if covered(kind) else Z
        payment,_ = super().pay(min(amount,cap),kind,distribution)
        if covered(kind):
            direct = min(payment,self.direct_cash)
            reserve = min(payment-direct,eligible_reserve)
            self.direct_cash -= direct
            self.direct_paid += direct
            self.reserve_cash -= reserve
            self.drawn += reserve
            self.replenishment_credit += reserve
        return payment,amount-payment

    def pay_tax(self, amount):
        return super().pay_tax(min(amount,max(Z,self.cash-self.reserve_cash-self.direct_cash)))

    def treasury_sale(self, amount, settlement_date, haircut='0'):
        reserve_part = max(Z, amount-(self.treasury-self.reserve_treasury))
        super().treasury_sale(amount,settlement_date,haircut)
        self.reserve_treasury -= reserve_part
        if reserve_part:
            net = reserve_part*(1-money(haircut))
            self.tagged_receivables.append((settlement_date,net,'reserve'))

    def settle(self, day):
        super().settle(day)
        remaining = []
        for due,amount,tag in self.tagged_receivables:
            if due>day:
                remaining.append((due,amount,tag))
            elif tag=='reserve':
                self.reserve_cash += amount
            else:
                self.direct_cash += amount
        self.tagged_receivables = remaining

    def restore_from_free(self):
        amount = min(self.free,max(Z,self.sim.floor()-self.reserve))
        if amount:
            self.reserve_cash += amount
            self.use_credit(amount)

    def use_credit(self, amount):
        restored = min(self.replenishment_credit,amount)
        self.replenishment_credit -= restored
        self.reimbursed += restored


class BoardSimulation(Simulation):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.policy.name not in ('common_12m','retire_12m'):
            raise ValueError('This design specifies two 12-month common-financed policies.')
        base = self.liq
        self.liq = BoardLiquidity(base.cash,base.treasury,base.restricted,
                                  tax_reserved=base.tax_reserved,legal_budget=base.legal_budget)
        self.liq.initialize_tags(self)
        self.first_gap = None
        self.max_gap = Z
        self.gap_days = 0
        self.preferred_rates = {k:D('.08') if k=='STRK' else D('.10') for k in ORDER}
        self.coupons = {k:money(t['coupon_rate']) for k,t in TERMS.items()}

    def floor(self):
        # Annual expense at today's share counts, note principal, USD FX and rates.
        dividends = sum((p.shares*100*self.fx(k)*
                         (self.strc_rate if k=='STRC' else self.preferred_rates[k])
                         for k,p in self.pref.items()),Z)
        interest = sum((v*self.coupons[k] for k,v in self.debt.items()),Z)
        return dividends+interest+self.other*money(self.a.other_loan_rate)

    def cash_available_for(self,kind):
        return self.liq.available(kind)

    def settle_pending(self):
        super().settle_pending()
        self.liq.restore_from_free()

    def record(self,day):
        super().record(day)
        q=self.liq
        if not isinstance(q,BoardLiquidity):
            return
        q.restore_from_free()
        assert min(q.reserve_cash,q.reserve_treasury,q.direct_cash,q.replenishment_credit)>=-EPS
        assert q.reserve_cash+q.direct_cash<=q.cash+EPS and q.reserve_treasury<=q.treasury+EPS
        assert q.build_gross<=BUILD_LIMIT+EPS and abs(q.drawn-q.reimbursed-q.replenishment_credit)<EPS
        short=max(Z,self.floor()-q.reserve)
        if short>D('.01'):
            self.first_gap = self.first_gap or str(day)
            self.gap_days += 1
            self.max_gap=max(self.max_gap,short)

    def free_projected(self):
        q=self.liq
        return max(Z,self.projected_cash()-q.reserve_cash-q.direct_cash-q.incoming('reserve')-q.incoming('direct'))

    def reserve_gap(self,general,preferred,interest):
        q=self.liq
        return max(Z,self.floor()-q.reserve,preferred+interest-q.reserve-q.direct_cash-q.incoming('direct'))

    def upcoming_direct(self,near,protect_general=None):
        q=self.liq
        general,preferred,interest=near
        permitted = min(preferred,max(Z,q.legal_budget))+interest
        free_after_general = max(Z,self.free_projected()-(general if protect_general is None else protect_general))
        usable_earmarked = q.direct_cash+q.incoming('direct')+max(Z,q.reserve-self.floor())
        return max(Z,permitted-free_after_general-usable_earmarked)

    def sale(self, purpose, target_net, units_left):
        q=self.liq
        if target_net<=EPS or units_left<=0 or self.btc.units<=0:
            return Z
        price=self.pt['btc']
        basis=self.btc.basis/self.btc.units
        net_per=price*D('.999')-max(Z,price*D('.999')-basis)*money(self.a.tax_rate)
        units=min(self.btc.units,units_left,target_net/net_per)
        if purpose=='build':
            units=min(units,max(Z,BUILD_LIMIT-q.build_gross)/price)
        if units<=0:return Z
        due=self.settlement(self.day,self.a.asset_settlement_days,'FED_NY')
        sale=self.btc.sell(units,price,'.001',self.a.tax_rate,q,due)
        net=sale['proceeds']-sale['tax_reserved']
        if purpose=='build':
            q.build_gross+=sale['gross']
        elif purpose=='replenish':
            assert net<=q.replenishment_credit+EPS
            q.use_credit(net)
        q.tagged_receivables.append((due,net,'direct' if purpose=='direct' else 'reserve'))
        q.sale_net[purpose]+=net
        self.metrics['btc_sold']+=units
        self.metrics['tax_reserved_total']+=sale['tax_reserved']
        self.log('Bitcoin_sale',purpose=purpose,units=units,settlement=str(due),**sale)
        return units

    def direct_sale_target(self,near,annual):
        return self.upcoming_direct(near)

    def finance(self):
        if not is_open(self.day,'US_EQUITY') or str(self.day) in self.a.exceptional_market_closures:
            return
        q=self.liq
        monthly=self.last_month!=(self.day.year,self.day.month)
        if monthly:self.last_month=(self.day.year,self.day.month)
        annual=self.needed(365,by_purpose=True)
        near=self.needed(12,by_purpose=True)
        # Retain the release's Treasury-first settlement sequence and cash target.
        if q.treasury:
            treasury_order=min(q.treasury,max(Z,sum(annual)-self.projected_cash()))
            # With purpose restrictions, some reserve cash can be needed despite free cash existing.
            treasury_order=max(treasury_order,min(q.reserve_treasury,
                max(Z,min(near[1],max(Z,q.legal_budget))+near[2]-q.reserve_cash-q.incoming('reserve')-q.direct_cash-q.incoming('direct'))))
            if treasury_order:
                due=self.settlement(self.day,self.a.asset_settlement_days,'FED_NY')
                q.treasury_sale(treasury_order,due,self.a.treasury_haircut)
        def issue_gap(parts):
            general,preferred,interest=parts
            return max(Z,general+self.reserve_gap(general,preferred,interest)-self.free_projected())
        if monthly or issue_gap(near)>EPS or self.upcoming_direct(near)>EPS:
            growth=Z
            if monthly and self.backing()>0 and self.quote()*self.economic_common()>self.backing()*D('1.02'):
                growth=money(self.policy.common_monthly_growth)
            net=max(issue_gap(annual),self.upcoming_direct(near))+growth
            self.issue('MSTR',min(net/D('.99'),D('1100000000')*self.pt['capacity']))
        reserve_short=max(Z,self.reserve_gap(*annual)-max(Z,self.free_projected()-annual[0]))
        limit=UNIT_LIMIT
        request=min(q.replenishment_credit,reserve_short)
        before=q.sale_net['replenish']
        limit-=self.sale('replenish',request,limit)
        reserve_short-=q.sale_net['replenish']-before
        limit-=self.sale('build',reserve_short,limit)
        self.sale('direct',self.direct_sale_target(near,annual),limit)
        if self.deferrals:self.metrics['strf_efforts_observations']+=1
        if monthly:
            surplus=max(Z,q.free-annual[0]-self.reserve_gap(*annual))
            self.allocate_surplus(surplus)
        if self.a.equity_settlement_days==0 or self.a.asset_settlement_days==0:self.settle_pending()

    def snapshot(self):
        s=super().snapshot()
        q=self.liq
        s['board']={'reserve':q.reserve,'reserve_cash':q.reserve_cash,'reserve_treasury':q.reserve_treasury,
                    'unavailable_opening_designation':q.unavailable_designation,'floor':self.floor(),
                    'first_floor_gap':self.first_gap,'floor_gap_days':self.gap_days,'max_floor_gap':self.max_gap,
                    'reserve_build_gross':q.build_gross,'net_sales_by_purpose':dict(q.sale_net),
                    'direct_paid':q.direct_paid,'reserve_drawn':q.drawn,'reserve_reimbursed':q.reimbursed,
                    'unrestricted_cash':q.free,'direct_cash':q.direct_cash}
        return s


class PreserveAnnualFreeCash(BoardSimulation):
    """Timing sensitivity: protect the year's forecast general obligations before
    using unrestricted money for imminent eligible dividends or interest.
    The common issuance order, floor, current payable window and sale cap are identical.
    """
    def direct_sale_target(self,near,annual):
        return self.upcoming_direct(near,protect_general=annual[0])
