import unittest
from unittest.mock import patch
from xtrust.application.multioutput_gateway import csv_records, assess_holdout, run_approved_csv

class CsvAudit(unittest.TestCase):
    def test_csv_gateway(self):
        rows = [[i, i*i, i%3] for i in range(40)]
        cols = ['x','y','z']; f=['x']; t=['y','z']
        report = assess_holdout(csv_records(rows,cols,f,t),f,t)
        with patch('xtrust.application.multioutput_gateway.run_numeric_holdout', return_value={}) as fit:
            with self.assertRaises(ValueError):
                run_approved_csv(rows,cols,f,t,'multioutput_regression','ridge',[], '', '')
            fit.assert_not_called()
            result=run_approved_csv(rows,cols,f,t,'multioutput_regression','ridge',[],report['assessment_id'],'reviewed')
            self.assertEqual(result['audit']['assessment_id'],report['assessment_id'])
            fit.assert_called_once()
            rows[0][0]=1000
            with self.assertRaises(ValueError):
                run_approved_csv(rows,cols,f,t,'multioutput_regression','ridge',[],report['assessment_id'],'reviewed')
            self.assertEqual(fit.call_count,1)
    def test_bad_schema(self):
        with self.assertRaises(ValueError): csv_records([[1]],['x','y'],['x'],['y'])
