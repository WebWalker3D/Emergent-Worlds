import json
import unittest
import civic
import society
import simulate


def world():
    w, people = society.genesis(ruleset=2)
    people = people[:8]
    settle(w, people, {})
    w['civ'].update(era=4, known={'grid': {'tick':1,'pid':1}})
    for p in people:
        p.update(energy=90, age=25, coins=5)
    return w, people


def settle(w, people, picks):
    choices = {p['id']: dict(action=picks.get(p['id'],'rest'), speech='Club')
               for p in people if not p.get('died')}
    return society.resolve(w, people, choices, enable=True, registry=True,
                           expansion=True, survival='life' not in w, employment=True, community=True)


class CivicTests(unittest.TestCase):
    def test_promise_requires_real_work(self):
        w, people = world()
        p = people[0]
        self.assertIn('pledge', society.options(w, people, p))
        settle(w, people, {p['id']:'pledge'})
        w, people = json.loads(json.dumps([w, people]))
        self.assertIn('promised', civic.context(w, people[0]))
        settle(w, people, {p['id']:'generate'})
        self.assertEqual(w['community']['recent'][-1]['status'], 'fulfilled')
        self.assertEqual(people[0]['reputation']['reliability'], 2)
        self.assertEqual(w['community']['metrics']['generated'], 14)

    def test_breach(self):
        w, people = world()
        settle(w, people, {1:'pledge'})
        for _ in range(4):
            settle(w, people, {})
        self.assertEqual(w['community']['recent'][-1]['status'], 'broken')

    def test_club(self):
        w, people = world()
        settle(w, people, {1:'organize'})
        settle(w, people, {1:'fund', 2:'enroll'})
        settle(w, people, {1:'request'})
        self.assertIn('accept', society.options(w, people, people[1]))
        settle(w, people, {2:'accept'})
        balance = people[1]['coins']
        settle(w, people, {2:'generate'})
        self.assertEqual(people[1]['coins'], balance+1)
        self.assertFalse(w['community']['agreements'])

    def test_prompt(self):
        w, people = world()
        settle(w, people, {1:'notice'})
        r = simulate.prepare(w, people, people[1], [], 0)
        self.assertIn('Club', r['body']['prompt'])
        self.assertIn('generate', r['options'])
        self.assertIn('Blackouts drain energy but do not prevent meals', r['body']['prompt'])
        w['civ']['power'] = 5
        self.assertNotIn('Grid gap now',simulate.prepare(w,people,people[1],[],0)['body']['prompt'])


class MarketTests(unittest.TestCase):
    def setUp(self):
        self.w, self.people = world()
        self.c = self.w['community']
        self.by_id = {p['id']:p for p in self.people}
        self.messages = {i:[] for i in self.by_id}

    def act(self, pid, action, target=None, text='2'):
        return civic.act(self.w, self.by_id, self.by_id[pid], action, target,
                         dict(speech=text), self.messages, [], [])

    def test_competing_buyers(self):
        self.by_id[1]['food'] = 4
        self.act(1,'ask')
        self.act(2,'take_order','1')
        self.act(3,'take_order','1')
        self.assertEqual([self.by_id[i]['coins'] for i in (1,2,3)], [7,3,5])
        self.assertEqual(len(self.c['sales']),1)

    def test_credit(self):
        self.act(1,'lend')
        self.act(2,'borrow','1')
        self.act(2,'repay')
        self.assertEqual(self.by_id[1]['coins'],6)
        self.assertEqual(self.by_id[2]['coins'],4)
        self.assertFalse(self.c['loans'])

    def test_business(self):
        self.act(1,'open_shop')
        self.act(1,'hire')
        self.act(2,'work_shop','1')
        self.act(3,'work_shop','1')
        self.assertEqual(self.c['shops']['1']['shifts'],1)
        self.assertEqual(self.by_id[2]['coins'],7)
        self.assertEqual(self.by_id[3]['coins'],5)


