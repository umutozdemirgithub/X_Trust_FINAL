import unittest
import json
from xtrust.application.workflow import Workflow
from xtrust.application.data_roles import DataRoleRegistry
from xtrust.application.pipeline_registry import PipelineRegistry
from xtrust.application.locked_protocol import ProtocolRegistry
from xtrust.application.workflow_audit_gate import WorkflowAuditGate
from xtrust.application.workflow_navigation import inspect_readiness
from xtrust.domain.locked_protocol import LockedProtocol
from xtrust.science.preprocessing import prepare
from xtrust.science.validation import plan_validation
from xtrust.science.leakage_audit import audit_leakage


class AuditGateTests(unittest.TestCase):
    def setup_context(self, *, copy=False, excluded=False):
        dataset="c"*64
        records=[(str(i),str((i*13)%17),str((i*13)%17 if copy else i % 4)) for i in range(1,121)]
        cols=["x","y","proxy"]
        w=Workflow(); roles=DataRoleRegistry(w); pipes=PipelineRegistry(); protocols=ProtocolRegistry(w)
        roles.publish_draft(dataset,cols,1,[0] if excluded else [0,2])
        p=prepare(records,cols,dataset,1,-1,"random",60,20,42,False,[],excluded_features=[2] if excluded else [])
        p.manifest["role_identity"]=w.role_identity
        w.start("prep");w.complete("prep")
        split=LockedProtocol.from_prepared(p)
        pipes.publish(dataset,w.role_identity,split.split_id,p.manifest["pipeline_spec"]);pipes.approve(p,roles.current)
        plan=plan_validation(records,p,"kfold",3,42,-1,0)
        plan["split_id"]=split.split_id
        protocol=split.with_validation(plan)
        w.start("validation");w.complete("validation")
        protocols.stage(protocol);protocols.approve(protocol.validation_id)
        self.ctx=(records,p,w,roles,pipes,protocols,dataset)
        return self.ctx

    def ready(self,gate):
        r,p,w,roles,pipes,protocols,dataset=self.ctx
        states=inspect_readiness(w,roles,pipes,protocols,dataset_id=dataset,prepared=p,records=r,audit_gate=gate)
        return states[-1]

    def test_real_warning_approval_and_navigation(self):
        self.setup_context();g=WorkflowAuditGate()
        a=g.assess(*self.ctx)
        self.assertEqual(a["blockers"],0)
        self.assertGreater(a["warnings"],0)
        self.assertEqual(self.ready(g).status,"BLOCKED")
        with self.assertRaisesRegex(ValueError,"reason"):
            g.approve(*self.ctx,expected_id=a["assessment_id"])
        approved=g.approve(*self.ctx,expected_id=a["assessment_id"],reason="Predictor is physical measurement; reviewed")
        self.assertEqual(g.require(*self.ctx),approved)
        self.assertEqual(self.ready(g).status,"READY")
        self.assertEqual(approved.receipt["acknowledged_warning_count"],a["warnings"])
        self.assertNotIn("records",approved.receipt)

    def test_exact_target_copy_cannot_be_overridden(self):
        self.setup_context(copy=True);g=WorkflowAuditGate();a=g.assess(*self.ctx)
        self.assertGreater(a["blockers"],0)
        self.assertIn("exact_target_copy",{x["code"] for x in a["issues"]})
        with self.assertRaisesRegex(ValueError,"non-overridable"):
            g.approve(*self.ctx,expected_id=a["assessment_id"],reason="ignore")
        self.assertEqual(self.ready(g).status,"BLOCKED")

    def test_excluded_proxy_not_flagged(self):
        self.setup_context(copy=True,excluded=True)
        r,p,_,_,_,protocols,dataset=self.ctx
        report=audit_leakage(r,p,protocols.require(dataset,p.manifest["role_identity"]))
        self.assertNotIn("exact_target_copy",{x["kind"] for x in report["issues"]})
        self.assertFalse(report["blocked"])

    def test_edit_revert_invalidates_approval(self):
        self.setup_context();g=WorkflowAuditGate();a=g.assess(*self.ctx)
        g.approve(*self.ctx,expected_id=a["assessment_id"],reason="Reviewed")
        w=self.ctx[2];w.update("prep","changed");w.update("prep","original")
        with self.assertRaises(ValueError):g.require(*self.ctx)
        self.assertEqual(self.ready(g).status,"BLOCKED")

    def test_reapproval_same_protocol_revision_invalidates(self):
        self.setup_context();g=WorkflowAuditGate();a=g.assess(*self.ctx)
        g.approve(*self.ctx,expected_id=a["assessment_id"],reason="Reviewed")
        _,p,w,roles,pipes,protocols,dataset=self.ctx
        protocol=protocols.require(dataset,roles.current.identity)
        w.start("validation");w.complete("validation");protocols.stage(protocol);protocols.approve(protocol.validation_id)
        with self.assertRaises(ValueError):g.require(*self.ctx)

    def special_context(self, temporal=False):
        dataset="f"*64
        if temporal:
            from datetime import datetime,timedelta
            rows=[(str(i),str(i%7),(datetime(2025,1,1)+timedelta(days=i)).isoformat()) for i in range(90)]
            cols=["x","y","time"]
        else:
            rows=[(str(i),str(i%7),str(i//3)) for i in range(90)]
            cols=["x","y","group"]
        w=Workflow(); roles=DataRoleRegistry(w); pipes=PipelineRegistry(); protocols=ProtocolRegistry(w)
        roles.publish_draft(dataset,cols,1,[0],timestamp=2 if temporal else -1,group=-1 if temporal else 2)
        p=prepare(rows,cols,dataset,1,-1 if temporal else 2,"chronological" if temporal else "random",60,20,42,False,[],timestamp=2 if temporal else -1)
        p.manifest["role_identity"]=w.role_identity
        w.start("prep");w.complete("prep")
        split=LockedProtocol.from_prepared(p)
        pipes.publish(dataset,w.role_identity,split.split_id,[]);pipes.approve(p,roles.current)
        plan=plan_validation(rows,p,"walk" if temporal else "group",3,42,2 if temporal else -1,2 if temporal else 0)
        plan["split_id"]=split.split_id
        # Construct a structurally valid but scientifically invalid CV artifact.
        if temporal:
            train=[i for i,_ in p.partitions["train"]]
            plan["folds"][0]["train_ids"]=[train[-1]]
            plan["folds"][0]["validation_ids"]=[train[0]]
        else:
            train=[i for i,_ in p.partitions["train"]]
            pair=next((a,b) for a in train for b in train if a!=b and rows[a-1][2]==rows[b-1][2])
            plan["folds"][0]["train_ids"]=[pair[0]]
            plan["folds"][0]["validation_ids"]=[pair[1]]
        protocol=split.with_validation(plan)
        protocols.stage(protocol);protocols.approve(protocol.validation_id)
        return rows,p,w,roles,pipes,protocols,dataset

    def test_forged_group_fold_blocks(self):
        gate=WorkflowAuditGate()
        assessment=gate.assess(*self.special_context())
        self.assertIn("fold_group_overlap",{i["code"] for i in assessment["issues"] if i["severity"]=="BLOCKER"})

    def test_forged_temporal_fold_blocks(self):
        gate=WorkflowAuditGate()
        assessment=gate.assess(*self.special_context(temporal=True))
        self.assertIn("fold_temporal_gap_or_overlap",{i["code"] for i in assessment["issues"] if i["severity"]=="BLOCKER"})

    def test_wrong_expected_assessment(self):
        self.setup_context();g=WorkflowAuditGate()
        with self.assertRaisesRegex(ValueError,"changed"):
            g.approve(*self.ctx,expected_id="wrong",reason="Reviewed")

    def test_unapproved_or_mutated_pipeline_never_ready(self):
        self.setup_context();g=WorkflowAuditGate();a=g.assess(*self.ctx)
        g.approve(*self.ctx,expected_id=a["assessment_id"],reason="Reviewed")
        self.ctx[1].manifest["fit_scope"]="unsafe"
        with self.assertRaises(ValueError):g.require(*self.ctx)
        self.assertEqual(self.ready(g).status,"BLOCKED")

if __name__=="__main__":
    unittest.main()
