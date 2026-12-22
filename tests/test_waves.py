"""Check the amplitude toolkit independently of optics and the desktop."""

import math
import unittest

from slit.waves import Amplitude


class AmplitudeTests(unittest.TestCase):
    """Verify complex amplitude arithmetic and its domain restrictions."""

    def test_components_add_independently(self):
        """Check component addition and the squared magnitude of the sum."""
        self.assertEqual(Amplitude(1, -3) + Amplitude(2, 7), Amplitude(3, 4))
        self.assertEqual(Amplitude(3, 4).intensity(), 25)

    def test_quarter_turn(self):
        """Verify that a quarter turn places a unit wave on the imaginary axis."""
        wave = Amplitude.unit(math.pi / 2)
        self.assertAlmostEqual(wave.real, 0)
        self.assertAlmostEqual(wave.imag, 1)

    def test_relative_phase_changes_intensity(self):
        """Check constructive, quarter-cycle and destructive interference."""
        for phase, expected in ((0, 4), (math.pi / 2, 2), (math.pi, 0)):
            with self.subTest(phase=phase):
                total = Amplitude.unit(0) + Amplitude.unit(phase)
                self.assertAlmostEqual(total.intensity(), expected)

    def test_rejects_nonfinite_components_and_phases(self):
        """Reject infinities and NaN in both amplitude representations."""
        for value in (math.inf, -math.inf, math.nan):
            with self.assertRaises(ValueError):
                Amplitude(value, 0)
            with self.assertRaises(ValueError):
                Amplitude(0, value)
            with self.assertRaises(ValueError):
                Amplitude.unit(value)
