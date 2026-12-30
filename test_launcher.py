import base64
import io
import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import cv2
import numpy as np

from local_app import launcher, vanish_cam

ENGINE = [sys.executable, str(Path(vanish_cam.__file__).resolve())]
NORMAL = {"mode": "normal", "camera": 0, "gokuDelay": "1", "loopSeconds": "5"}


class Closing:
    def __init__(self):
        self.handlers = []

    def __iadd__(self, handler):
        self.handlers.append(handler)
        return self


class Desktop:
    """Fake webcam, window and engine that log what happens to them in order."""

    def __init__(self, stderr=b"", status=0, frame=None):
        self.log = []
        self.commands = []
        self.environments = []
        self.stderr, self.status, self.frame = stderr, status, frame
        self.while_running = lambda: None
        self.page = lambda api: None
        self.closing = Closing()
        self.window_options = None

    # vanish_cam.open_camera
    def open_camera(self, index, width, height):
        if index == 9:
            raise RuntimeError("not available")
        self.log.append(f"open {index}")
        capture = MagicMock()
        capture.read.side_effect = lambda: (self.frame is not None, self.frame)
        capture.release.side_effect = lambda: self.log.append(f"release {index}")
        return capture

    # subprocess.Popen
    def run_engine(self, command, env=None, **_):
        self.log.append("engine")
        self.commands.append(command)
        self.environments.append(env)
        self.while_running()
        engine = MagicMock(stderr=io.BytesIO(self.stderr), returncode=self.status)
        engine.__enter__.return_value = engine
        engine.wait.return_value = self.status
        engine.kill.side_effect = lambda: self.log.append("kill")
        self.engine = engine
        return engine

    # webview
    def create_window(self, title, url, js_api, **options):
        self.api = js_api
        self.window_options = options
        return SimpleNamespace(
            hide=lambda: self.log.append("hide"), show=lambda: self.log.append("show"),
            events=SimpleNamespace(closing=self.closing),
        )

    def start(self):
        self.page(self.api)


class LauncherTestCase(unittest.TestCase):
    def launch(self, desktop, *argv, page=None):
        """Run launcher.py with these options; ``page`` stands for the web page."""
        if page is not None:
            desktop.page = page
        self.terminal = io.TextIOWrapper(io.BytesIO(), write_through=True)
        with patch.object(sys, "argv", ["launcher.py", *argv]), \
             patch.dict(sys.modules, webview=desktop), patch.dict(os.environ), \
             patch.object(launcher, "PAGE", Path(__file__)), \
             patch.object(launcher.vanish_cam, "open_camera", desktop.open_camera), \
             patch.object(launcher.subprocess, "Popen", desktop.run_engine), \
             patch.object(sys, "stderr", self.terminal), patch("builtins.print") as printed:
            self.printed = printed
            return launcher.main()


class OptionsTests(unittest.TestCase):
    def test_choices_become_engine_options(self):
        for changes, expected in (
            ({}, ["--mode", "normal", "--camera", "0"]),
            ({"mode": "naruto", "camera": 9}, ["--mode", "naruto", "--camera", "9"]),
            ({"mode": "goku", "gokuDelay": "0,5"},
             ["--mode", "goku", "--camera", "0", "--goku-delay", "0.5"]),
            ({"mode": "itachi"}, ["--mode", "itachi", "--camera", "0", "--loop-seconds", "5.0"]),
            ({"mode": "itachi", "loopSeconds": "2,5"},
             ["--mode", "itachi", "--camera", "0", "--loop-seconds", "2.5"]),
            ({"mode": "normal", "gokuDelay": "abc"}, ["--mode", "normal", "--camera", "0"]),
        ):
            with self.subTest(changes):
                self.assertEqual(launcher.engine_options({**NORMAL, **changes}), expected)

    def test_invalid_choices_are_rejected(self):
        for options in (
            None, [], {},
            {**NORMAL, "mode": "--help"}, {**NORMAL, "mode": ["normal"]},
            {**NORMAL, "camera": -1}, {**NORMAL, "camera": 10}, {**NORMAL, "camera": "0"},
            {**NORMAL, "camera": True}, {**NORMAL, "camera": 1.5},
            {**NORMAL, "mode": "goku", "gokuDelay": "0"},
            {**NORMAL, "mode": "goku", "gokuDelay": "abc"},
            {**NORMAL, "mode": "goku", "gokuDelay": None},
            {"mode": "goku", "camera": 0},
            {**NORMAL, "mode": "itachi", "loopSeconds": "31"},
            {**NORMAL, "mode": "itachi", "loopSeconds": 5},
        ):
            with self.subTest(options), self.assertRaises(ValueError):
                launcher.engine_options(options)

    def test_modes_missing_from_the_edition_are_rejected(self):
        with patch.object(launcher.vanish_cam, "edition_modes", return_value=("naruto",)):
            with self.assertRaises(ValueError):
                launcher.engine_options(NORMAL)


