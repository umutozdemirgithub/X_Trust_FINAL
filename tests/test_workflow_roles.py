"""HF05 role draft persistence and leakage constraints."""
import unittest
from xtrust.application.preprocessing import validate_plan

class WorkflowRoleTests(unittest.TestCase):
    def setUp(self):
        self.columns = ["Time", "Site", "Temperature", "Power", "Record"]
        self.plan = dict(schema="xtrust-pipeline-draft-v1", columns=self.columns,
                         target=3, group=1, timestamp=0, identifier_column=4,
                         mode="random", train=70, validation=15, seed=42,
                         dedup=False, steps=[], excluded_features=[0,4])

    def test_non_chronological_timestamp_role_roundtrip(self):
        p = validate_plan(self.plan, self.columns)
        self.assertEqual(p["timestamp"],0)
        self.assertEqual(validate_plan(p,self.columns),p)

    def test_timestamp_cannot_leak_into_predictors(self):
        self.plan["excluded_features"]=[4]
        with self.assertRaisesRegex(ValueError,"Timestamp must not become a predictor"):
            validate_plan(self.plan,self.columns)

    def test_role_conflict_target(self):
        self.plan["timestamp"]=3
        with self.assertRaisesRegex(ValueError,"Invalid timestamp"):
            validate_plan(self.plan,self.columns)

    def test_role_conflict_identifier(self):
        self.plan["timestamp"]=4
        with self.assertRaisesRegex(ValueError,"distinct"):
            validate_plan(self.plan,self.columns)

    def test_chronological_role(self):
        self.plan.update(mode="chronological",excluded_features=[4])
        self.assertEqual(validate_plan(self.plan,self.columns)["timestamp"],0)

    def test_legacy_no_timestamp(self):
        del self.plan["timestamp"]
        p=validate_plan(self.plan,self.columns)
        self.assertNotIn("timestamp",p)

if __name__=="__main__":
    unittest.main()
