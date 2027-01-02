"""Test live collection independently of the clock, renderer and GUI."""

import unittest
from collections import Counter
from math import inf, nan

from slit.experiment import Experiment
from slit.exposure import Exposure, MAX_RATE, MAX_TARGET
from slit.photons import PhotonSampler


class ExposureTests(unittest.TestCase):
    """Check that the time controls change timing without changing the sample."""

    def test_manual_and_timed_batches(self):
        """Reach an exact custom target across steps, slow frames and rate changes."""
        setup = Experiment()
        run = Exposure(setup, 37, 73)
        self.assertTrue(run.available)
        run.add()
        run.advance(0.25, 1)
        self.assertEqual(len(run.hits), 1)
        run.advance(0.25, 3)
        self.assertEqual(len(run.hits), 2)
        run.advance(0.5, 50)
        self.assertEqual(len(run.hits), 27)
        run.advance(100, MAX_RATE)
        run.add()
        self.assertFalse(run.available)
        expected = PhotonSampler(setup.profile(), 73).expose(37)
        self.assertEqual(tuple(run.hits), expected)
        bins = Counter(expected)
        self.assertEqual(run.counts, [bins[i] for i in range(801)])

    def test_restart_and_finish(self):
        """Replay the same seed from the beginning and compare with instant completion."""
        setup = Experiment(lower_open=False)
        timed, instant = Exposure(setup), Exposure(setup)
        timed.advance(0.125, 1000)
        instant.add(instant.target)
        self.assertEqual(timed.hits, instant.hits[:125])
        timed.add(timed.target)
        self.assertEqual(timed.hits, instant.hits)
        self.assertEqual(sum(timed.counts[456:465]), 217)

    def test_dark_detector(self):
        """Keep both manual and timed counts at zero behind a closed barrier."""
        run = Exposure(Experiment(upper_open=False, lower_open=False), 1)
        self.assertFalse(run.available)
        run.add()
        run.advance(2, 1)
        self.assertEqual(run.hits, [])
        self.assertEqual(sum(run.counts), 0)

    def test_bounds(self):
        """Validate limits before drawing a photon or changing fractional time."""
        setup = Experiment()
        run = Exposure(setup, MAX_TARGET)
        for target in (0, -1, MAX_TARGET + 1, True, 2.5):
            with self.assertRaises(ValueError):
                Exposure(setup, target)
        for rate in (0, -1, MAX_RATE + 1, False, 1.5):
            with self.assertRaises(ValueError):
                run.advance(1, rate)
        for elapsed in (-1, inf, nan, True, "1"):
            with self.assertRaises(ValueError):
                run.advance(elapsed, 1)
        for count in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                run.add(count)
        self.assertEqual(run.hits, [])
        run.advance(1, MAX_RATE)
        self.assertEqual(len(run.hits), MAX_RATE)
