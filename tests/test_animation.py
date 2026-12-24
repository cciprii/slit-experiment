"""Check wave motion and its connection to the stationary detector."""

import unittest
from itertools import product

from slit.animation import (
    BOTTOM, CENTRE, PLATE_X, TOP, bench_positions, plate_geometry, probe_at, render_waves,
)
from slit.detector import intensity_color
from slit.experiment import Experiment


class WavefrontTests(unittest.TestCase):
    """Check time, coordinate mapping and optical settings independently of Tk."""

    def test_forward_motion_and_fixed_screen(self):
        """Check displacement before and after the barrier and steady fringes."""
        setup = Experiment()
        first = render_waves(setup, 0)
        later = render_waves(setup, 0.125)
        source, screen = bench_positions(setup)
        for area in ((source, TOP, PLATE_X, BOTTOM), (PLATE_X, TOP, screen, BOTTOM)):
            self.assertNotEqual(first.crop(area), later.crop(area))
        self.assertEqual(first.crop((screen, 0, *first.size)), later.crop((screen, 0, *later.size)))
        for dx, brighter, dimmer in ((22, first, later), (28, later, first)):
            point = (source + dx, CENTRE)
            self.assertGreater(brighter.getpixel(point)[1], dimmer.getpixel(point)[1])

    def test_probe_mapping(self):
        """Clamp out-of-bounds drags and preserve the signed graph coordinates."""
        for y, sample in ((TOP - 10, 800), (181, 460), (CENTRE, 400), (BOTTOM + 10, 0)):
            self.assertEqual(probe_at(y), sample)

    def test_detector_matches_model_at_slider_limits(self):
        """Match the vertical band colours to the physical profile at all extremes."""
        for values in product((400, 700), (100, 500), (50, 250)):
            setup = Experiment(*values)
            _, screen = bench_positions(setup)
            frame = render_waves(setup, 1)
            profile = setup.profile()
            for y in (TOP, 181, 219, BOTTOM):
                self.assertEqual(frame.getpixel((screen + 45, y)), intensity_color(profile[probe_at(y)]))

    def test_invalid_animation_inputs(self):
        """Reject invalid times and probe coordinates before rendering."""
        for value in (float("inf"), float("nan"), -1, True, "0"):
            with self.assertRaises(ValueError):
                render_waves(Experiment(), value)
        for probe in (-1, 801, None, False):
            with self.assertRaises(ValueError):
                render_waves(Experiment(), 0, probe)

    def test_screen_moves_without_changing_source_span(self):
        """Halving the screen distance must halve only the right-hand span."""
        source, screen = bench_positions(Experiment())
        original = render_waves(Experiment(), 0.125, 460)
        for distance in (50, 75, 150, 250):
            setup = Experiment(distance_cm=distance)
            left, right = bench_positions(setup)
            self.assertEqual(left, source)
            self.assertEqual((right - PLATE_X) * 150, (screen - PLATE_X) * distance)
            frame = render_waves(setup, 0.125, 460)
            left_side = (0, 40, PLATE_X, BOTTOM)
            self.assertEqual(frame.crop(left_side), original.crop(left_side))
            self.assertEqual(frame.getpixel((right, CENTRE)), (152, 173, 192))
            self.assertEqual(frame.getpixel((right + 45, 181)), (255, 202, 112))
            self.assertEqual(frame.getpixel((right, 45)), (238, 245, 250))

    def test_source_motion_and_common_scale(self):
        """Keep the screen fixed and draw equal physical distances at equal lengths."""
        _, screen = bench_positions(Experiment())
        for distance in (10, 50, 100, 150, 250):
            setup = Experiment(source_cm=distance)
            left, right = bench_positions(setup)
            self.assertEqual(right, screen)
            self.assertEqual((PLATE_X - left) * 150, (screen - PLATE_X) * distance)
            frame = render_waves(setup, 0)
            for x in (left, PLATE_X, right):
                self.assertEqual(frame.getpixel((x, 45)), (238, 245, 250))
            self.assertEqual(frame.getpixel((left, CENTRE)), (238, 245, 250))
            self.assertEqual(frame.getpixel((PLATE_X, CENTRE)), (152, 173, 192))

    def test_slit_dimensions(self):
        """Keep transverse slit width and centre spacing independently adjustable."""
        gap, width = plate_geometry(Experiment())
        self.assertGreater(plate_geometry(Experiment(separation_um=500))[0], gap)
        self.assertGreater(plate_geometry(Experiment(slit_width_um=120))[1], width)
        self.assertLess(plate_geometry(Experiment(ideal=True))[1], width)
        narrow_gap, wide_slit = plate_geometry(Experiment(separation_um=100, slit_width_um=99))
        self.assertLess(wide_slit, narrow_gap)

    def test_blocked_openings_stop_transmitted_waves(self):
        """The closed barrier stops transmitted waves while incident waves continue."""
        setup = Experiment(upper_open=False, lower_open=False)
        source, screen = bench_positions(setup)
        first = render_waves(setup, 0)
        later = render_waves(setup, 0.125)
        incoming = (source, TOP, PLATE_X - 7, BOTTOM)
        outgoing = (PLATE_X + 8, TOP, screen - 6, BOTTOM)
        self.assertNotEqual(first.crop(incoming), later.crop(incoming))
        self.assertEqual(len(first.crop(outgoing).getcolors()), 1)
        self.assertEqual(first.crop(outgoing), later.crop(outgoing))
        self.assertEqual(first.getpixel((screen + 40, 100)), intensity_color(0))

    def test_shutter_positions(self):
        """Draw the shutter over exactly the blocked opening in either slit model."""
        for ideal, upper_open in product((True, False), repeat=2):
            setup = Experiment(ideal=ideal, upper_open=upper_open, lower_open=not upper_open)
            gap, _ = plate_geometry(setup)
            frame = render_waves(setup, 0.1)
            shutter = (255, 153, 109)
            self.assertEqual(frame.getpixel((PLATE_X, CENTRE - gap)) == shutter, not upper_open)
            self.assertEqual(frame.getpixel((PLATE_X, CENTRE + gap)) == shutter, upper_open)
