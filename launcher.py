"""Start window: choose the effect and the webcam, then run vanish_cam.py."""

from __future__ import annotations

import argparse
import base64
import os
import subprocess
import sys
import threading
from pathlib import Path

import cv2

try:
    from . import vanish_cam
    from .goku_settings import parse_goku_delay
    from .mediapipe_log_filter import CHILD_MARKER, forward_stderr, run_local_filtered
except ImportError:
    import vanish_cam
    from goku_settings import parse_goku_delay
    from mediapipe_log_filter import CHILD_MARKER, forward_stderr, run_local_filtered

APP_DIR = Path(__file__).resolve().parent
ENGINE = APP_DIR / "vanish_cam.py"
PAGE = APP_DIR / "ui" / "dist" / "index.html"
PREVIEW_SIZE = (640, 360)
SKIP_CAMERA_AUTH = "OPENCV_AVFOUNDATION_SKIP_AUTH"


def engine_options(options: object) -> list[str]:
    """Validate the page's choices and turn them into vanish_cam.py options."""
    if not isinstance(options, dict):
        raise ValueError("Invalid options.")
    mode, camera = options.get("mode"), options.get("camera")
    if mode not in vanish_cam.edition_modes():
        raise ValueError("Unknown effect.")
    if type(camera) is not int or not 0 <= camera <= 9:
        raise ValueError("The webcam must be a number from 0 to 9.")
    argv = ["--mode", mode, "--camera", str(camera)]
    if mode == "goku":
        try:
            delay = parse_goku_delay(options["gokuDelay"])
        except (KeyError, AttributeError, ValueError):
            raise ValueError("The hold time must be a number greater than zero.") from None
        argv += ["--goku-delay", str(delay)]
    if mode == "itachi":
        try:
            loop = vanish_cam.loop_length(options["loopSeconds"])
        except (KeyError, AttributeError, argparse.ArgumentTypeError):
            raise ValueError("The room clip must be 0 or from 1 to 30 seconds.") from None
        argv += ["--loop-seconds", str(loop)]
    return argv


class Api:
    """What the page can call. pywebview runs every call on its own thread and
    exposes public attributes to JavaScript, so the state is private."""

    def __init__(self, camera: int, mirror: bool, engine_argv: list[str]) -> None:
        self._camera = camera
        self._mirror = mirror
        self._engine_argv = engine_argv
        self._window = None
        self._lock = threading.Lock()  # guards the three fields below
        self._capture = None
        self._engine = None
        self._closed = False

    def settings(self) -> dict:
        return {"modes": list(vanish_cam.edition_modes()), "camera": self._camera}

    def select_camera(self, index: int) -> bool:
        with self._lock:
            self._release_camera()
            if self._closed or self._engine is not None:
                return False
            try:
                self._capture = vanish_cam.open_camera(index, *PREVIEW_SIZE)
            except RuntimeError:
                return False
            return True

    def frame(self) -> str | None:
        with self._lock:
            if self._capture is None:
                return None
            ok, image = self._capture.read()
        if not ok:
            return None
        if self._mirror:
            image = cv2.flip(image, 1)
        height, width = image.shape[:2]
        scale = min(PREVIEW_SIZE[0] / width, PREVIEW_SIZE[1] / height)
        image = cv2.resize(image, (round(width * scale), round(height * scale)))
        ok, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 75])
        return base64.b64encode(jpeg).decode("ascii") if ok else None

    def start(self, options: dict) -> dict:
        """Run the engine and return when it exits; the window is hidden meanwhile."""
        try:
            chosen = engine_options(options)
        except ValueError as error:
            return {"ok": False, "error": str(error)}
        # The engine skips its own stderr filter: a second process would survive a kill.
        environment = {**os.environ, CHILD_MARKER: "1"}
        environment.pop(SKIP_CAMERA_AUTH, None)
        with self._lock:
            if self._closed or self._engine is not None:
                return {"ok": False, "error": "An effect is already running."}
            self._release_camera()
            engine = self._engine = subprocess.Popen(
                [sys.executable, str(ENGINE), *self._engine_argv, *chosen],
                stderr=subprocess.PIPE, env=environment,
            )
        last_error = "The effect stopped unexpectedly. The terminal has the details."

        def lines():
            nonlocal last_error
            for line in engine.stderr:
                if b"ERROR:" in line:
                    last_error = line.decode("utf-8", errors="replace").strip()
                yield line

        try:
            self._window.hide()
            with engine:
                forward_stderr(lines(), sys.stderr)
        finally:
            with self._lock:
                self._engine = None
            self._window.show()
        ok = engine.returncode in (0, 130)
        return {"ok": ok, "error": "" if ok else last_error}

    def _release_camera(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def _close(self) -> None:
        with self._lock:
            self._closed = True
            self._release_camera()
            if self._engine is not None:
                self._engine.kill()  # pygame makes the engine ignore SIGTERM


def open_launcher(webview, args) -> None:
    # OpenCV can only ask for camera permission on the main thread; macOS then asks by itself.
    os.environ[SKIP_CAMERA_AUTH] = "1"
    camera = max(0, min(9, args.camera or 0))
    api = Api(camera, mirror=not args.no_mirror, engine_argv=sys.argv[1:])
    api._window = webview.create_window(
        "VanishCam", str(PAGE), js_api=api, width=1000, height=680,
        min_size=(860, 600), background_color="#0C0E11", text_select=True,
    )
    # Quitting from the macOS menu ends the process inside start(), so clean up here too.
    api._window.events.closing += api._close
    try:
        webview.start()
    except KeyboardInterrupt:
        pass
    finally:
        api._close()


def main() -> int:
    args = vanish_cam.parse_args()
    if getattr(sys, "frozen", False):
        print("[Vanish Lab] The packaged app uses the basic menus.")
        return vanish_cam.main()
    if args.mode or args.self_test:
        return run_local_filtered(ENGINE, sys.argv[1:])
    try:
        import webview
    except ImportError:
        print("[Vanish Lab] pywebview is not installed: using the basic menus.")
        return run_local_filtered(ENGINE, sys.argv[1:])
    if not PAGE.is_file():
        print(f"[Vanish Lab] {PAGE} is missing: using the basic menus.")
        return run_local_filtered(ENGINE, sys.argv[1:])
    open_launcher(webview, args)
    return 0


if __name__ == "__main__":
    status = main()
    sys.stdout.flush()
    sys.stderr.flush()
    # Closing the window during a call from the page can leave a pywebview thread
    # waiting forever, and a normal exit would wait for it.
    os._exit(status)
