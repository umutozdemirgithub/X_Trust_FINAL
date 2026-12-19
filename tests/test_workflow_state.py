"""Pure state-machine tests, no Qt or model dependencies."""
import unittest

from xtrust.application.workflow import CHANNELS, Workflow


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.w = Workflow()

    def finish(self, channel):
        self.w.start(channel)
        return self.w.complete(channel)

    def test_initial_and_reset(self):
        self.assertEqual(set(self.w.snapshot()), set(CHANNELS))
        self.assertEqual(set(self.w.snapshot().values()), {"NOT_RUN"})
        for name in CHANNELS:
            self.finish(name)
        self.w.reset()
        self.assertEqual(set(self.w.snapshot().values()), {"NOT_RUN"})

    def test_prep_change_invalidates_fitted_only(self):
        for name in CHANNELS:
            self.finish(name)
        self.w.update("prep", "new split")
        for name in ("prep", "model", "comparison", "validation"):
            self.assertEqual(self.w.status(name), "STALE")
        for name in ("cnn", "multi"):
            self.assertTrue(self.w.current(name))

    def test_refit_invalidates_derived_even_same_configuration(self):
        self.finish("prep")
        self.finish("model")
        self.finish("comparison")
        self.finish("validation")
        self.finish("prep")
        self.assertTrue(self.w.current("prep"))
        for name in ("model", "comparison", "validation"):
            self.assertEqual(self.w.status(name), "STALE")

    def test_change_during_run_is_stale_on_completion(self):
        for name in CHANNELS:
            self.w.start(name)
            self.assertEqual(self.w.status(name), "RUNNING")
            self.w.update(name, "changed while running")
            self.w.complete(name)
            self.assertFalse(self.w.current(name))
            self.assertEqual(self.w.status(name), "STALE")

    def test_change_revert_conservative(self):
        self.w.update("cnn", "A")
        self.finish("cnn")
        self.assertFalse(self.w.update("cnn", "A"))
        self.assertTrue(self.w.current("cnn"))
        self.w.update("cnn", "B")
        self.w.update("cnn", "A")
        self.assertEqual(self.w.status("cnn"), "STALE")

    def test_failed_cancelled_never_current(self):
        for name in CHANNELS:
            self.w.start(name)
            self.w.fail(name)
            self.assertEqual(self.w.status(name), "FAILED")
            self.assertFalse(self.w.current(name))
            self.w.start(name)
            self.w.fail(name, cancelled=True)
            self.assertEqual(self.w.status(name), "CANCELLED")
            self.assertFalse(self.w.current(name))

    def test_historical_selection(self):
        old = self.finish("model")
        new = self.finish("model")
        self.assertNotEqual(old, new)
        self.w.select("model", old)
        self.assertEqual(self.w.status("model"), "STALE")
        self.w.select("model", new)
        self.assertTrue(self.w.current("model"))
        self.w.reset()
        self.w.select("model", new)
        self.assertEqual(self.w.status("model"), "STALE")

    def test_reject_invalid_lifecycle(self):
        with self.assertRaises(RuntimeError):
            self.w.complete("model")
        self.w.start("model")
        with self.assertRaises(RuntimeError):
            self.w.start("model")
        with self.assertRaises(RuntimeError):
            self.w.select("model", 0)
        self.w.fail("model")
        self.finish("model")
        self.assertTrue(self.w.current("model"))

    def test_overwritten_result_cleared(self):
        self.finish("comparison")
        self.w.clear("comparison")
        self.assertEqual(self.w.status("comparison"), "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
