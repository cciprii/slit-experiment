"""Verify the optical model, parameter bounds and unit conversions."""

import math
import unittest
from itertools import product
from unittest.mock import patch

from slit.experiment import Experiment


class ExperimentTests(unittest.TestCase):
    """Check the detector profile against known physical predictions."""

    def test_find_first_minimum(self):
        """Use actual profile minima and ignore single slits or a featureless screen."""
        self.assertEqual(Experiment().first_minimum(), 460)
        self.assertEqual(Experiment(ideal=True, distance_cm=75).first_minimum(), 430)
        self.assertIsNone(Experiment(upper_open=False).first_minimum())
        with patch.object(Experiment, "profile", return_value=(1, 1, 1, 1, 1)):
            self.assertIsNone(Experiment().first_minimum())

    def test_ideal_maxima_and_minima(self):
        """Verify symmetry, fringe spacing and intensity at known positions."""
        setup = Experiment(ideal=True)
        self.assertAlmostEqual(setup.spacing_mm, 3)
        profile = setup.profile()
        self.assertEqual(len(profile), 801)
        self.assertEqual(profile, profile[::-1])
        for x_mm, intensity in ((0, 1), (0.75, 0.5), (1.5, 0), (3, 1)):
            self.assertAlmostEqual(profile[400 + round(40 * x_mm)], intensity)

    def test_fixed_probe_goes_from_dark_to_bright_when_distance_halves(self):
        """Confirm that halving screen distance moves a peak to the first minimum."""
        sample = 460  # +1.5 mm on the 20 mm detector
        self.assertAlmostEqual(Experiment(distance_cm=150, ideal=True).profile()[sample], 0)
        self.assertAlmostEqual(Experiment(distance_cm=75, ideal=True).profile()[sample], 1)

    def test_scaling_with_each_control(self):
        """Check the effect of each slider on the spacing between bright bands."""
        self.assertAlmostEqual(Experiment(wavelength_nm=650).spacing_mm, 3.75)
        self.assertAlmostEqual(Experiment(separation_um=130).spacing_mm, 6)
        self.assertAlmostEqual(Experiment(distance_cm=75).spacing_mm, 1.5)

    def test_extreme_settings_agree_with_cosine_squared_in_si_units(self):
        """Compare every sample at the slider limits with an independent formula."""
        for nm, um, cm in product((400, 700), (100, 500), (50, 250)):
            with self.subTest(nm=nm, um=um, cm=cm):
                profile = Experiment(nm, um, cm, ideal=True).profile()
                for index, value in enumerate(profile):
                    x = (index - 400) * 0.000025
                    phase = math.pi * um * 1e-6 * x / (nm * 1e-9 * cm * 0.01)
                    self.assertAlmostEqual(value, math.cos(phase) ** 2, places=12)
                    self.assertTrue(0 <= value <= 1)

    def test_invalid_inputs(self):
        """Reject out-of-range values and non-integers for every optical setting."""
        for field, low, high in (("wavelength_nm", 400, 700),
                                 ("separation_um", 100, 500),
                                 ("distance_cm", 50, 250),
                                 ("source_cm", 10, 250),
                                 ("slit_width_um", 5, 150)):
            for bad in (low - 1, high + 1, "500", None, True, low + 0.5,
                        math.inf, math.nan, [], 10**400):
                with self.subTest(field=field, bad=bad):
                    with self.assertRaises(ValueError):
                        Experiment(**{field: bad})

    def test_openings_cannot_touch(self):
        """Reject overlap and require a boolean comparison flag."""
        for width in (100, 101):
            with self.assertRaises(ValueError):
                Experiment(separation_um=100, slit_width_um=width)
        with self.assertRaises(ValueError):
            Experiment(ideal=1)

    def test_source_distance_affects_only_finite_openings(self):
        """An axial source adds the same phase to both ideal openings."""
        near = Experiment(source_cm=10)
        far = Experiment(source_cm=250)
        self.assertEqual(near.spacing_mm, far.spacing_mm)
        self.assertLess(near.profile()[400], far.profile()[400] - 0.08)
        self.assertEqual(Experiment(source_cm=10, ideal=True).profile(),
                         Experiment(source_cm=250, ideal=True).profile())

    def test_finite_width_measurements(self):
        """Check the probe experiment and the disappearance of the second order."""
        profile = Experiment().profile()
        self.assertAlmostEqual(profile[520], 0.809, delta=0.001)
        self.assertAlmostEqual(profile[640], 0.405, delta=0.001)
        self.assertLess(Experiment(slit_width_um=130).profile()[640], 0.0001)
        self.assertLess(profile[460], 0.001)
        self.assertGreater(Experiment(distance_cm=75).profile()[460], 0.80)

    def test_finite_limits(self):
        """Verify mirror symmetry, sample count and bounds at the geometric extremes."""
        for nm, sep, screen, source in product((400, 700), (100, 500), (50, 250), (10, 250)):
            for width in (5, min(sep - 1, 150)):
                values = Experiment(nm, sep, screen, source, width).profile()
                self.assertEqual(len(values), 801)
                self.assertEqual(values, values[::-1])
                self.assertTrue(all(0 <= v <= 1 for v in values))

    def test_shutter_validation(self):
        """Require an explicit boolean for each shutter, even in ideal mode."""
        for field in ("upper_open", "lower_open"):
            for value in (1, 0, None, "open", []):
                with self.assertRaises(ValueError):
                    Experiment(**{field: value})

    def test_dark_detector(self):
        """All samples must go dark with both slits shut for either model."""
        for ideal in (True, False):
            setup = Experiment(ideal=ideal, upper_open=False, lower_open=False)
            self.assertEqual(setup.profile(), (0.0,) * 801)

    def test_single_opening_preserves_brightness_scale(self):
        """Compare the centre and the first ideal minimum under all open paths."""
        for ideal in (True, False):
            both = Experiment(ideal=ideal).profile()
            upper = Experiment(ideal=ideal, lower_open=False).profile()
            lower = Experiment(ideal=ideal, upper_open=False).profile()
            self.assertEqual(upper, lower[::-1])
            self.assertAlmostEqual(4 * upper[400], both[400])
            self.assertGreater(upper[460], both[460])
            self.assertGreater(lower[460], both[460])
            if ideal:
                self.assertEqual(upper, (0.25,) * 801)
            else:
                self.assertGreater(upper[460], lower[460])
                self.assertAlmostEqual(upper[460], 0.2422, places=4)
                self.assertAlmostEqual(lower[460], 0.2315, places=4)
