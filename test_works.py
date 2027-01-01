"""Real menus, ledger and deterministic settlement for resident-created works."""
import json
import unittest
from unittest.mock import patch

import agency
import society
import works
from test_civic import world


class WorksTests(unittest.TestCase):
    def setUp(self):
        rules = patch.object(agency,'MODULES',{1:[works]})
        rules.start()
        self.addCleanup(rules.stop)
        self.w,self.people = world()
        self.w['agency'] = dict(version=1, entries=[])
        self.w['food'] = 700
        self.w['civ'].update(power=300, known=dict.fromkeys(
            ['script','press','grid','canals','schools','computer','sanitation','clean','chips']))
        for p in self.people:
            p['town'] = 'Alderfall'
        self.history = []

    @property
    def catalog(self):
        return works._catalog(self.w)

    def menu(self, pid, domain, contact=None):
        p = dict(self.people[pid-1],domain=domain,contact=contact)
        choices = works.options(self.w,self.people,p,domain)
        self.assertLessEqual(len(choices),16)
        self.assertLessEqual(len(works.context(self.w,p,domain)),250)
        return choices

    def advance(self, *orders):
        choices = {p['id']:dict(action='rest') for p in self.people}
        for pid, domain, action, text, contact in orders:
            name = 'w_'+action
            self.assertIn(name,self.menu(pid,domain,contact))
            page = domain + (':'+str(contact) if contact else '')
            choices[pid] = dict(action=name,speech=text,page=page)
        effects,events,links = society.resolve(self.w,self.people,choices,employment=True)
        self.history.extend(self.w['agency']['entries'])
        self.w,self.people = json.loads(json.dumps([self.w,self.people]))
        return effects

    def choose(self,pid,domain,action,text='',contact=None,blocked=False):
        effect = self.advance((pid,domain,action,text,contact))[pid]
        self.assertEqual('Blocked:' in effect,blocked,effect)
        return effect

    def test_open_workshop(self):
        self.assertEqual(self.catalog,{})
        self.choose(1,'arts','start','unknown: Wind',blocked=True)
        self.choose(1,'arts','start','poem: Wind')
        self.assertNotIn('w_read',self.menu(2,'arts'))
        self.choose(1,'arts','append','A pale bird.')
        self.choose(1,'arts','revise','A pale wing.')
        self.choose(1,'arts','collaborate',contact=2)
        self.choose(2,'arts','append','Over barley.')
        self.choose(1,'arts','publish')
        self.assertEqual(self.catalog['work1']['contributors'],[2])
        self.assertIn('A pale wing. Over barley.',self.choose(3,'arts','read'))
        self.choose(3,'arts','review','+I recognize that bird.')
        self.choose(3,'arts','review','+I saw another.')
        self.assertEqual(self.people[0]['reputation']['credibility'],1)
        self.choose(1,'arts','perform')
        self.choose(1,'arts','give',contact=2)
        self.choose(2,'arts','preserve')
        self.assertEqual(self.catalog,{})
        self.assertTrue(any(r['text']=='A pale bird.' and not r['published'] for r in self.history))
        self.assertTrue(any(r['text']=='A pale wing. Over barley.' and r['published'] for r in self.history))

    def test_price_race(self):
        self.choose(1,'arts','start','sculpture: Star')
        self.choose(1,'arts','append','Five lines')
        self.choose(1,'arts','publish')
        self.choose(1,'arts','sell','3')
        coins = self.people[0]['coins']
        total = sum(p['coins'] for p in self.people)+self.w['treasury']
        effects = self.advance((2,'arts','buy','',None),(3,'arts','buy','',None))
        self.assertEqual(sum('Blocked:' in e for e in effects.values()),1)
        self.assertEqual(self.people[0]['coins'],coins+3)
        self.assertEqual(sum(p['coins'] for p in self.people)+self.w['treasury'],total)
        self.assertIn(self.catalog['work1']['owner'],(2,3))

    def test_newspaper(self):
        self.choose(1,'news','found','newspaper: Pine Gazette')
        self.choose(1,'news','manage')
        self.choose(1,'news','fee','2')
        self.choose(1,'news','invite',contact=2)
        self.choose(2,'news','start','report: New mills')
        self.choose(2,'news','append','Two more mills opened.')
        self.choose(2,'news','issue')
        self.assertNotIn('w_check',self.menu(3,'news'))
        self.choose(3,'news','read')
        # Two overnight taxes also settled during this sequence.
        self.assertEqual([p['coins'] for p in self.people[:3]],[4,3,1])
        self.choose(3,'news','repeat','I heard about mills.')
        self.choose(4,'news','read')
        self.choose(4,'news','check','I inspected only one.')
        self.assertEqual(self.catalog['work4']['ref'],'work3')
        self.assertEqual(self.catalog['work3']['ref'],'work2')
        self.assertEqual(self.catalog['work2']['outlet'],'work1')
        self.assertEqual([r['author'] for r in self.history if r['kind']=='read'],[3,4])

    def test_interview_and_confidential_source(self):
        self.choose(1,'news','private_tip','Hidden source',2)
        self.assertNotIn('Hidden source',json.dumps(self.w))
        self.assertIn('Hidden source',works.context(self.w,self.people[1],'news'))
        self.assertNotIn('Hidden source',works.context(self.w,self.people[2],'news'))
        self.choose(1,'news','interview','What do you remember?',2)
        self.assertIn('remember',works.context(self.w,self.people[1],'news'))
        self.choose(2,'news','answer','I saw a light.')
        self.assertIn('a light',self.choose(3,'news','read'))

    def test_knowledge_transmission(self):
        self.choose(1,'education','found','university: Hill College')
        self.assertNotIn('w_practice_clean',self.menu(2,'education'))
        timber = self.w['wood']
        self.choose(1,'education','experiment_clean')
        self.assertEqual(timber-1,self.w['wood'])
        self.choose(1,'education','start','textbook: Solar')
        self.choose(1,'education','document','canals',blocked=True)
        self.choose(1,'education','document','clean')
        self.choose(1,'education','append','Collect power in daylight.')
        self.choose(1,'education','issue')
        self.choose(2,'education','read')
        self.assertEqual(self.people[1]['techniques'],['clean'])
        self.assertIn('Applied clean',self.choose(2,'education','practice_clean'))
        self.choose(1,'education','destroy')
        self.assertNotIn('w_practice_clean',self.menu(3,'education'))
        self.assertIn('w_experiment_clean',self.menu(3,'education'))
        self.assertIn('clean',self.w['civ']['known'])

    def test_mail_delay(self):
        self.choose(1,'communications','found','post-office: Pigeon')
        self.choose(2,'communications','send','The road is clear.',3)
        for _ in range(3):
            self.assertNotIn('road is clear',self.advance()[3])
        self.assertIn('road is clear',self.advance()[3])
        self.assertNotIn('road is clear',self.advance()[3])

    def test_digital_gates(self):
        self.w['civ']['known'].pop('computer')
        self.choose(1,'communications','found','website: Home',blocked=True)
        self.assertEqual(self.people[0]['coins'],5)
        self.w['civ']['known']['computer'] = dict(tick=self.w['tick'],pid=1)
        self.choose(1,'communications','found','website: Home')
        self.choose(1,'communications','start','webpage: Welcome')
        self.choose(1,'communications','append','Hello!')
        self.choose(1,'communications','issue')
        self.people[1]['town']='Other'
        self.assertIn('w_read',self.menu(2,'communications'))
        self.w['civ']['power']=0
        self.assertNotIn('w_read',self.menu(2,'communications'))

    def test_capsule_and_heir(self):
        self.choose(1,'legacy','start','capsule: Roots')
        self.choose(1,'legacy','append','Our family tree.')
        self.choose(1,'legacy','publish')
        self.assertNotIn('w_read',self.menu(2,'legacy'))
        self.w['tick'] += 112
        self.assertIn('w_read',self.menu(2,'legacy'))
        self.people[0].update(will=2,died=self.w['tick'])
        works.finish(self.w,self.people,{2:[]},[])
        self.assertEqual(self.catalog['work1']['owner'],2)
        self.assertEqual(self.catalog['work1']['author'],1)
