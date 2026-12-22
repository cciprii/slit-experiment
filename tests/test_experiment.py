"""Verify the optical model, parameter bounds and unit conversions."""

import math
import unittest
from itertools import product

from slit.experiment import Experiment


class ExperimentTests(unittest.TestCase):
    """Check the detector profile against known physical predictions."""

    def test_default_maxima_and_minima(self):
        """Verify symmetry, fringe spacing and intensity at known positions."""
        setup = Experiment()
        self.assertAlmostEqual(setup.spacing_mm, 3)
        profile = setup.profile()
        self.assertEqual(len(profile), 801)
        self.assertEqual(profile, profile[::-1])
        for x_mm, intensity in ((0, 1), (0.75, 0.5), (1.5, 0), (3, 1)):
            self.assertAlmostEqual(profile[400 + round(40 * x_mm)], intensity)

    def test_fixed_probe_goes_from_dark_to_bright_when_distance_halves(self):
        """Confirm that halving screen distance moves a peak to the first minimum."""
        sample = 460  # +1.5 mm on the 20 mm detector
        self.assertAlmostEqual(Experiment(distance_cm=150).profile()[sample], 0)
        self.assertAlmostEqual(Experiment(distance_cm=75).profile()[sample], 1)

    def test_scaling_with_each_control(self):
        """Check the effect of each slider on the spacing between bright bands."""
        self.assertAlmostEqual(Experiment(wavelength_nm=650).spacing_mm, 3.75)
        self.assertAlmostEqual(Experiment(separation_um=130).spacing_mm, 6)
        self.assertAlmostEqual(Experiment(distance_cm=75).spacing_mm, 1.5)

    def test_extreme_settings_agree_with_cosine_squared_in_si_units(self):
        """Compare every sample at the slider limits with an independent formula."""
        for nm, um, cm in product((400, 700), (100, 500), (50, 250)):
            with self.subTest(nm=nm, um=um, cm=cm):
                profile = Experiment(nm, um, cm).profile()
                for index, value in enumerate(profile):
                    x = (index - 400) * 0.000025
                    phase = math.pi * um * 1e-6 * x / (nm * 1e-9 * cm * 0.01)
                    self.assertAlmostEqual(value, math.cos(phase) ** 2, places=12)
                    self.assertTrue(0 <= value <= 1)

    def test_invalid_inputs(self):
        """Reject out-of-range values and non-integers for every optical setting."""
        for field, low, high in (("wavelength_nm", 400, 700),
                                 ("separation_um", 100, 500),
                                 ("distance_cm", 50, 250)):
            for bad in (low - 1, high + 1, "500", None, True, low + 0.5,
                        math.inf, math.nan, [], 10**400):
                with self.subTest(field=field, bad=bad):
                    with self.assertRaises(ValueError):
                        Experiment(**{field: bad})
