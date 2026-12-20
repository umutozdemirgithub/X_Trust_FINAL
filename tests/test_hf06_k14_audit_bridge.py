"""Audit integration: static coverage and real Qt bridge tests when available."""
import ast
import os
from pathlib import Path
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "src/xtrust/ui/quick.py"


class GateWiringTests(unittest.TestCase):
    def test_tabular_admission_routes_use_gate(self):
        tree = ast.parse(BRIDGE.read_text(encoding="utf-8"))
        methods = {n.name:n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        def calls(method, name):
            return [n.lineno for n in ast.walk(methods[method]) if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute) and n.func.attr == name]
        for method in ("_selection_request", "runSearch", "_training_context", "_make_run"):
            self.assertTrue(calls(method, "_require_workflow_audit"), method)
        for method in ("stageModelSelection", "_run_comparison", "runModel"):
            self.assertTrue(calls(method, "_selection_request"), method)
        for method in ("trainManualReady", "trainSearchWinner", "saveFinalBundle"):
            self.assertTrue(calls(method, "_training_context"), method)
        self.assertLess(calls("runSearch", "_require_workflow_audit")[0], calls("runSearch", "_workflow_start")[0])
        self.assertFalse(calls("predictModelCsv", "_require_workflow_audit"))

    def test_qml_actions_have_approval_gate(self):
        source = (ROOT / "src/xtrust/ui/Studio.qml").read_text(encoding="utf-8")
        for action in ("runSearch", "trainSearchWinner", "trainManualReady", "stageModelCandidates", "runComparison", "runModel"):
            line = next(line for line in source.splitlines() if f'objectName:"{action}"' in line)
            self.assertIn("enabled:win.developmentOpen&&", line)
            if action == "trainManualReady":
                self.assertIn("&&modelPane.manualQueueReady", line)
                ready = next(row for row in source.splitlines() if "property bool manualQueueReady:" in row)
                self.assertIn("lockedCvReady", ready)
                locked = next(row for row in source.splitlines() if "property bool lockedCvReady:" in row)
                self.assertIn("backend.workflowAuditApproved", locked)
            else:
                self.assertIn("&&backend.workflowAuditApproved&&", line)
        self.assertIn('objectName:"workflowAuditApprovalPanel"', source)
        self.assertIn('objectName:"workflowAuditReason"', source)


class QtAuditBridgeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("PySide6 unavailable")
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from xtrust.ui.quick import Bridge
        from test_hf06_k14_audit_gate import AuditGateTests
        self.bridge = Bridge()
        rows, p, w, roles, pipes, protocols, dataset = AuditGateTests().setup_context()
        b = self.bridge
        b.explorer = SimpleNamespace(records=rows)
        b.data = {"sha256":dataset}
        b.prep_result, b.workflow, b.role_registry, b.pipeline_registry, b.protocol_registry = p,w,roles,pipes,protocols

    def tearDown(self):
        self.bridge.timer.stop()
        self.bridge.deleteLater()

    def test_no_approval_blocks_training_and_search_then_stale(self):
        b = self.bridge
        self.assertFalse(b.workflowAuditApproved)
        with self.assertRaisesRegex(ValueError, "Scientific Audit"):
            b._training_context()
        b.runSearch("regression","HPO","grid","RMSE",["ridge"],"{}",4,42,False,0)
        self.assertIn("Scientific Audit", b.searchError)
        self.assertIsNone(b.search_worker)
        a = b.assessWorkflowAudit()
        self.assertEqual(a["blockers"],0)
        self.assertEqual(b.approveWorkflowAudit(a["assessment_id"], "")["status"], "BLOCKED")
        self.assertEqual(b.approveWorkflowAudit(a["assessment_id"], "Reviewed synthetic fixture")["status"], "APPROVED")
        self.assertTrue(b.workflowAuditApproved)
        self.assertEqual(b._training_context()[0],b.prep_result)
        self.assertEqual(b._make_run("model", {})["scientific_audit_approval"]["assessment_id"], a["assessment_id"])
        b.updateWorkflow("prep", "different")
        self.assertFalse(b.workflowAuditApproved)
        with self.assertRaisesRegex(ValueError, "Scientific Audit"):
            b._training_context()
