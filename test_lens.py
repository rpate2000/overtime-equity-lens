from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
import numpy as np
from lens import generate, summarize, chart, gap

class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m, cls.full = generate(53,104,None)
    def test_full_fact_audit(self):
        self.assertEqual(self.full,[6240000,9522400,4047697])
        self.assertTrue((self.m[:,:,1] <= self.m[:,:,0]).all())
    def test_toy_shifts(self):
        m=np.array([[[20,20],[40,20],[40,0]],[[40,40],[20,10],[20,0]]])
        s=summarize(m,1)
        # Both groups have identical within-shift rates. Mix alone creates gap.
        self.assertAlmostEqual(gap(s['raw']),22.5)
        self.assertAlmostEqual(gap(s['standardized']),0)
        self.assertAlmostEqual(gap(s['scenario']),0)
        self.assertEqual(s['reallocated_hours'],0)
    def test_baseline_and_policy(self):
        s=summarize(self.m,.50)
        self.assertAlmostEqual(gap(s['raw']),2.856293,places=4)
        self.assertAlmostEqual(gap(s['standardized']),9.901859,places=4)
        self.assertAlmostEqual(gap(s['scenario']),gap(s['standardized'])/2)
        self.assertAlmostEqual(gap(summarize(self.m,1)['scenario']),0)
    def test_scope_reverses_sign(self):
        m, full = generate(1,52,2)
        s=summarize(m,0)
        self.assertEqual(full,self.full)
        self.assertLess(gap(s['raw']),0)
        self.assertGreater(gap(s['standardized']),0)
    def test_svg_values_match(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'chart.svg'; s=summarize(self.m,.5)
            chart(p,s,53,104,.5)
            root=ET.parse(p).getroot()
            text=' '.join(root.itertext())
            self.assertIn(f'{gap(s["standardized"]):+.2f} pp',text)
            self.assertIn(f'{gap(s["scenario"]):+.2f} pp',text)
            self.assertIn('Weeks 53–104',text)

if __name__=='__main__':
    unittest.main()
