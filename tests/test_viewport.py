"""Verify sizing and input coordinates independently of the Tk event loop."""

import unittest

from slit.viewport import Viewport


class ViewportTests(unittest.TestCase):
    """Cover native, fractional and doubled display scales."""

    def test_fit(self):
        """Keep the original proportions and distribute remaining space evenly."""
        for size, expected in (
            ((920, 426), Viewport(920, 426, 0, 0)),
            ((720, 400), Viewport(720, 333, 0, 33)),
            ((1380, 701), Viewport(1380, 639, 0, 31)),
            ((2101, 852), Viewport(1840, 852, 130, 0)),
            ((1, 1), Viewport(1, 1, 0, 0)),
        ):
            with self.subTest(canvas=size):
                self.assertEqual(Viewport.fit(*size), expected)

    def test_invalid_canvas(self):
        """Reject empty and negative dimensions before computing a scale."""
        for size in ((0, 100), (100, 0), (-1, 10), (99, -10)):
            with self.assertRaises(ValueError):
                Viewport.fit(*size)

    def test_inverse_mapping(self):
        """Map both pixels of a doubled sample and account for margins and drags."""
        wide = Viewport.fit(2040, 852)
        self.assertEqual(wide.frame_point(1140, 362), (520, 181))
        self.assertEqual(wide.frame_point(1141, 363), (520, 181))
        self.assertLess(wide.frame_point(0, 0)[0], 0)
        tall = Viewport.fit(1380, 701)
        self.assertEqual(tall.frame_point(780, 303), (520, 181))
        self.assertGreater(tall.frame_point(0, 701)[1], 425)
