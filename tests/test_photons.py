"""Verify photon sampling independently of Tk and the image renderer."""

from math import inf, nan, nextafter
from random import getstate
import unittest
from unittest.mock import patch

from slit.experiment import Experiment
from slit.photons import PhotonSampler, cumulative_profile


class PhotonTests(unittest.TestCase):
    """Check normalization, inverse sampling and reproducible detector exposures."""

    def test_normalization(self):
        """Keep the same distribution when brightness changes by a common factor."""
        for scale in (1e-300, 1, 8e307):
            weights = (0, scale, 0, 2 * scale, scale, 0)
            self.assertEqual(cumulative_profile(weights), (0, .25, .25, .75, 1, 1))

    def test_invalid_inputs(self):
        """Reject absent, negative or nonfinite weights and invalid seeds or counts."""
        for weights in ((), (-1, 2), (nan,), (inf,), (False,), ("1",)):
            with self.assertRaises(ValueError):
                PhotonSampler(weights, 0)
        for value in (True, 1.5, None, "42"):
            with self.assertRaises(ValueError):
                PhotonSampler((1,), value)
            with self.assertRaises(ValueError):
                PhotonSampler((1,), 1).expose(value)
        with self.assertRaises(ValueError):
            PhotonSampler((0,), 1).expose(-1)

    def test_zero_weight_bins_and_boundaries(self):
        """Skip leading, internal and trailing zeros, even at exact boundaries."""
        draws = [0, nextafter(.25, 0), .25, nextafter(1, 0)]
        with patch("slit.photons.Random.random", side_effect=draws):
            sampler = PhotonSampler((0, 1, 0, 0, 3, 0), 7)
            self.assertEqual(sampler.expose(4), (1, 1, 4, 4))

    def test_seed_and_batching(self):
        """Reproduce the sequence across pauses without affecting global randomness."""
        original = getstate()
        weights = Experiment().profile()
        sampler = PhotonSampler(weights, 42)
        self.assertEqual(sampler.expose(0), ())
        hits = (sampler.detect(),) + sampler.expose(99)
        self.assertEqual(len(hits), 100)
        self.assertEqual(hits, PhotonSampler(weights, 42).expose(100))
        self.assertNotEqual(hits, PhotonSampler(weights, 43).expose(100))
        self.assertEqual(getstate(), original)

    def test_closed_slits(self):
        """Return no events for a completely blocked detector."""
        setup = Experiment(upper_open=False, lower_open=False)
        sampler = PhotonSampler(setup.profile(), 42)
        self.assertIsNone(sampler.detect())
        self.assertEqual(sampler.expose(10_000), ())

    def test_fixed_probe(self):
        """Recover the dark fringe and see it fill when either slit is blocked."""
        for upper, lower in ((True, True), (True, False), (False, True)):
            setup = Experiment(upper_open=upper, lower_open=lower)
            profile = setup.profile()
            hits = PhotonSampler(profile, 42).expose(10_000)
            self.assertEqual(len(hits), 10_000)
            self.assertTrue(all(0 <= i < len(profile) for i in hits))
            observed = sum(456 <= i <= 464 for i in hits)
            expected = 10_000 * sum(profile[456:465]) / sum(profile)
            self.assertAlmostEqual(observed, expected, delta=5 * expected ** .5)
            if upper and lower:
                self.assertLess(observed, 10)
            else:
                self.assertGreater(observed, 150)
