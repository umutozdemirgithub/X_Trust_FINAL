import unittest
from unittest.mock import patch
from datetime import date, timedelta
from xtrust.application.sequence_audit import assess
from xtrust.application.sequence_gateway import run_approved_sequence

class GatewayTests(unittest.TestCase):
    def fixture(self):
        return ([[str(i), str(i*i), str(date(2020,1,1)+timedelta(days=i)), 'A'] for i in range(120)], ['x','y','time','group'], 'regression', 1, [0], 2, -1, {'length':4,'epochs':1})

    def test_real_training(self):
        args = self.fixture()
        a = assess(*args)
        r = run_approved_sequence(*args, assessment_id=a['assessment_id'])
        self.assertEqual(r['manifest']['scientific_audit']['assessment_id'], a['assessment_id'])
        self.assertTrue(r['folds'])

    @patch('xtrust.application.sequence_gateway.run_csv_sequence')
    def test_stale_never_fits(self, fit):
        args = self.fixture()
        a = assess(*args)
        args[0][0][0] = '999'
        with self.assertRaisesRegex(ValueError,'stale'):
            run_approved_sequence(*args, assessment_id=a['assessment_id'])
        fit.assert_not_called()

    @patch('xtrust.application.sequence_gateway.run_csv_sequence')
    def test_warning_never_fits_without_reason(self, fit):
        args = list(self.fixture()); args[6] = 3
        a = assess(*args)
        with self.assertRaisesRegex(ValueError,'acknowledgement'):
            run_approved_sequence(*args, assessment_id=a['assessment_id'])
        fit.assert_not_called()

    def test_nonfinite(self):
        args = self.fixture(); args[0][0][0] = 'nan'
        with self.assertRaisesRegex(ValueError,'Nonfinite'):
            assess(*args)
