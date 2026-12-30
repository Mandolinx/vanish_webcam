## ☕ Buy me a coffee

If you like this project and want to support it, you can buy me a coffee through [PayPal](https://paypal.me/nicovic17) or [Revolut](https://revolut.me/nicoauriemma).

# VanishCam — webcam disappearance effects

Video is processed on your computer. It is neither recorded nor sent to a server. The preview window and virtual camera show only the video and effects, without overlaid menus, instructions, or text.

Ready-to-use Windows downloads are available in the [shop](https://nicoaauriemma.vercel.app/shop).

Runs on **Windows** and on **macOS with Apple silicon** (M1 or later). See [macOS](#macos) for the Mac setup.

## Getting started

1. Windows: double-click `START_LOCAL.bat`. macOS: double-click `START_LOCAL.command` (see [macOS](#macos)).
2. In the VanishCam window, choose **Normal Vanish**, **Naruto Vanish**, **Particles**, **Goku**, or **Itachi Uchiha Disappear** with the mouse or keys `1` to `5`.
   Goku shows how long to hold the gesture: the default is 1 second, and any
   number greater than zero works, such as `0.5` or `0,5`. Itachi records the
   empty room for a few seconds and repeats that clip while you are vanished.
3. Check the live preview. If it shows the wrong webcam, change it with **−** and **+**.
   If there is no signal, close other apps that use the webcam and press **Retry camera**.
   Then press **Start** or `Enter`. The window hides while the effect runs and
   comes back when you quit the effect with `Q`.
4. Step out of the camera frame for 4 seconds while the empty background is captured. For Itachi, stay out for the length of the room clip as well.

**Normal Vanish:** Raise your index and middle fingers in a V sign. The dissolve starts as soon as the gesture is recognized and lasts about 3.6 seconds.

**Particles:** Make the same V sign as in Normal Vanish. Your silhouette breaks into small colored fragments that drift sideways as if carried by the wind. The effect lasts about 2.1 seconds. It captures your silhouette once when the effect starts to keep the video smooth.

**Goku:** Set the gesture hold time before you start (default 1 second; decimals such as `0.5` and `0.1` are accepted). Hold your index and middle fingers straight and together against your forehead for the selected duration. Animated vertical comic-style lines run across your silhouette just before you teleport away and linger briefly afterward. To reappear, lower your hand, then repeat the gesture for the same selected duration. The return uses the reverse effect. If you break the pose, the countdown starts over. `assets/teleport.MP3` plays on both disappearance and reappearance. The terminal shows the countdown for each gesture. The `V` and `R` keys are disabled in this mode: the gesture is the only way to disappear and reappear. No text is overlaid on the video.

**Naruto Vanish:** Bring your palms together in front of the webcam, with your fingers side by side rather than interlaced. Keep both hands visible. As soon as the gesture is recognized, you vanish in a cloud of smoke and a wooden log appears, falls, and remains visible until you press `R`. No microphone is needed. Naruto mode uses `hand_landmarker.task` to track both hands. `assets/vanish.MP3` plays through your computer speakers when the disappearance starts, including when triggered with `V`. You can trigger it again after pressing `R`.

**Itachi Uchiha Disappear (3D):** Touch both hands together in front of your chest. The Sharingan appears on your real eyes (tracked with the Face Landmarker) and turns into the Mangekyo, the scene cools with two red Tsukuyomi flashes, an ink front of feather scales spreads over your body and it bursts into a flock of real 3D crows (articulated wings, motion blur) that carry your silhouette away; 3D feathers drift down and the clean room remains. Separate your hands, then join them again to reappear: the crows converge and rebuild your body. About 5 seconds to vanish, a little faster to reappear, with synthesised sound (Sharingan, boom, wingbeats, caws). It is rendered with OpenGL by the engine in `local_app/itachi_cam/` (needs OpenGL 3.3, available on every supported Windows PC and Apple silicon Mac; `moderngl` is installed by the launcher). Keys: `V` vanish, `R` reappear, `SPACE` new background, `F` fullscreen, `H` hide the status line, `M` mute, `Q` quit. Default size 1280x720 (`--width`/`--height` to change it). The launcher window records the empty room for the time you set (5 seconds by default) and repeats that clip while you are vanished; `0` shows a still picture. From the command line, use `--loop-seconds 5`. Without that option the room stays live, which can leave a faint outline of you when the webcam changes its exposure. Put `itachi_cam/assets/disappear.wav` and/or `appear.wav` to replace the sound.

To start a mode without the VanishCam window:

```powershell
local_app\START_LOCAL.bat --mode naruto
local_app\START_LOCAL.bat --mode normal
local_app\START_LOCAL.bat --mode particles
local_app\START_LOCAL.bat --mode goku
local_app\START_LOCAL.bat --mode itachi
```

Without `--camera`, this asks for the webcam in a small preview window. Goku also asks for the hold time, unless you set it in seconds with `--goku-delay`:

```powershell
local_app\START_LOCAL.bat --mode goku --camera 0 --goku-delay 0.5
```

Options given without `--mode` apply to every effect you start from the window.

## Virtual camera and OBS

If [OBS Studio](https://obsproject.com/) is installed, the app automatically tries to open **OBS Virtual Camera**. The terminal shows the device name. Use `START_VIRTUAL.bat` to require a virtual camera. Select **OBS Virtual Camera** in the app that will receive the video. OBS's virtual camera must be stopped while this app is producing its output.

To use the effect in an OBS scene, run `START_OBS.bat`, add a **Window Capture** source, select **Webcam - Preview**, and then start the virtual camera from OBS. Alternatively, use [Unity Capture](https://github.com/schellingb/UnityCapture) as a separate virtual video source:

```powershell
local_app\START_VIRTUAL.bat --virtual-backend unitycapture
```

OBS has only one virtual camera. Do not use it as both an OBS input and output at the same time. See the [pyvirtualcam documentation](https://github.com/letmaik/pyvirtualcam#supported-virtual-cameras).

## macOS

Requirements: a Mac with Apple silicon (M1 or later; MediaPipe is not available for Intel Macs) and
[Python 3.10–3.13 for macOS](https://www.python.org/downloads/macos/). Python 3.14 is not supported yet.

1. Double-click `START_LOCAL.command` in Finder. The first launch creates `.venv-local/` next to the
   script and installs the components, so it needs Internet once.
   - If macOS says the file cannot be opened, Control-click it, choose **Open**, then **Open** again.
   - If it is not executable (for example after downloading a ZIP), run `chmod +x *.command` in this folder.
2. Allow the camera when macOS asks. If you denied it, enable it in **System Settings > Privacy &
   Security > Camera** for Terminal, then start again.
3. Everything else works as on Windows: the VanishCam window, gestures and keys.

From the Terminal you can pass the same options:

```bash
./START_LOCAL.command --mode naruto
./START_LOCAL.command --camera 1 --width 1280 --height 720
```

Virtual camera on Mac: install [OBS Studio](https://obsproject.com/) 30 or later, click **Start Virtual
Camera** once so macOS installs it, then stop it in OBS. The app then sends its video to **OBS Virtual
Camera**. `START_VIRTUAL.command` requires it and `START_OBS.command` starts without it (for an OBS
**Window Capture** of **Webcam - Preview**). Unity Capture exists only on Windows.

## Controls

- `SPACE`: capture a new background.
- `R`: make the person reappear.
- `V`: manually start the selected mode's effect.
- `F`: toggle fullscreen.
- `Q` or `ESC`: quit and release the cameras.

The `V` and `R` keys are disabled in Goku mode.

You can change the camera, resolution, and maximum virtual-output FPS:

```powershell
local_app\START_LOCAL.bat --camera 1 --width 1280 --height 720 --fps 30
```

To troubleshoot gesture recognition without adding text to the video, pass `--gesture-debug`. Diagnostic information appears only in the terminal.

## Editing the launcher UI

The VanishCam window is a React page in `ui/`, shown by `launcher.py` with [pywebview](https://pywebview.flowrl.com/). You need [Node.js](https://nodejs.org/) 22.12 or later only to change it.

```bash
cd ui
npm ci
npm run dev
npm run build
```

`npm run dev` prints an address to open in a normal browser. The page uses a simulated webcam there, so it does not need Python. `npm run build` writes the page that the app loads to `ui/dist`. Commit `ui/dist` with your change, because people who run the app do not have Node.

If the window cannot open because pywebview or `ui/dist` is missing, the app shows its older, simpler menus instead.

## Visual assets

The [wooden log](assets/substitution_log.png) is an original illustration generated with ImageGen using the supplied image as a visual reference. Smoke is drawn in real time by `naruto_effect.py` so it follows the person's position and scales with the video. We also considered a [CC0 smoke sprite sheet](https://opengameart.org/content/smoke-sprite-sheet), but the procedural animation adapts better to dynamic positioning without an additional asset.

Goku mode uses the [MediaPipe BlazeFace short-range model](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/web/vision/README.md) to estimate the forehead position and `hand_landmarker.task` to track the fingers. The teleport's visual trace is drawn in code, without anime frames.

## Copyright

Copyright © 2026 Nicola Auriemma. All rights reserved.

The source code, effects, artwork and sounds in this repository may not be copied,
redistributed, sold or used in other products without written permission from the author.
Third-party components (MediaPipe models, OpenCV, pygame, moderngl and the other
libraries listed in `requirements.txt`) remain under their respective licenses.
