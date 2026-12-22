"""Check wave motion and its connection to the stationary detector."""

import unittest
from itertools import product

from slit.animation import BOTTOM, CENTRE, TOP, probe_at, render_waves
from slit.detector import intensity_color
from slit.experiment import Experiment


class WavefrontTests(unittest.TestCase):
    """Check time, coordinate mapping and optical settings independently of Tk."""

    def test_forward_motion_and_fixed_screen(self):
        """Check displacement before and after the barrier and steady fringes."""
        setup = Experiment()
        first = render_waves(setup, 0)
        later = render_waves(setup, 0.125)
        for area in ((90, TOP, 320, BOTTOM), (340, TOP, 690, BOTTOM)):
            self.assertNotEqual(first.crop(area), later.crop(area))
        self.assertEqual(first.crop((700, 0, 920, 426)), later.crop((700, 0, 920, 426)))
        self.assertGreater(first.getpixel((112, CENTRE))[1], later.getpixel((112, CENTRE))[1])
        self.assertGreater(later.getpixel((118, CENTRE))[1], first.getpixel((118, CENTRE))[1])

    def test_probe_mapping(self):
        """Clamp out-of-bounds drags and preserve the signed graph coordinates."""
        for y, sample in ((TOP - 10, 800), (181, 460), (CENTRE, 400), (BOTTOM + 10, 0)):
            self.assertEqual(probe_at(y), sample)

    def test_detector_matches_model_at_slider_limits(self):
        """Match the vertical band colours to the physical profile at all extremes."""
        for values in product((400, 700), (100, 500), (50, 250)):
            setup = Experiment(*values)
            frame = render_waves(setup, 1)
            profile = setup.profile()
            for y in (TOP, 181, 219, BOTTOM):
                self.assertEqual(frame.getpixel((745, y)), intensity_color(profile[probe_at(y)]))

    def test_invalid_animation_inputs(self):
        """Reject invalid times and probe coordinates before rendering."""
        for value in (float("inf"), float("nan"), -1, True, "0"):
            with self.assertRaises(ValueError):
                render_waves(Experiment(), value)
        for probe in (-1, 801, None, False):
            with self.assertRaises(ValueError):
                render_waves(Experiment(), 0, probe)
