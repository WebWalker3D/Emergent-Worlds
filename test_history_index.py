import sqlite3
import unittest

import archive
import history_index
import society


class HistoryIndex(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.addCleanup(self.db.close)
        archive.initialize(self.db,society.genesis)
        self.w = archive.latest(self.db)
        self.people = archive.residents(self.db,0)

    def save(self,actions=None,effects=None,ledger=None):
        self.w['tick'] += 1
        actions = actions or {}
        effects = effects or {}
        audit = ledger or {}
        people = self.people[:4]
        picks = {p['id']:(None,dict(action=actions.get(p['id'],'rest'),reason='SECRET')) for p in people}
        archive.save(self.db,self.w,people,picks,
                     {p['id']:effects.get(p['id'],'SECRET') for p in people},[],[],
                     {p['id']:audit.get(p['id'],{}) for p in people} if ledger else None)

    def rows(self,kind=None):
        sql = "select * from public_records"
        query = self.db.execute(sql+" where kind=? order by id",(kind,)) if kind else self.db.execute(sql+' order by id')
        return [tuple(r) for r in query]

    def test_backfill_and_restart(self):
        self.assertEqual(len(self.rows('person')),100)
        self.save({1:'build',2:'build',3:'talk'},
                  {1:'Added 2 work to Granary using 2 wood and 2 stone. SECRET',
                   2:'Could not build Granary. Added 2 work to Granary using 2 wood and 2 stone.',
                   3:'Added 2 work to Granary using 2 wood and 2 stone.'})
        self.save()
        self.assertEqual([x[3:5] for x in self.rows('project')],[(1,'Granary')])
        expected = self.rows()
        self.db.execute('drop table public_records')
        self.db.execute('drop table public_record_state')
        for _ in range(2):
            history_index.initialize(self.db)
            self.assertEqual(self.rows(),expected)
        self.assertNotIn('SECRET',str(self.rows()))
        self.assertEqual(self.db.execute('select through_tick from public_record_state').fetchone()[0],2)

    def test_contributors_and_crises(self):
        self.w['civ'] = dict(known={'grid':dict(tick=1,pid=3)},missed=2,shortage=3)
        self.w['agency'] = dict(services={'Town':{'fire':3}})
        self.save({1:'build',2:'study',3:'apply',4:'build'},ledger={
            1:dict(target='Irrigation',changes={'Irrigation progress':[1,3]}),
            2:dict(target='mill',changes={'Watermills research':[4,6]}),
            3:dict(target='grid',changes={'Power grid prototype':[4,5]}),
            4:dict(target='Irrigation',changes={})})
        self.assertEqual(len(self.rows('project')),1)
        self.assertEqual([x[3:5] for x in self.rows('technology')],[(2,'mill'),(3,'grid'),(3,'grid')])
        self.w['agency']['services']['Town']['fire']=0
        self.w['civ'].update(missed=0,shortage=0)
        self.save()
        self.assertEqual(len(self.rows('crisis')),6)
        self.assertTrue(all('ended' in r[-1] for r in self.rows('crisis')[-3:]))

    def test_statements_and_capsules(self):
        self.w['agency'] = dict(entries=[
            dict(published=False,id='secret',tick=1,kind='publish',author=2,text='SECRET'),
            dict(published=True,id='sealed',tick=1,opens=2,kind='publish',author=3,text='DELAYED'),
            dict(published=True,id='letter',tick=1,kind='dispatch',recipient=2,author=1,text='SECRET')],
            hearings={'cases':{'C':dict(id='C',testimony={'1':'First-hand account'},claim='SECRET')}},
            unions={'recent':[dict(tick=1,actor=2,policy='tax',value=True,result='passed',town='Town')]})
        self.w['community'] = dict(board=[dict(tick=1,town='Town',author=4,text='Declaration')])
        self.save()
        self.assertFalse(self.rows('publication'))
        self.assertEqual(len(self.rows('government')),1)
        self.w['agency']['entries']=[]
        self.save()
        self.assertEqual(len(self.rows('testimony')),2)
        self.assertIn('DELAYED',self.rows('publication')[0][-1])
        self.assertNotIn('SECRET',str(self.rows()))

    def test_public_family(self):
        self.people[0].update(born=1,parent=2)
        self.people[2].update(age=89,died=1)
        self.w['life'] = dict(memorial={'3':1})
        self.w['agency'] = dict(households={'stories':[
            dict(tick=1,actor=2,target=4,detail='#2 and #4 agreed to marriage.'),
            dict(tick=1,actor=1,target=4,detail='SECRET')]})
        self.save()
        self.assertEqual(len(self.rows('death')),1)
        self.assertEqual(len(self.rows('family')),2)
        self.assertNotIn('SECRET',str(self.rows()))
