import unittest, json, sqlite3
from itertools import combinations
import analiz as a


class Tarim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=a.oku('tarim.csv')
        cls.sub=a.oku('kalemler.csv')
        cls.d=a.hazirla(cls.raw,cls.sub)
        cls.poly,cls.edges=a.katmanlar(json.loads((a.DATA/'78.topo.json').read_text()),cls.d)
        cls.pairs=[f['properties'] for f in cls.edges]

    def test_total(self):
        for k,expected in [('toplam_da',718410),('ekim_da',464823),('nadas_da',185905),('ekilmeyen_da',253587)]:
            self.assertEqual(sum(p[k] for p in self.d.values()),expected)

    def test_data(self):
        for rows in [self.raw[:-1],self.raw+self.raw[:1],[{**self.raw[0],'nadas_da':'4'}]+self.raw[1:]]:
            with self.assertRaises(ValueError):
                a.hazirla(rows,self.sub)

    def test_shape(self):
        self.assertEqual(len(self.poly),6)
        for f in self.poly:
            r=f['geometry']['coordinates'][0]
            self.assertEqual(r[0],r[-1])
            self.assertTrue(all(32<x<34 and 40<y<42 for x,y in r))

    def test_adjacency(self):
        # Bağımsız kontrol: ortak yay kimlikleri yerine poligon kenarlarını karşılaştır.
        def sides(f):
            r=f['geometry']['coordinates'][0]
            return {tuple(sorted((tuple(p),tuple(q)))) for p,q in zip(r,r[1:]) if p!=q}
        check={tuple(sorted((x['properties']['kod'],y['properties']['kod'])))
               for x,y in combinations(self.poly,2) if sides(x)&sides(y)}
        self.assertEqual(len(check),8)
        self.assertEqual(check,{(q['a'],q['b']) for q in self.pairs})

    def test_difference(self):
        self.assertAlmostEqual(self.pairs[0]['fark_pp'],85.69752288,places=6)
        self.assertEqual((self.pairs[0]['a'],self.pairs[0]['b']),('ESK','YEN'))

    def test_threshold(self):
        self.assertEqual([sum(q['fark_pp']>=x for q in self.pairs) for x in (0,30,40,45,50,90)],[8,4,3,2,1,0])

    def test_sql(self):
        db=sqlite3.connect((a.OUT/'tarim.sqlite').as_uri()+'?mode=ro',uri=True)
        self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
        rows=db.execute((a.ROOT/'sorgu.sql').read_text(encoding='utf8')).fetchall()
        self.assertEqual([r[2] for r in rows],[85.7,48.35,40.08])
        db.close()
