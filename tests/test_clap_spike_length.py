"""Double clap: impulses count, sustained sounds (syllables, hums) do not."""
import unittest

from iris.desktop.clap_listener import DEFAULT_MAX_SPIKE_MS, _max_spike_s
from iris.voice.clap import DoubleClapDetector

BLOCK = 0.04  # standby blocks are 40 ms


def feed(detector, levels, start=10.0):
    """Feed one level per block; return the times at which a double clap fired."""
    fired = []
    for index, level in enumerate(levels):
        now = start + index * BLOCK
        if detector.feed_rms(level, now):
            fired.append(round(now - start, 2))
    return fired


QUIET = [0.0005] * 25
CLAP = [0.2, 0.05, 0.005]           # sharp onset, fast decay (~80 ms)
SYLLABLE = [0.03, 0.035, 0.03, 0.03, 0.028, 0.004]  # ~200 ms at a steady level


class SpikeLengthTests(unittest.TestCase):
    def detector(self):
        return DoubleClapDetector(max_spike_s=0.15)

    def test_two_real_claps_still_wake(self):
        fired = feed(self.detector(), QUIET + CLAP + [0.0005] * 2 + CLAP + QUIET)
        self.assertEqual(len(fired), 1)

    def test_two_syllables_do_not_wake(self):
        self.assertEqual(feed(self.detector(), QUIET + SYLLABLE + [0.0005] + SYLLABLE + QUIET), [])

    def test_a_long_first_sound_cannot_pair_with_a_clap(self):
        self.assertEqual(feed(self.detector(), QUIET + SYLLABLE + [0.0005] + CLAP + QUIET), [])

    def test_long_first_sound_is_counted_as_rejected(self):
        detector = self.detector()
        feed(detector, QUIET + SYLLABLE + QUIET)
        self.assertEqual(detector.rejected_long_spikes, 1)

    def test_off_by_default_keeps_the_original_behaviour(self):
        # The supplied script fires at the second onset, even for sustained sounds.
        self.assertEqual(len(feed(DoubleClapDetector(), QUIET + SYLLABLE + [0.0005] + SYLLABLE + QUIET)), 1)

    def test_environment_setting(self):
        self.assertEqual(_max_spike_s({}), DEFAULT_MAX_SPIKE_MS / 1000)
        self.assertEqual(_max_spike_s({"IRIS_CLAP_MAX_SPIKE_MS": "200"}), 0.2)
        self.assertIsNone(_max_spike_s({"IRIS_CLAP_MAX_SPIKE_MS": "0"}))
        self.assertEqual(_max_spike_s({"IRIS_CLAP_MAX_SPIKE_MS": "lots"}), DEFAULT_MAX_SPIKE_MS / 1000)


if __name__ == "__main__":
    unittest.main()
