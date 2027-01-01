import unittest
from test_civic import world
import society
import agency


class Care(unittest.TestCase):
    def setUp(self):
        self.w,self.ps=world()
        self.w.update(food=700,wood=100,stone=100)
        self.turn()

    def turn(self,**a):
        ds={p['id']:dict(action='rest') for p in self.ps}
        for i,(domain,action,text) in enumerate(a.values(),1):
            ds[i]=dict(action='x_'+action,speech=text,page=domain)
        return society.resolve(self.w,self.ps,ds,justice=True,version=agency.VERSION)

    def test_consent(self):
        a,b=self.ps[:2]
        for _ in range(3):
            self.turn(a=('health','study',''))
        self.turn(a=('health','train_physician',''),b=('health','request_treatment','1'))
        self.turn(a=('health','treat',''),b=('health','cancel',''))
        self.assertEqual((a['coins'],b['coins']),(4,4))
        self.turn(a=('health','build_hospital',''),b=('health','request_treatment','1'))
        b['injury']=2
        self.turn(a=('health','treat',''))
        self.assertEqual((a['coins'],b['coins'],b['injury']),(4,2,0))

    def test_goat(self):
        self.w['community']['wildlife']['Alderfall']['goat']=1
        p=self.ps[0]
        p['food']=4
        self.turn(a=('animals','goat',''))
        self.turn(a=('animals','name','Fern'))
        self.turn(a=('animals','build_shelter',''))
        self.turn(a=('animals','surrender',''))
        self.turn(a=('animals','rescue',''))
        self.assertEqual(p['animal']['name'],'Fern')
        self.turn(a=('animals','milk',''))
        self.assertEqual(p['food'],1)

    def test_reservoir(self):
        self.turn(a=('environment','build_reservoir',''))
        self.turn(a=('environment','collect',''))
        self.w['civ']['soil']=60
        self.turn(a=('environment','irrigate',''))
        self.assertGreater(self.w['civ']['soil'],60)