class TransitTests(unittest.TestCase):
    def test_cargo(self):
        import districts
        w, people = world()
        c = w['community']
        w['lands']['Pinewatch']['founded'] = 1
        districts.sync(w)
        civic.council.sync(w)
        a,b = c['towns']['Alderfall'], c['towns']['Pinewatch']
        a['stock']['wood'] = 50
        self.assertEqual(districts.network(w,a,b), ('porter',4,4))
        for town in (a,b):
            town['buildings']['Station'] = dict(condition=90,built=0,builder=1)
        w['civ']['known']['rail'] = {}
        districts.act(w,{},people[0],'dispatch','Pinewatch:wood','',{},[],[])
        self.assertEqual(a['stock']['wood'],20)
        self.assertEqual(b['stock']['wood'],0)
        w['tick'] += 2
        districts.finish(w,people,{},[])
        districts.finish(w,people,{},[])
        self.assertEqual(b['stock']['wood'],30)
        self.assertFalse(c['freight'])


class CouncilTests(unittest.TestCase):
    def test_vote_and_payment(self):
        import council
        w, people = world()
        g = w['community']['councils']['Alderfall']
        council.act(w,{},people[0],'motion','grid_pay','',{},[],[])
        council.act(w,{},people[1],'aye',None,'',{},[],[])
        w['tick'] = g['motion']['end']
        council.finish(w,people,{},[])
        self.assertTrue(g['grid_pay'])
        g['funds'] = 1
        settle(w,people,{1:'generate'})
        self.assertEqual(g['funds'],0)
        self.assertEqual(people[0]['coins'],6)

    def test_restitution(self):
        import council
        w, people = world()
        council.incident(w,people[1],people[0])
        for _ in range(2):
            council.act(w,{2:people[1]},people[0],'compensate','1','',{},[],[])
        self.assertEqual([p['coins'] for p in people[:2]],[4,6])


class CultureTests(unittest.TestCase):
    def test_manual_and_apprenticeship(self):
        import culture
        w, people = world()
        roster = {p['id']:p for p in people}
        messages = {i:[] for i in roster}
        people[0]['expertise'] = [0,5,0]
        culture.act(w,roster,people[0],'publish','manual','Use the mill',messages,[],[])
        culture.act(w,roster,people[1],'read_work','1','',messages,[],[])
        self.assertEqual(people[1]['expertise'][1],1)
        self.assertIn('Use the mill',simulate.knowledge.recall(people[1],w))
        for _ in range(3):
            culture.act(w,roster,people[1],'apprentice',1,'',messages,[],[])
        self.assertEqual(people[1]['lessons'],3)

    def test_child_choices(self):
        w, people = world()
        p = people[0]
        p.update(age=10,vocation='Grower')
        w['community']['guardians']['1'] = dict(adult=2,until=10)
        opts = society.options(w,people,p)
        self.assertIn('accept_guardian',opts)
        self.assertNotIn('lend',opts)


class InformationTests(unittest.TestCase):
    def test_information(self):
        import knowledge
        w,p = world()
        w['information'] = 'local'
        w['lands']['Pinewatch']['founded'] = 1
        civic.districts.sync(w)
        civic.council.sync(w)
        knowledge.observe(w,p)
        self.assertNotIn('Pinewatch',p[0]['reports'])
        p[0]['town'] = 'Pinewatch'
        knowledge.observe(w,p)
        p[0]['town'] = 'Alderfall'
        w['community']['towns']['Pinewatch']['stock']['food'] = 75
        self.assertEqual(p[0]['reports']['Pinewatch']['food'],0)
        prompt = simulate.prepare(w,p,p[0],[],0)['body']['prompt']
        self.assertIn('Pinewatch via visit',prompt)
        self.assertNotIn('Public food',prompt)
        self.assertIn('requested text, price for prices',prompt)

    def test_salience(self):
        import knowledge
        w,p = world()
        w['civ']['shortage'] = 5
        civic.note(p[0],0,'Generate power')
        civic.note(p[0],1,'Saw clouds')
        self.assertIn('Generate',knowledge.recall(p[0],w))


class MemberTests(unittest.TestCase):
    def test_voluntary_rotation(self):
        w,people = world()
        settle(w,people,{1:'organize'})
        civic.associations.act(w,{},people[0],'rotation',None,'',{},[],[])
        settle(w,people,{1:'generate'})
        self.assertEqual(w['community']['agreements']['1']['remaining'],2)
        settle(w,people,{1:'withdraw'})
        self.assertFalse(w['community']['agreements'])

    def test_member_vote_and_invitation(self):
        w,people = world()
        settle(w,people,{1:'organize'})
        roster = {p['id']:p for p in people}
        civic.associations.act(w,roster,people[0],'invite',2,'',{2:[]},[],[])
        settle(w,people,{2:'join_invitation'})
        civic.associations.act(w,roster,people[0],'charter','restricted:True','',{},[],[])
        civic.associations.act(w,roster,people[1],'endorse',None,'',{},[],[])
        for _ in range(7):
            settle(w,people,{})
        self.assertTrue(w['community']['groups']['1']['restricted'])
        self.assertNotIn('enroll',society.options(w,people,people[2]))

