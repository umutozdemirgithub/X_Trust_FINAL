import unittest
from unittest.mock import patch
from test_hf06_k14_audit_gate import AuditGateTests
from xtrust.application.workflow_audit_gate import WorkflowAuditGate
from xtrust.application.training_gateway import run_approved_queue

class TrainingGatewayTests(unittest.TestCase):
    def setUp(self):
        self.ctx = AuditGateTests().setup_context()
        self.gate = WorkflowAuditGate()
    def approve(self):
        a = self.gate.assess(*self.ctx)
        return self.gate.approve(*self.ctx, expected_id=a['assessment_id'], reason='Reviewed').receipt
    @patch('xtrust.application.training_gateway.run_queue')
    def test_missing(self, engine):
        with self.assertRaises(ValueError): run_approved_queue(self.gate,self.ctx,{}, {})
        engine.assert_not_called()
    @patch('xtrust.application.training_gateway.run_queue')
    def test_current(self, engine):
        receipt=self.approve(); engine.return_value={'ok':True}
        self.assertEqual(run_approved_queue(self.gate,self.ctx,receipt,{}),{'ok':True,'scientific_audit_approval':receipt})
        engine.assert_called_once()
    @patch('xtrust.application.training_gateway.run_queue')
    def test_changed_during_fit(self, engine):
        receipt=self.approve()
        def fit(*a,**kw): self.ctx[2].update('prep','changed'); return {}
        engine.side_effect=fit
        with self.assertRaises(ValueError): run_approved_queue(self.gate,self.ctx,receipt,{})
    @patch('xtrust.application.training_gateway.run_queue')
    def test_wrong_receipt(self, engine):
        receipt=self.approve(); receipt['reason']='tampered'
        with self.assertRaises(ValueError): run_approved_queue(self.gate,self.ctx,receipt,{})
        engine.assert_not_called()
