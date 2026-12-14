import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from morning import check_target, play, playlist


class Tests(unittest.TestCase):
    def test_files(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            with self.assertRaises(ValueError):
                playlist(root)
            (root / "music").mkdir()
            for file in ["music/02.mp3", "music/01.wav", "prayer.mp4", "music/skip.txt"]:
                (root / file).write_bytes(b"sample")
            self.assertEqual([f.name for f in playlist(root)], ["prayer.mp4", "01.wav", "02.mp3"])

    def test_busy(self):
        obs = Mock()
        obs.get_stream_status.return_value.output_active = True
        with self.assertRaises(RuntimeError):
            check_target(obs, "")
        obs.stop_stream.assert_not_called()

    @patch("morning.time.sleep")
    def test_playback(self, sleep):
        for live, error in [(False, False), (True, False), (True, True)]:
            obs = Mock()
            obs.get_stream_status.return_value.output_active = True
            states = ["ERROR"] if error else ["PLAYING", "ENDED"] * 2
            obs.get_media_input_status.side_effect = [
                SimpleNamespace(media_state="OBS_MEDIA_STATE_" + s) for s in states]
            files = [Path("prayer.mp4"), Path("01.mp3")]
            if error:
                with self.assertRaises(RuntimeError):
                    play(obs, files, live)
            else:
                play(obs, files, live)
                self.assertEqual([c.args[1]["local_file"] for c in obs.set_input_settings.call_args_list],
                                 list(map(str, files)))
            self.assertEqual(obs.start_stream.call_count, int(live))
            self.assertEqual(obs.stop_stream.call_count, int(live))
