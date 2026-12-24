"""Check the amplitude toolkit independently of optics and the desktop."""

import math
import unittest

from slit.waves import Amplitude, fresnel_profile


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


class DiffractionTests(unittest.TestCase):
    """Check aperture integration without the experiment or interface layers."""

    def test_fraunhofer_limit(self):
        """Recover the cosine fringe and sinc envelope as curvature tends to zero."""
        wavelength, screen = 0.0005, 1e9
        step = wavelength * screen / 0.2
        profile = fresnel_profile(wavelength, 0.2, 0.1, 1e9, screen, step, 2)
        self.assertAlmostEqual(profile[2], 1)
        self.assertAlmostEqual(profile[3], 4 / math.pi**2, places=7)
        self.assertAlmostEqual(profile[4], 0)

    def test_independent_midpoint_integral(self):
        """Sum both openings explicitly using 4096 midpoints per aperture in SI units."""
        for nm, sep, width, source, screen in ((520, 260, 65, 100, 150),
                                               (400, 500, 150, 10, 50)):
            profile = fresnel_profile(nm * 1e-6, sep / 1000, width / 1000,
                                      source * 10, screen * 10, 0.025, 400)
            for index in (0, 60, 120, 400):
                x = index * 0.000025
                real = imag = 0
                count = 4096
                for sign in (-1, 1):
                    for i in range(count):
                        u = (sign * sep / 2 + width * ((i + 0.5) / count - 0.5)) * 1e-6
                        excess = u**2 / (2 * source / 100) + (u - x)**2 / (2 * screen / 100)
                        phase = math.tau * excess / (nm * 1e-9)
                        real += math.cos(phase)
                        imag += math.sin(phase)
                reference = (real**2 + imag**2) / (2 * count)**2
                self.assertAlmostEqual(profile[400 + index], reference, delta=2e-6)

    def test_invalid_quadrature_inputs(self):
        """Reject invalid length arguments, overlapping apertures and sample radii."""
        for value in (0, -1, math.nan, math.inf, 0.2, 0.3):
            with self.assertRaises(ValueError):
                fresnel_profile(0.0005, 0.2, value, 100, 500, 0.025, 1)
        for radius in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                fresnel_profile(0.0005, 0.2, 0.1, 100, 500, 0.025, radius)

    def test_single_slit_far_field_zeros(self):
        """Check the first two diffraction zeros and the quarter-scale peak."""
        wavelength, screen = 0.00052, 1e9
        for width in (0.05, 0.065, 0.13):
            step = wavelength * screen / (2 * width)
            p = fresnel_profile(wavelength, 0.26, width, 1e9, screen, step, 4,
                                upper_only=True)
            self.assertAlmostEqual(p[4], 0.25)
            self.assertAlmostEqual(p[5], 1 / math.pi**2)
            for i in (0, 2, 6, 8):
                self.assertAlmostEqual(p[i], 0)

    def test_single_slit_with_curved_incident_wave(self):
        """Compare a displaced opening to direct midpoint integration in SI units."""
        profile = fresnel_profile(0.00052, 0.26, 0.065, 1000, 1500, 0.025, 400,
                                  upper_only=True)
        for offset in (-400, -60, 0, 60, 400):
            x = offset * 25e-6
            count = 4096
            real = imag = 0.0
            for i in range(count):
                u = 130e-6 + 65e-6 * ((i + 0.5) / count - 0.5)
                phase = math.pi / 520e-9 * (u**2 + (u - x)**2 / 1.5)
                real += math.cos(phase)
                imag += math.sin(phase)
            self.assertAlmostEqual(profile[400 + offset],
                                   (real**2 + imag**2) / (2 * count)**2, places=7)

    def test_invalid_aperture_choice(self):
        """Reject ambiguous numeric flags for single-aperture integration."""
        with self.assertRaises(ValueError):
            fresnel_profile(0.00052, 0.26, 0.065, 1000, 1500, 0.025, 2, upper_only=1)
