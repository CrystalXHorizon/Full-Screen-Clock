import unittest

from lyrics_core import Playback, PlaybackClock, Track, match_track, parse_lrc


class LyricsTests(unittest.TestCase):
    def test_lrc_offsets_repeated_timestamps_and_translation(self):
        lyrics = parse_lrc('[offset:+100]\n[00:01.1][00:03.01]First\n[00:04.005]Last\n[00:05]',
                           '[00:01]Translation')
        self.assertEqual(lyrics.at(999), ('', 'First'))
        self.assertEqual(lyrics.at(1000), ('First', 'Translation'))
        self.assertEqual(lyrics.at(3000), ('First', 'Last'))
        self.assertEqual(lyrics.at(4900), ('', ''))

    def test_seeking_and_pausing_with_late_timeline_updates(self):
        track = Track('cloudmusic.exe', 'Song', 'Singer')
        clock = PlaybackClock()
        clock.update(Playback(track, 10, True, 120, 5, 100))
        self.assertEqual(clock.position(12), 7)
        clock.update(Playback(track, 12, False, 120, 5, 100))
        self.assertEqual(clock.position(15), 7)
        clock.update(Playback(track, 15, False, 120, 70, 101))
        self.assertEqual(clock.position(17), 70)
        clock.update(Playback(track, 17, True, 120, 70, 101))
        self.assertEqual(clock.position(19), 72)

    def test_estimate_calibration_pauses_and_resets_on_track_change(self):
        track = Track('cloudmusic.exe', 'Song', 'Singer')
        clock = PlaybackClock()
        clock.update(Playback(track, 10, True))
        clock.align(30, 12)
        self.assertEqual(clock.position(14), 32)
        clock.update(Playback(track, 14, False))
        self.assertEqual(clock.position(20), 32)
        clock.update(Playback(Track('cloudmusic.exe', 'Other', 'Singer'), 20, True))
        self.assertEqual(clock.position(21), 1)

    def test_matching_rejects_wrong_artist_and_live_variants(self):
        track = Track('cloudmusic.exe', 'Song', 'Singer', 'Album')
        candidates = [(1, 'Song (Live)', {'singer'}, 'Album', 120),
                      (2, 'Song', {'other'}, 'Album', 120),
                      (3, 'Song', {'singer'}, 'Album', 180),
                      (4, 'Song', {'singer'}, 'Album', 120)]
        self.assertEqual(match_track(track, 120, candidates), 4)
        self.assertIsNone(match_track(track, 0, candidates))
