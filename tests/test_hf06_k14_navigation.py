"""Characterization and first navigation projection, no Qt/runtime dependencies."""
import unittest
from types import SimpleNamespace
from xtrust.application.workflow import Workflow
from xtrust.application.data_roles import DataRoleRegistry
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.application.locked_protocol import ProtocolRegistry
from xtrust.application.workflow_navigation import inspect_readiness
from xtrust.application.analysis_scope import training_snapshot
from xtrust.domain.locked_protocol import LockedProtocol


class NavigationTests(unittest.TestCase):
    def setUp(self):
        self.w = Workflow()
        self.roles = DataRoleRegistry(self.w)
        self.pipes = PipelineRegistry()
        self.protocols = ProtocolRegistry(self.w)
        self.dataset = "d" * 64
        self.p = None

    def states(self, busy=False):
        return {x.stage: x for x in inspect_readiness(self.w, self.roles, self.pipes, self.protocols,
                    dataset_id=self.dataset, prepared=self.p, busy=busy)}

    def publish_roles(self):
        self.roles.publish_draft(self.dataset, ["x", "y"], 1, [0])

    def prepared(self):
        self.publish_roles()
        self.p = SimpleNamespace(columns=["x", "y"], manifest=dict(
            source_rows=6, source_columns=["x", "y"], source_sha256=self.dataset,
            role_identity=self.w.role_identity, target="y", split_mode="random",
            pipeline_spec=[], excluded_features=[]),
            partitions={"train":[(1, ["1","0"]),(2,["2","1"]),(3,["3","0"])],
                        "validation":[(4,["4","1"])], "test":[(5,["5","0"]),(6,["6","1"])]})
        self.w.start("prep")
        self.w.complete("prep")

    def pipeline(self):
        self.prepared()
        split = LockedProtocol.from_prepared(self.p)
        self.pipes.publish(self.dataset, self.w.role_identity, split.split_id, [])
        self.pipes.approve(self.p, self.roles.current)
        return split

    def protocol(self):
        split = self.pipeline()
        plan = dict(source_sha256=self.dataset, split_id=split.split_id, outer_holdout_used=False,
                    folds=[dict(train_ids=[1,2], validation_ids=[3])], mode="kfold", seed=1, gap=0)
        protocol = split.with_validation(plan)
        self.protocols.stage(protocol)
        self.protocols.approve(protocol.validation_id)
        return protocol

    def test_empty_dataset_blocks(self):
        self.dataset = None
        self.assertEqual(self.states()["analysis"].reason, "dataset_required")
        self.assertEqual(self.states()["model_selection"].status, "BLOCKED")

    def test_roles_required_and_exploratory_navigation(self):
        self.assertEqual(self.states()["analysis"].reason, "roles_required")
        self.publish_roles()
        s = self.states()
        self.assertEqual(s["data_hub"].status, "COMPLETE")
        self.assertEqual(s["analysis"].status, "READY")
        self.assertEqual(s["model_selection"].status, "BLOCKED")

    def test_busy_does_not_advertise_ready(self):
        self.publish_roles()
        self.assertNotIn("READY", {s.status for s in self.states(True).values()})

    def test_approval_requires_real_current_registries(self):
        self.prepared()
        self.assertEqual(self.states()["model_selection"].reason, "pipeline_approval_required")
        self.pipeline()
        self.assertEqual(self.states()["model_selection"].reason, "protocol_approval_required")
        self.protocol()
        self.assertEqual(self.states()["model_selection"].reason, "audit_gate_pending")

    def test_old_approval_never_reappears_after_edit_revert(self):
        self.protocol()
        self.w.update("prep", "edited")
        self.w.update("prep", "original")
        self.assertEqual(self.states()["preprocessing"].status, "STALE")
        self.assertEqual(self.states()["model_selection"].status, "BLOCKED")
        self.assertIsNone(self.w.protocol_identity)

    def test_role_change_invalidates_model(self):
        self.protocol()
        self.roles.publish_draft(self.dataset, ["x", "y"], 0, [1])
        self.assertEqual(self.states()["preprocessing"].status, "STALE")
        self.assertIsNone(self.w.protocol_identity)

    def test_analysis_train_only_isolation_characterization(self):
        protocol = self.protocol()
        rows = [("1","0"),("2","1"),("3","0"),("HOLDOUT","1"),("SECRET","0"),("SECRET","1")]
        explorer, profile = training_snapshot(rows, self.p, protocol)
        self.assertEqual(len(explorer.records), 3)
        self.assertNotIn("SECRET", str(explorer.records))
        self.assertEqual(profile["scope"], "train_only")
        with self.assertRaises(ValueError):
            training_snapshot(rows, self.p, None)

    def test_tampered_partition_invalidates_projection(self):
        self.protocol()
        self.p.partitions["test"][0] = (1, ["5","0"])
        self.assertEqual(self.states()["model_selection"].status, "BLOCKED")
        self.assertEqual(self.states()["model_selection"].reason, "pipeline_approval_required")


if __name__ == "__main__":
    unittest.main()