class ContinuityTests(unittest.TestCase):
    def test_grid_uses_backup_only_on_shortfall(self):
        w, people = world()
        town = w['community']['towns']['Alderfall']
        town['buildings']['Substation'] = dict(built=1, condition=100, builder=1)
        town['battery'] = 2
        w['civ']['power'] = 5
        settle(w, people, {})
        self.assertEqual(town['battery'], 2)
        settle(w, people, {})
        self.assertEqual(town['battery'], 1)

    def test_activation_keeps_inventory_and_history(self):
        import copy
        w, people = world()
        del w['community']
        w['lands']['Pinewatch'].update(founded=1,level=3)
        w['stocks']['Woodlands'] = 125
        original = copy.deepcopy((w,people))
        civic.begin(w, people)
        self.assertEqual(w['community']['towns']['Pinewatch']['forest'],50)
        for t in w['community']['towns'].values():
            self.assertFalse(any(t['stock'].values()) or t['buildings'] or t['battery'])
        del w['community']
        self.assertEqual((w,people),original)

    def test_production_reserves_inbound_space(self):
        import frontier
        w,people = world()
        w['food'] = w['pantry_capacity'] - 1
        c = w['community']
        c['freight'].append(dict(item='food',amount=4,dest='Alderfall'))
        stock = c['towns']['Alderfall']['stock']
        stock['food'] = 94
        self.assertIn('overflow',society.options(w,people,people[0])['tend'])
        frontier.act(w,people,people[0],'tend','Alderfall',[])
        self.assertEqual(stock['food'],96)
        self.assertEqual(w['food'],w['pantry_capacity'])
        self.assertNotIn('tend',society.options(w,people,people[1]))

    def test_record_election_even_when_tied(self):
        w,people = world()
        c = w['community']
        g = c['councils']['Alderfall']
        g.update(candidates=[1,2],ballots={'1':1,'2':2},next=w['tick']+1)
        settle(w,people,{})
        self.assertIsNone(c['elections'][0]['winner'])
        self.assertEqual(c['elections'][0]['ballots'],{'1':1,'2':2})

    def test_price_is_separate_from_free_text(self):
        w, people = world()
        p = people[0]
        for _ in range(100):
            req = simulate.prepare(w,people,p,[],0)
            if 'bid' in req['options']:
                break
            settle(w,people,{})
        self.assertIn('bid',req['options'])
        self.assertIn('price',req['body']['json_schema']['required'])
        intents = {q['id']:dict(action='rest') for q in people}
        intents[1] = dict(action='bid', price='1', speech='I want two rations')
        society.resolve(w,people,intents)
        self.assertEqual(next(iter(w['community']['orders'].values()))['price'],1)

    def test_local_generation_competes_for_one_log(self):
        w,p = world()
        w['wood'] = 0
        stock = w['community']['towns']['Alderfall']['stock']
        stock['wood'] = 1
        self.assertIn('local_generate',society.options(w,p,p[0]))
        self.assertNotIn('generate',society.options(w,p,p[0]))
        settle(w,p,{1:'local_generate',2:'local_generate'})
        self.assertEqual(w['community']['metrics']['generated'],14)
        self.assertEqual(w['civ']['power'],9)
        self.assertEqual(stock['wood'],0)
        self.assertEqual(w['wood'],0)

    def test_population_limit_and_housing_costs(self):
        import survival
        w, people = world()
        site=w['lands']['Alderfall']
        site.update(level=6,capacity=140)
        self.assertNotIn('housing',society.options(w,people,people[0]))
        w['life']['target']=1000
        w.update(wood=50,stone=50)
        settle(w,people,{1:'housing'})
        self.assertEqual((site['capacity'],w['wood'],w['stone']),(148,42,42))
        site['capacity']=1100
        w['life']['target']=1100
        self.assertTrue(survival._vacancy(w,[people[0]]*999,people[0]))
        self.assertFalse(survival._vacancy(w,[people[0]]*1000,people[0]))
