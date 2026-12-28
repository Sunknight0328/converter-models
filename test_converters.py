import math
import unittest

from converters import PI, forward, simulate, transfer


class DualActiveBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = simulate()

    def test_transfer_symmetry_and_peak(self):
        self.assertEqual(transfer(0), 0)
        self.assertEqual(transfer(.5), 1)
        self.assertAlmostEqual(transfer(.17), -transfer(-.17))
        with self.assertRaises(ValueError):
            transfer(.51)

    def test_saturation_and_recovery(self):
        controller = PI(1, 1, .5)
        for _ in range(10):
            self.assertEqual(controller.step(2, .01), .5)
        self.assertEqual(controller.integral, 0)
        self.assertEqual(controller.step(.2, .01), .2)
        self.assertAlmostEqual(controller.integral, .002)

    def test_input_changes_on_the_expected_samples(self):
        self.assertEqual(len(self.rows), 9001)
        self.assertEqual((self.rows[2999].load, self.rows[3000].load), (.30, .55))
        self.assertEqual((self.rows[5999].gain, self.rows[6000].gain), (1, .80))
        self.assertAlmostEqual(self.rows[3001].voltage - self.rows[3000].voltage,
                               (self.rows[3000].current - .55 * self.rows[3000].voltage) / 500)

    def test_bounded_commands_and_recovery(self):
        self.assertTrue(all(0 <= s.phase <= .5 and 0 <= s.reference_current <= .85
                            for s in self.rows))
        self.assertLess(min(s.voltage for s in self.rows[3000:6000]), .95)
        for tick in (3000, 6000, 9000):
            self.assertAlmostEqual(self.rows[tick].voltage, 1, delta=.002)
        self.assertGreater(self.rows[-1].phase, self.rows[6000].phase)

    def test_step_refinement(self):
        refined = simulate(1000)
        change = max(abs(a.voltage - b.voltage) for a, b in zip(self.rows, refined[::2]))
        self.assertLess(change, .0003)

    def test_coarse_step_rejected(self):
        with self.assertRaises(ValueError):
            simulate(10)


class TwoSwitchForward(unittest.TestCase):
    def test_balance_across_example_duties(self):
        for duty in (0, .1, .35, .5):
            result = forward(duty, .6)
            self.assertAlmostEqual(result["primary_balance"], 0)
            self.assertAlmostEqual(result["inductor_balance"], 0)
            self.assertAlmostEqual(result["idle_fraction"] + result["reset_fraction"] + duty, 1)
            self.assertAlmostEqual(result["output"], .6 * duty)

    def test_symmetric_reset_boundary(self):
        self.assertEqual(forward(.5, .6)["idle_fraction"], 0)
        with self.assertRaises(ValueError):
            forward(.501, .6)

    def test_invalid_inputs(self):
        for duty, ratio in ((-.1, 1), (.2, 0), (.2, math.inf), (math.nan, .5)):
            with self.assertRaises(ValueError):
                forward(duty, ratio)


if __name__ == "__main__":
    unittest.main()
