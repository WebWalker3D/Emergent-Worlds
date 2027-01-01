"""Exercise the exposed menus and replay-safe shared state, never production."""
import json
import unittest

import unions
from test_civic import world


class Institutions(unittest.TestCase):
    def setUp(self):
        self.w,self.people = world()
        self.w['agency'] = dict(version=2)
        self.people = self.people[:4]
        self.messages = {p['id']:[] for p in self.people}
        self.events,self.links = [],[]
        for p in self.people:
            p.update(food=5,coins=10,place='Commons')

    @property
    def s(self):
        return self.w['agency']['unions']

    def menu(self,i,domain):
        p = self.people[i-1]
        out = unions.options(self.w,self.people,p,domain)
        self.assertLessEqual(len(out),16)
        self.assertLessEqual(len(unions.context(self.w,p,domain)),250)
        return out

    def pick(self,i,domain,a,text='',blocked=False):
        action = 'u_'+a
        menu = self.menu(i,domain)
        self.assertIn(action,menu)
        return self.run_action(i,action,menu[action][1],text,blocked)

    def run_action(self,i,action,target,text='',blocked=False):
        b = {p['id']:p for p in self.people}
        result = unions.act(self.w,b,b[i],action,target,dict(speech=text),
                            self.messages,self.events,self.links)
        self.assertEqual(result.startswith('Blocked:'),blocked,result)
        return result

    def advance(self,n=1):
        for _ in range(n):
            self.w['tick'] += 1
            unions.finish(self.w,self.people,self.messages,self.events)
            self.w,self.people = json.loads(json.dumps([self.w,self.people]))

    def total(self):
        return (sum(p['coins'] for p in self.people)+self.w['treasury']
                +sum(g['coins']+g.get('reserve',0)+g.get('wage',0)+sum(g.get('pensions',{}).values())
                     for g in self.w['agency'].get('unions',{}).get('groups',{}).values())
                +sum(m['pot'] for m in self.w['agency'].get('unions',{}).get('meetings',{}).values())
                +sum(c['funds'] for c in self.w['community']['councils'].values()))

    def test_belief_is_not_membership(self):
        beliefs = [p['belief'] for p in self.people]
        self.pick(1,'faith','congregation','The Library')
        self.pick(1,'faith','purpose','We question our origins.')
        self.pick(2,'faith','join_1')
        self.pick(2,'faith','amend','Vote on new rituals')
        self.pick(1,'faith','ratify')
        self.advance(9)
        self.assertEqual(self.s['groups']['1']['rules'],'Vote on new rituals')
        self.pick(2,'faith','schism','The Shelf')
        self.assertEqual(self.s['groups']['1']['members'],[1])
        self.assertEqual(self.s['groups']['2']['branch_of'],'1')
        self.pick(2,'faith','leave')
        self.advance()
        self.assertNotIn('2',self.s['groups'])
        self.assertEqual(beliefs,[p['belief'] for p in self.people])

    def test_approval_invites_and_successor(self):
        self.pick(1,'clubs','union','Assembly')
        self.pick(1,'clubs','restrict')
        self.advance(9)
        self.assertNotIn('u_join_1',self.menu(2,'clubs'))
        self.pick(1,'clubs','invite','#2')
        self.pick(2,'clubs','join_1')
        self.pick(1,'clubs','request','Carry timber')
        bound = self.menu(2,'clubs')['u_volunteer'][1]
        self.pick(1,'clubs','request','Play chess')
        self.run_action(2,'u_volunteer',bound,blocked=True)
        self.pick(2,'clubs','volunteer')
        self.pick(1,'clubs','successor','2')
        self.assertEqual(self.s['groups']['1']['leader'],1)
        self.pick(2,'clubs','lead')
        self.assertEqual(self.s['groups']['1']['leader'],2)
        self.pick(2,'clubs','give_food')
        self.pick(1,'clubs','take')
        self.assertEqual(self.people[0]['food'],6)

    def test_escrow_and_location_race(self):
        start = self.total()
        self.pick(1,'events','host_wager','Guess the winner')
        self.pick(2,'events','host_sport','Race',blocked=True)
        self.advance()
        self.pick(1,'events','repeat')
        self.advance()
        self.pick(1,'events','attend')
        self.pick(2,'events','attend')
        self.pick(3,'events','watch')
        self.assertEqual(self.total(),start)
        self.advance(3)
        self.assertEqual(self.total(),start)
        self.assertEqual(sorted(p['coins'] for p in self.people),[9,10,10,11])
        self.assertEqual(self.s['meetings']['1']['attendees'],[])
        self.assertEqual(self.s['meetings']['1']['repeat'],1)

    def test_share_sale_race_debt_and_dividends(self):
        start = self.total()
        self.pick(1,'finance','bank','Bank')
        for i in (2,3):
            self.pick(i,'finance','join_1')
        for _ in range(3):
            self.pick(1,'finance','invest')
        self.pick(1,'finance','list','2')
        bound = self.menu(3,'finance')['u_buy'][1]
        self.pick(2,'finance','buy')
        self.run_action(3,'u_buy',bound,blocked=True)
        self.pick(3,'finance','borrow')
        self.pick(3,'finance','leave',blocked=True)
        self.pick(3,'finance','repay')
        self.pick(1,'finance','dividend')
        self.pick(2,'finance','exchange')
        self.pick(1,'enterprise','give_food')
        self.pick(2,'finance','spend')
        self.advance()
        self.assertEqual(self.total(),start)
        self.pick(1,'enterprise','dissolve')
        self.pick(2,'enterprise','ratify')
        self.advance(9)
        self.assertEqual(self.total(),start)
        self.assertFalse(self.s['groups'])

    def test_pension_inheritance_and_constrained_insurance(self):
        start = self.total()
        self.pick(1,'finance','mutual','Mutual')
        self.pick(2,'finance','join_1')
        self.pick(1,'finance','insure')
        self.people[0]['health']=65
        self.pick(1,'finance','claim')
        self.pick(1,'finance','pension')
        self.people[0].update(will=2,died=1)
        self.advance()
        self.assertEqual(self.total(),start)
        self.assertEqual(self.people[1]['coins'],11)
        self.assertIsNone(self.s['groups']['1']['leader'])
        self.pick(2,'enterprise','lead')

    def test_payroll_race(self):
        start = self.total()
        self.pick(1,'finance','company','Firm')
        self.pick(2,'finance','join_1')
        self.pick(3,'finance','join_1')
        self.pick(1,'finance','invest')
        self.pick(1,'finance','contract','9',blocked=True)
        self.pick(1,'finance','contract','1')
        bound = self.menu(3,'finance')['u_job'][1]
        self.pick(2,'finance','job')
        self.run_action(3,'u_job',bound,blocked=True)
        self.assertEqual(self.total(),start)
        self.assertEqual(self.s['groups']['1']['food'],3)

    def test_no_retroactive_levy(self):
        start = self.total()
        self.pick(1,'politics','tax')
        self.pick(1,'politics','yes')
        self.pick(2,'politics','yes')
        self.advance(9)
        self.assertEqual(self.people[0]['coins'],10)
        self.pick(2,'politics','disobey','I object')
        self.advance(16-self.w['tick'])
        self.assertEqual(self.people[0]['coins'],9)
        self.assertEqual(self.people[1]['coins'],10)
        self.pick(2,'politics','arrears')
        self.assertEqual(self.total(),start)

    def test_campaign_vote_and_party(self):
        self.w['community']['councils']['Alderfall'].update(steward=1,candidates=[1,2])
        self.pick(1,'parties','party','Gardeners')
        self.pick(1,'parties','purpose','Grow food')
        self.pick(1,'politics','promise','I will plant')
        self.pick(2,'politics','recall')
        self.pick(2,'politics','yes')
        self.pick(3,'politics','yes')
        self.advance(9)
        self.assertIsNone(self.w['community']['councils']['Alderfall']['steward'])

    def build_and_list(self,i):
        import households
        b = {p['id']:p for p in self.people}
        self.w.update(wood=20,stone=20)
        result = households.act(self.w,b,b[i],'h_build',None,{},self.messages,self.events,self.links)
        self.assertFalse(result.startswith('Blocked:'),result)
        plot = b[i]['titles'][0]
        self.advance()
        result = households.act(self.w,b,b[i],'h_list',plot,{},self.messages,self.events,self.links)
        self.assertFalse(result.startswith('Blocked:'),result)
        return plot

    def funded_bank(self):
        self.pick(1,'finance','bank','Mercury')
        for i in (2,3):
            self.pick(i,'finance','join_1')
        for _ in range(5):
            self.pick(1,'finance','invest')
        self.advance()

    def test_mortgage_competing_buyers_and_payoff(self):
        original = self.total()
        self.funded_bank()
        plot = self.build_and_list(4)
        self.assertNotIn('u_mortgage',self.menu(2,'finance'))
        self.w['agency']['version'] = 4
        target = self.menu(3,'finance')['u_mortgage'][1]
        self.pick(2,'finance','mortgage')
        self.run_action(3,'u_mortgage',target,blocked=True)
        self.advance()
        self.assertEqual(self.people[1]['titles'],[plot])
        self.assertEqual(self.people[3]['coins'],16)
        self.assertEqual(self.people[1]['coins'],8)
        self.pick(2,'finance','installment')
        self.advance()
        self.pick(2,'finance','repay')
        self.assertEqual(self.people[1]['coins'],3)
        self.assertEqual(self.total(),original)
        self.assertFalse(self.s['groups']['1']['debts'])

    def test_foreclosure_existing_housing_market(self):
        import households
        original = self.total()
        self.w['agency']['version'] = 4
        self.funded_bank()
        plot = self.build_and_list(4)
        self.pick(2,'finance','mortgage')
        self.advance(25)
        self.pick(1,'finance','foreclose')
        self.advance()
        h = self.w['agency']['households']['homes'][plot]
        self.assertEqual(h['price'],6)
        b = {p['id']:p for p in self.people}
        result = households.act(self.w,b,b[3],'h_buy',plot,{},self.messages,self.events,self.links)
        self.assertFalse(result.startswith('Blocked:'),result)
        self.advance()
        self.assertEqual(self.people[2]['titles'],[plot])
        self.assertEqual(self.people[1]['coins'],9)
        self.assertFalse(self.s['groups']['1']['debts'])
        self.assertEqual(self.total(),original)

    def test_relief_no_money_created(self):
        self.w['agency']['version'] = 4
        self.funded_bank()
        self.people[1]['coins'] = 0
        original = self.total()
        self.pick(2,'finance','borrow')
        self.advance(13)
        self.pick(2,'finance','file','I cannot pay.')
        self.assertNotIn('u_relief',self.menu(2,'finance'))
        self.pick(1,'finance','relief')
        self.advance(9)
        self.assertEqual(self.s['groups']['1']['debts']['2']['due'],2)
        self.pick(2,'finance','repay')
        self.assertEqual(self.total(),original)

    def test_note_market_price_and_collateral(self):
        self.w['agency']['version'] = 4
        self.funded_bank()
        original = self.total()
        self.pick(2,'finance','exchange')
        self.pick(2,'finance','exchange')
        self.pick(2,'finance','quote','3')
        target = self.menu(1,'finance')['u_swap'][1]
        self.pick(3,'finance','swap')
        self.run_action(1,'u_swap',target,blocked=True)
        self.assertEqual(self.s['groups']['1']['notes'],{'2':1,'3':3})
        self.pick(3,'finance','redeem')
        self.advance()
        self.assertEqual(self.s['groups']['1']['reserve'],1)
        self.assertEqual(self.total(),original)

    def test_collective_bargain(self):
        self.w['agency']['version'] = 4
        self.pick(1,'finance','company','Bread')
        self.pick(2,'clubs','union','Workers')
        self.pick(3,'clubs','join_2')
        for i in (2,3):
            self.pick(i,'finance','join_1')
        for _ in range(4):
            self.pick(1,'finance','invest')
        self.pick(2,'finance','negotiate','3')
        self.assertNotIn('u_agree',self.menu(1,'finance'))
        self.pick(3,'finance','second')
        self.advance()
        self.pick(1,'finance','agree')
        self.pick(1,'finance','contract','2',blocked=True)
        self.pick(1,'finance','contract','3')
        self.pick(2,'finance','job')
        self.assertEqual(self.people[1]['coins'],13)
        self.advance(17)
        self.pick(1,'finance','contract','1')
