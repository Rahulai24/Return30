"""Run with .venv/bin/python -m unittest study.test_results -v."""
from collections import Counter
import csv
from itertools import combinations
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pipeline
from mining import apriori, fp_growth


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the existing demonstration run intact.
        with tempfile.TemporaryDirectory() as loc:
            target = Path(loc)
            with patch.object(pipeline, 'STORE',target), patch.object(pipeline,'OUT',target/'test.json'):
                cls.data = pipeline.run()
                cls.saved = json.loads((target/'test.json').read_text(encoding='utf-8'))
        with pipeline.CSV.open(encoding='utf-8') as f:
            cls.rows = list(csv.DictReader(f))

    def test_sample(self):
        self.assertEqual(len(self.rows), 5000)
        self.assertEqual(len({v['patient_nbr'] for v in self.rows}), 4854)
        self.assertEqual(self.data['audit'],{'unknown':2461,'duplicates':0,'fields':14})
        self.assertEqual(Counter(r['readmitted'] for r in self.rows),{'<30':539,'>30':1758,'NO':2703})

    def test_sql_rates(self):
        groups = self.data['slices']
        self.assertEqual([x['early'] for x in groups['All stays']],[262,179,98])
        self.assertEqual(groups['1–3 days'][-1],dict(n=144,band='3+',early=42))
        for key in ('n','early'):
            self.assertEqual(sum(row[key] for d,rows in groups.items() if d!='All stays' for row in rows),
                             sum(row[key] for row in groups['All stays']))

    def test_miners_against_brute_force(self):
        rows = [('a','b','c'),('a','c'),('b','c'),('b','c','d'),('a','b','c')]
        raw = Counter(c for r in rows for k in range(1,4) for c in combinations(r,k))
        expected = {k:v for k,v in raw.items() if v>=2}
        for algorithm in (apriori,fp_growth):
            self.assertEqual(algorithm(rows,2,3),expected)

    def test_strongest_rule(self):
        selected = [v for v in self.rows if int(v['number_inpatient'])>=3 and v['change']=='No']
        early = sum(v['readmitted']=='<30' for v in selected)
        self.assertEqual((early,len(selected)), (51,180))
        self.assertEqual(self.data['mining']['patterns'],644)
        results = self.data['mining']['rules']
        self.assertEqual(len(results),7)
        self.assertAlmostEqual(results[0]['lift'], (51/180)/(539/5000))
        self.assertAlmostEqual(results[0]['support'],51/5000)

    def test_clustering(self):
        groups = self.data['km']['groups']
        self.assertEqual((len(groups),sum(x['n'] for x in groups),sum(x['early'] for x in groups)),(5,5000,539))
        self.assertEqual((groups[-1]['early'],groups[-1]['n']),(88,321))
        self.assertNotIn('readmitted',self.data['km']['features'])

    def test_prediction(self):
        tree=self.data['tree']
        self.assertEqual((tree['train'],tree['test'],tree['overlap'],tree['positive']),(3755,1245,0,125))
        self.assertEqual([(v['tp'],v['fp'],v['tn'],v['fn']) for v in tree['choices']],
                         [(10,26,1094,115),(47,213,907,78)])
        self.assertEqual(round(tree['auc'],3),.595)

    def test_saved_copy(self):
        self.assertEqual(self.data,self.saved)
        self.assertIn('sha256',self.saved)
        self.assertNotIn('patient_nbr',json.dumps(self.saved))

if __name__=='__main__': unittest.main()
