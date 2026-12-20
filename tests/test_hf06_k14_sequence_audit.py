import unittest
from datetime import date,timedelta
from xtrust.application.sequence_audit import assess,require

class SequenceAuditTests(unittest.TestCase):
    def fixture(self):
        rows=[[str(i),str(i*i),str(date(2020,1,1)+timedelta(days=i)), 'A'] for i in range(120)]
        return [rows,['x','y','time','group'],'regression',1,[0],2,-1,{'length':4,'embargo':2}]
    def test_clean(self):
        args=self.fixture(); r=assess(*args)
        self.assertEqual(r['issues'],[])
        self.assertTrue(all(n>0 for n in r['window_counts']))
        self.assertEqual(require(*args,assessment_id=r['assessment_id'])['assessment_id'],r['assessment_id'])
    def test_stale(self):
        args=self.fixture(); r=assess(*args); args[7]['embargo']=3
        with self.assertRaisesRegex(ValueError,'stale'): require(*args,assessment_id=r['assessment_id'])
    def test_group_warning(self):
        args=self.fixture(); args[6]=3; r=assess(*args)
        self.assertIn('shared_series',[i['code'] for i in r['issues']])
        with self.assertRaisesRegex(ValueError,'acknowledgement'): require(*args,assessment_id=r['assessment_id'])
        require(*args,assessment_id=r['assessment_id'],reason='Within-series forecast')
    def test_duplicate_timestamp(self):
        args=self.fixture(); args[0][1][2]=args[0][0][2]
        with self.assertRaises(ValueError): assess(*args)
    def test_insufficient_windows(self):
        args=self.fixture(); args[7]['length']=40
        with self.assertRaises(ValueError): assess(*args)
    def test_lagged_target(self):
        args=self.fixture()
        for row in args[0]: row[0]=row[1]
        self.assertIn('lagged_target_copy',[i['code'] for i in assess(*args)['issues']])