class PreviewTests(LauncherTestCase):
    def test_one_camera_is_open_at_a_time_and_closed_at_the_end(self):
        desktop = Desktop()

        def page(api):
            self.assertTrue(api.select_camera(0))
            self.assertTrue(api.select_camera(1))
            self.assertFalse(api.select_camera(9))
            self.assertIsNone(api.frame())
            self.assertTrue(api.select_camera(2))

        self.assertEqual(self.launch(desktop, page=page), 0)
        self.assertEqual(desktop.log, ["open 0", "release 0", "open 1", "release 1",
                                       "open 2", "release 2"])

    def preview(self, frame, *argv):
        images = []

        def page(api):
            api.select_camera(0)
            images.append(api.frame())

        self.launch(Desktop(frame=frame), *argv, page=page)
        if images[0] is None:
            return None
        return cv2.imdecode(np.frombuffer(base64.b64decode(images[0]), np.uint8), cv2.IMREAD_COLOR)

    def test_frames_keep_their_proportions(self):
        for width, height, expected in ((1280, 720, (360, 640)), (640, 480, (360, 480)),
                                        (720, 1280, (360, 202))):
            image = self.preview(np.zeros((height, width, 3), np.uint8))
            self.assertEqual(image.shape[:2], expected)

    def test_preview_is_mirrored_unless_no_mirror_is_given(self):
        frame = np.zeros((360, 640, 3), np.uint8)
        frame[:, :320] = 255
        self.assertGreater(self.preview(frame)[180, 600].mean(), 200)
        self.assertLess(self.preview(frame, "--no-mirror")[180, 600].mean(), 50)

    def test_no_signal_gives_no_frame(self):
        self.assertIsNone(self.preview(None))


class StartTests(LauncherTestCase):
    def start(self, desktop, options=NORMAL, *argv):
        results = []

        def page(api):
            api.select_camera(0)
            results.append(api.start(options))
            desktop.log.append("resolved")

        self.launch(desktop, *argv, page=page)
        return results[0]

    def test_camera_is_released_first_and_the_window_comes_back(self):
        desktop = Desktop()
        self.assertEqual(self.start(desktop), {"ok": True, "error": ""})
        self.assertEqual(desktop.log, ["open 0", "release 0", "engine", "hide", "show", "resolved"])

    def test_forwarded_options_come_before_the_choices(self):
        desktop = Desktop()
        self.start(desktop, {**NORMAL, "camera": 1}, "--no-virtual-camera", "--camera", "3")
        self.assertEqual(desktop.commands, [
            [*ENGINE, "--no-virtual-camera", "--camera", "3", "--mode", "normal", "--camera", "1"]])

    def test_invalid_choices_start_nothing_and_keep_the_preview(self):
        desktop = Desktop()
        result = self.start(desktop, {**NORMAL, "camera": 12})
        self.assertFalse(result["ok"])
        self.assertTrue(result["error"])
        self.assertEqual(desktop.log, ["open 0", "resolved", "release 0"])

    def test_last_error_line_is_returned_and_all_output_reaches_the_terminal(self):
        output = b"ERROR: first\nnoise\n[Vanish Lab] ERROR: Webcam 0 not available.\nbye\n"
        self.assertEqual(self.start(Desktop(stderr=output, status=1)),
                         {"ok": False, "error": "[Vanish Lab] ERROR: Webcam 0 not available."})
        self.assertEqual(self.terminal.buffer.getvalue(), output)

    def test_failure_without_an_error_line_still_has_a_message(self):
        result = self.start(Desktop(stderr=b"noise\n", status=-11))
        self.assertFalse(result["ok"])
        self.assertTrue(result["error"])

    def test_ctrl_c_in_the_engine_is_not_a_failure(self):
        self.assertEqual(self.start(Desktop(stderr=b"ERROR: x\n", status=130)),
                         {"ok": True, "error": ""})

    def test_camera_permission_workaround_stays_in_the_launcher(self):
        desktop = Desktop()
        seen = []
        original = desktop.open_camera
        desktop.open_camera = lambda *args: (
            seen.append(os.environ.get("OPENCV_AVFOUNDATION_SKIP_AUTH")), original(*args))[1]
        self.start(desktop)
        self.assertEqual(seen, ["1"])
        self.assertNotIn("OPENCV_AVFOUNDATION_SKIP_AUTH", desktop.environments[0])

    def test_quitting_kills_the_running_engine_and_opens_nothing_else(self):
        desktop = Desktop()

        def quit_while_running():
            desktop.log.append("quit")
            for handler in desktop.closing.handlers:
                handler()

        def page(api):
            api.select_camera(0)
            # The window is hidden while the engine runs, so quit from there.
            hide = api._window.hide
            api._window.hide = lambda: (hide(), quit_while_running())
            api.start(NORMAL)
            self.assertFalse(api.select_camera(0))
            self.assertFalse(api.start(NORMAL)["ok"])

        self.launch(desktop, page=page)
        self.assertEqual(desktop.log, ["open 0", "release 0", "engine", "hide", "quit", "kill", "show"])


