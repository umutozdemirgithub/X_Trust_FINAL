import unittest
from types import SimpleNamespace
from xtrust.application.analysis_scope import exploratory_snapshot, split_training_snapshot, training_snapshot
from xtrust.application.dashboard import dashboard, report_text
from xtrust.domain.locked_protocol import LockedProtocol


class ProtectedRows:
    """Fail the test if even one validation/test value is accessed."""
    def __len__(self): return 6
    def __getitem__(self,index):
        if index not in (0,1,2):
            raise AssertionError("Holdout access")
        return (str(index+1),str(index%2))


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.p=SimpleNamespace(manifest={"source_rows":6,"source_columns":["x","y"],"source_sha256":"a"*64},
            partitions={"train":[(1,[]),(2,[]),(3,[])],"validation":[(4,[])],"test":[(5,[]),(6,[])]})
    def test_exploratory_dashboard_before_split(self):
        e,p=exploratory_snapshot([["1","a"],["2","b"],["3","a"]],["x","y"],"a"*64)
        d=dashboard(e,p,0,1)
        self.assertEqual(d["rows"],3)
        self.assertEqual(d["scope"],"exploratory_full_data")
        self.assertIsNone(d["validation_id"])
        self.assertIn("not independent evaluation",report_text(d))
        self.assertIn("bağımsız değerlendirme değildir",report_text(d,True))
    def test_holdout_reservation_disallows_exploration(self):
        with self.assertRaisesRegex(ValueError,"Reserved"):
            exploratory_snapshot(ProtectedRows(),["x","y"],"a"*64,holdout_reserved=True)
    def test_training_preview_only_accesses_train(self):
        e,p=split_training_snapshot(ProtectedRows(),self.p)
        d=dashboard(e,p,0,1)
        self.assertEqual(d["scope"],"train_only_preview")
        self.assertEqual(d["rows"],3)
        self.assertIsNone(d["validation_id"])
        self.assertIn("validation not approved",report_text(d))
        self.assertEqual(d["statistics"]["mean"],2)
    def test_approved_scope_remains_distinct(self):
        s=LockedProtocol.from_prepared(self.p)
        protocol=s.with_validation(dict(source_sha256="a"*64,split_id=s.split_id,outer_holdout_used=False,
                            folds=[dict(train_ids=[1,2],validation_ids=[3])]))
        e,p=training_snapshot(ProtectedRows(),self.p,protocol)
        d=dashboard(e,p,0,1)
        self.assertEqual(d["scope"],"train_only")
        self.assertEqual(d["validation_id"],protocol.validation_id)
        self.assertEqual(d["split_id"],s.split_id)
    def test_overlap_is_rejected_before_reading(self):
        self.p.partitions["test"].append((1,[]))
        with self.assertRaisesRegex(ValueError,"Overlapping"):
            split_training_snapshot(ProtectedRows(),self.p)
    def test_invalid_shape_rejected(self):
        with self.assertRaises(ValueError):
            exploratory_snapshot([["1"]],["x","y"],"a"*64)

if __name__=="__main__":
    unittest.main()
