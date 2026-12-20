import unittest
from xtrust.application.multioutput_audit import assess, require

class MultiAuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(x=i, a=i*i, b=i%2) for i in range(12)]
        self.folds = [dict(train_indices=list(range(8)), evaluation_indices=list(range(8,12)))]
    def audit(self):
        return assess(self.rows,['x'],['a','b'],self.folds)
    def test_clean(self):
        a=self.audit(); self.assertFalse(a['issues']); require(self.rows,['x'],['a','b'],self.folds,a['assessment_id'])
    def test_stale(self):
        a=self.audit(); self.rows[0]['a']=99
        with self.assertRaisesRegex(ValueError,'Stale'): require(self.rows,['x'],['a','b'],self.folds,a['assessment_id'])
    def test_overlap(self):
        self.rows[8]['x']=0; a=self.audit(); self.assertIn('predictor_overlap',[i['code'] for i in a['issues']])
        with self.assertRaisesRegex(ValueError,'blocked'): require(self.rows,['x'],['a','b'],self.folds,a['assessment_id'],'override')
    def test_copy(self):
        for r in self.rows: r['a']=r['x']
        self.assertIn('target_copy',[i['code'] for i in self.audit()['issues']])
    def test_warning(self):
        for r in self.rows: r['a']=2*r['x']
        a=self.audit()
        with self.assertRaisesRegex(ValueError,'acknowledgement'): require(self.rows,['x'],['a','b'],self.folds,a['assessment_id'])
        require(self.rows,['x'],['a','b'],self.folds,a['assessment_id'],'Reviewed')
    def test_invalid(self):
        self.folds[0]['evaluation_indices']=[99]
        with self.assertRaises(ValueError): self.audit()