class MainTests(LauncherTestCase):
    def test_mode_or_self_test_runs_the_engine_without_a_window(self):
        for argv in (["--mode", "goku", "--fps", "24"], ["--mode=naruto"], ["--self-test"]):
            desktop = Desktop(status=3)
            self.assertEqual(self.launch(desktop, *argv), 3)
            self.assertEqual(desktop.commands, [[*ENGINE, *argv]])
            self.assertIsNone(desktop.window_options)

    def test_bad_options_stop_before_anything_opens(self):
        desktop = Desktop()
        with self.assertRaises(SystemExit) as stopped:
            self.launch(desktop, "--mode", "nope")
        self.assertEqual(stopped.exception.code, 2)
        self.assertEqual((desktop.commands, desktop.window_options), ([], None))

    def test_page_gets_the_modes_and_the_preselected_camera(self):
        for argv, camera in (([], 0), (["--camera", "3"], 3), (["--camera", "40"], 9)):
            settings = []
            self.launch(Desktop(), *argv, page=lambda api: settings.append(api.settings()))
            self.assertEqual(settings, [{"modes": ["normal", "naruto", "particles", "goku", "itachi"],
                                         "camera": camera}])

    def test_page_can_call_only_the_four_functions(self):
        names = []
        self.launch(Desktop(), page=lambda api: names.extend(
            name for name in dir(api) if not name.startswith("_")))
        self.assertEqual(sorted(names), ["frame", "select_camera", "settings", "start"])

    def test_falls_back_to_the_old_menus(self):
        without_pywebview = patch.dict(sys.modules, webview=None)
        without_page = patch.object(launcher, "PAGE", Path("missing") / "index.html")
        for missing in (without_pywebview, without_page):
            desktop = Desktop(status=1)
            original = launcher.vanish_cam.parse_args

            def parse_args():
                missing.start()  # after launch() has installed its fakes
                return original()

            with patch.object(launcher.vanish_cam, "parse_args", parse_args):
                try:
                    status = self.launch(desktop, "--no-virtual-camera")
                finally:
                    missing.stop()
            self.assertEqual(status, 1)
            self.assertEqual(desktop.commands, [[*ENGINE, "--no-virtual-camera"]])
            self.assertIsNone(desktop.window_options)
            self.assertEqual(self.printed.call_count, 1)

    def test_packaged_app_runs_the_engine_in_the_same_process(self):
        desktop = Desktop()
        with patch.object(sys, "frozen", True, create=True), \
             patch.object(launcher.vanish_cam, "edition_modes", return_value=("goku",)), \
             patch.object(launcher.vanish_cam, "main", return_value=4):
            self.assertEqual(self.launch(desktop), 4)
        self.assertEqual((desktop.commands, desktop.window_options), ([], None))


if __name__ == "__main__":
    unittest.main()
