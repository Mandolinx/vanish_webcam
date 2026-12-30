"""Itachi uses the 3D engine in itachi_cam/ (OpenGL crows), not the old 2D sprites."""

import argparse
import importlib
import io
import sys
import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from local_app import vanish_cam as app
from local_app.itachi_cam.effect import QUALITY, ItachiEffect
from local_app.itachi_cam.renderer import Camera
from local_app.itachi_cam.room_loop import RoomLoop


def vanish_args(**overrides):
    values = dict(camera=2, width=960, height=540, fps=30.0, no_mirror=False, fullscreen=False,
                  gesture_debug=False, static_plate=False, loop_seconds=None,
                  virtual_camera=None, virtual_backend=None, virtual_device=None,
                  mode="itachi", self_test=False)
    values.update(overrides)
    return argparse.Namespace(**values)


class Itachi3DTests(unittest.TestCase):
    def test_engine_uses_this_apps_models(self):
        engine = app.itachi_app()
        tracking = importlib.import_module(engine.__package__ + ".tracking")
        self.assertEqual(tracking.SEGMENTER_MODEL, app.SEGMENTER_MODEL)
        self.assertEqual(tracking.HAND_MODEL, app.HAND_MODEL)
        self.assertEqual(tracking.FACE_MODEL, app.ITACHI_FACE_MODEL)
        self.assertTrue(app.HAND_MODEL.is_file())
        self.assertTrue(app.ITACHI_FACE_MODEL.is_file())

    def test_options_are_mapped_and_default_size_is_720p(self):
        options = app.itachi_args(vanish_args(no_mirror=True, fullscreen=True, gesture_debug=True,
                                              virtual_camera=False, virtual_backend="obs",
                                              virtual_device="OBS Virtual Camera", fps=25.0))
        self.assertEqual((options.width, options.height), (1280, 720))
        self.assertEqual(options.camera, 2)
        self.assertEqual(options.fps, 25.0)
        self.assertTrue(options.no_mirror and options.fullscreen and options.gesture_debug)
        self.assertIs(options.virtual_camera, False)
        self.assertEqual((options.virtual_backend, options.virtual_device), ("obs", "OBS Virtual Camera"))
        self.assertEqual(options.quality, "high")
        custom = app.itachi_args(vanish_args(width=1920, height=1080))
        self.assertEqual((custom.width, custom.height), (1920, 1080))

    def test_static_plate_reaches_the_engine_from_the_command_line(self):
        for extra, expected in (([], False), (["--static-plate"], True)):
            with self.subTest(extra=extra), \
                 patch.object(sys, "argv", ["vanish_cam.py", "--mode", "itachi", *extra]):
                self.assertIs(app.itachi_args(app.parse_args()).static_plate, expected)

    def test_loop_length_reaches_the_engine_and_bad_values_are_usage_errors(self):
        for extra, expected in (([], None), (["--loop-seconds", "0"], 0), (["--loop-seconds", "2,5"], 2.5)):
            with self.subTest(extra=extra), \
                 patch.object(sys, "argv", ["vanish_cam.py", "--mode", "itachi", *extra]):
                self.assertEqual(app.itachi_args(app.parse_args()).loop_seconds, expected)
        for text in ("0.5", "31", "-1", "nan", "abc"):
            with self.subTest(text=text), patch("sys.stderr", io.StringIO()), \
                 patch.object(sys, "argv", ["vanish_cam.py", "--loop-seconds", text]), \
                 self.assertRaises(SystemExit):
                app.parse_args()

    def test_room_loop_repeats_without_a_jump(self):
        room = RoomLoop(3.0)
        for level in range(0, 180, 2):  # 90 frames that brighten steadily: a plain cut would jump by 178
            room.add(np.full((48, 64, 3), level, np.uint8))
        room.finish()
        levels = [float(room.frame_at(i / 30 + 0.001).mean()) for i in range(180)]
        self.assertLess(max(abs(a - b) for a, b in zip(levels, levels[1:])), 15)
        self.assertGreater(max(levels) - min(levels), 100)

    def test_every_crow_leaves_the_picture_without_fading(self):
        width, height = 640, 360
        camera = Camera(width, height)
        mask = np.zeros((height, width), np.float32)
        mask[90:, 220:420] = 1.0
        frame = np.full((height, width, 3), 90, np.uint8)
        for seed in range(5):
            crows = ItachiEffect(MagicMock(camera=camera), frame, mask, QUALITY["high"], seed=seed)
            for end in crows.crow["t0"] + crows.crow["dur"]:
                birds = crows.crows_at(float(end) - 0.001, 1.0)
                self.assertTrue(np.all(birds[:, 25] == 1.0), "a crow is see-through")
            last = [crows._crow_pos(end, np.array([i]))[0]
                    for i, end in enumerate(crows.crow["t0"] + crows.crow["dur"])]
            for (x, y, z), size in zip(last, crows.crow["size"]):
                wing = 0.53 * size  # centre to wing tip
                past_side = abs(x) - camera.tan_x * -z > wing
                past_top_or_bottom = abs(y) - camera.tan_y * -z > wing
                self.assertTrue(past_side or past_top_or_bottom or z > wing, "a crow ends in view")

    def test_run_routes_itachi_to_the_3d_engine_with_the_guard(self):
        guard, modes = MagicMock(), []
        with patch.object(app, "parse_args", return_value=vanish_args()), \
             patch.object(app, "edition_modes", return_value=app.ALL_MODES), \
             patch.object(app, "run_camera") as run_camera, \
             patch.object(app, "download_models") as download, \
             patch.object(app.itachi_app(), "run", return_value=0) as engine_run:
            self.assertEqual(app.run(guard=guard, on_mode=modes.append), 0)
        run_camera.assert_not_called()
        download.assert_called_once_with("itachi")
        engine_run.assert_called_once()
        self.assertIs(engine_run.call_args.kwargs["guard"], guard)
        self.assertEqual(engine_run.call_args.kwargs["window"], app.WINDOW_NAME)
        self.assertEqual(modes, ["itachi"])
        guard.assert_called()

    def test_other_modes_keep_the_classic_loop(self):
        with patch.object(app, "parse_args", return_value=vanish_args(mode="naruto")), \
             patch.object(app, "edition_modes", return_value=app.ALL_MODES), \
             patch.object(app, "run_camera", return_value=0) as run_camera, \
             patch.object(app, "run_itachi") as run_itachi:
            self.assertEqual(app.run(), 0)
        run_camera.assert_called_once()
        run_itachi.assert_not_called()

    def test_old_2d_effect_is_gone(self):
        self.assertFalse((app.APP_DIR / "itachi_effect.py").exists())
        self.assertFalse(hasattr(app, "ItachiCrowEffect"))


if __name__ == "__main__":
    unittest.main()
