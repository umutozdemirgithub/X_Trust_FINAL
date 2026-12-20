import unittest
from unittest.mock import patch
from xtrust.application.multioutput_gateway import assess_holdout, run_approved_holdout

class GatewayTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(x=i, a=i*i, b=i%2) for i in range(40)]
        self.args = (self.rows, ['x'], ['a','b'])
    def run_gate(self, identity, **kwargs):
        return run_approved_holdout(*self.args, 'multioutput_regression', assessment_id=identity, **kwargs)
    def test_real_fit(self):
        a = assess_holdout(*self.args)
        r = self.run_gate(a['assessment_id'])
        self.assertEqual(r['audit']['assessment_id'], a['assessment_id'])
        self.assertEqual(r['validation_rows'], 10)
    @patch('xtrust.application.multioutput_gateway.run_numeric_holdout')
    def test_stale_never_fits(self, fit):
        a = assess_holdout(*self.args)
        self.rows[0]['a'] = 999
        with self.assertRaises(ValueError): self.run_gate(a['assessment_id'])
        fit.assert_not_called()
    @patch('xtrust.application.multioutput_gateway.run_numeric_holdout')
    def test_blocker_never_fits(self, fit):
        for r in self.rows: r['a'] = r['x']
        a = assess_holdout(*self.args)
        with self.assertRaises(ValueError): self.run_gate(a['assessment_id'], reason='override')
        fit.assert_not_called()
    def test_protected_fails_closed(self):
        with self.assertRaises(ValueError): assess_holdout(*self.args, protected_columns=['time'])
