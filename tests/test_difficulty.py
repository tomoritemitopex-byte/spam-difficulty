"""Property tests: hysteresis, asymmetry, floor, burst immunity."""
from __future__ import annotations

import unittest

from spam_difficulty import DifficultyController, DifficultyError, DifficultyParams

CAP = 1000.0


def controller(**kwargs) -> DifficultyController:
    capacity = kwargs.pop("capacity_motion_us", CAP)
    return DifficultyController(DifficultyParams(capacity_motion_us=capacity, **kwargs))


class TestParams(unittest.TestCase):
    def test_bad_params_refused(self):
        for kwargs in (
            {"capacity_motion_us": 0},
            {"min_floor": 0},
            {"rise_factor": 1.0},
            {"decay_factor": 1.5},
            {"rise_window": 0},
            {"decay_delay": 0},
        ):
            with self.assertRaises(DifficultyError):
                controller(**kwargs)


class TestRise(unittest.TestCase):
    def test_single_spike_changes_nothing(self):
        c = controller()
        base = c.fee_floor
        c.observe_window(CAP * 10, 1)
        self.assertEqual(c.fee_floor, base)

    def test_rises_after_sustained_saturation(self):
        c = controller(rise_window=3)
        base = c.fee_floor
        for w in range(3):
            c.observe_window(CAP * 5, w)
        self.assertEqual(c.fee_floor, base * 2.0)

    def test_run_must_be_consecutive(self):
        c = controller(rise_window=3)
        base = c.fee_floor
        c.observe_window(CAP * 5, 1)
        c.observe_window(CAP * 5, 2)
        c.observe_window(10.0, 3)
        c.observe_window(CAP * 5, 4)
        self.assertEqual(c.fee_floor, base)

    def test_rise_compounds(self):
        c = controller(rise_window=1)
        for w in range(3):
            c.observe_window(CAP * 5, w)
        self.assertEqual(c.fee_floor, 0.001 * 8)


class TestDecay(unittest.TestCase):
    def test_decay_needs_sustained_quiet(self):
        c = controller(rise_window=1, decay_delay=2)
        c.observe_window(CAP * 5, 1)
        high = c.fee_floor
        c.observe_window(10.0, 2)
        self.assertEqual(c.fee_floor, high)
        c.observe_window(10.0, 3)
        self.assertEqual(c.fee_floor, high * 0.5)

    def test_quiet_run_must_be_consecutive(self):
        c = controller(rise_window=1, decay_delay=2)
        c.observe_window(CAP * 5, 1)
        high = c.fee_floor
        c.observe_window(10.0, 2)
        c.observe_window(CAP * 5, 3)
        c.observe_window(10.0, 4)
        self.assertEqual(c.fee_floor, high)

    def test_never_below_floor(self):
        c = controller(rise_window=1)
        for w in range(50):
            c.observe_window(10.0, w)
        self.assertEqual(c.fee_floor, c.params.min_floor)

    def test_asymmetry_rise_fast_decay_slow(self):
        """Rise needs a sustained flood; decay needs sustained quiet longer
        than nothing. The attacker cannot have relief and profit at once."""
        rise = controller(rise_window=3, decay_delay=2)
        base = rise.fee_floor
        for w in range(3):
            rise.observe_window(CAP * 5, w)
        peak = rise.fee_floor
        self.assertEqual(peak, base * 2)
        windows_down = 0
        while rise.fee_floor > base:
            rise.observe_window(10.0, 100 + windows_down)
            windows_down += 1
        self.assertGreaterEqual(windows_down, rise.params.decay_delay + 1)
        self.assertGreaterEqual(windows_down, 3)


class TestAdmission(unittest.TestCase):
    def test_admits_above_floor(self):
        c = controller()
        self.assertTrue(c.admits(c.fee_floor))
        self.assertTrue(c.admits(c.fee_floor * 10))

    def test_rejects_below_floor(self):
        c = controller(rise_window=1)
        c.observe_window(CAP * 5, 1)
        self.assertFalse(c.admits(c.fee_floor * 0.99))

    def test_negative_demand_refused(self):
        c = controller()
        with self.assertRaises(DifficultyError):
            c.observe_window(-1.0, 1)


if __name__ == "__main__":
    unittest.main()
