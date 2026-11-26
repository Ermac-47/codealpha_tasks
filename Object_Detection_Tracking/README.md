# Orbit - Python Object Detection & Tracking

A native Python desktop application for **CodeAlpha Task 4**. OpenCV reads webcam/video frames, pretrained YOLO11 Nano detects objects, and ByteTrack associates detections across frames. CustomTkinter displays the results in a dark dashboard with live metrics and source controls.

**No Flask, HTML, JavaScript, browser, or web server is required.**

[Back to repository overview](../README.md)

## Features

- Webcam input (camera indices 0-9) and local video file selection.
- Pretrained YOLO11n detection across 80 COCO object classes.
- Bounding boxes, labels, confidence scores, and persistent tracking IDs.
- ByteTrack multi-object tracking with optional motion trails.
- Confidence control, people/vehicles/animals filters, and 320/640 inference resolution.
- Live preview, processed FPS, inference latency, active tracks, unique IDs, elapsed time, and file progress.
- Scrollable settings and tracked-object panel in a resizable desktop window.
- Start/stop controls and camera release on worker shutdown.
- CSV session export through a native save dialog.
- Background inference keeps UI operations on the main thread; only the latest image is retained.
- Source videos are opened directly, never uploaded, overwritten, or deleted by the app.

## Requirements

- Python 3.10 or later with Tk support and a graphical desktop.
- A webcam or a supported local video (MP4, AVI, MOV, MKV, WebM, M4V; codec support varies).
- Internet for dependency installation and the first YOLO weight download.
- CPU inference works; a compatible GPU is optional.

## Setup and run (Windows PowerShell)

From the repository root:

```powershell
cd Object_Detection_Tracking
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

After setup, use only the final command from this folder. A desktop window opens directly. On macOS/Linux, use `python3 -m venv .venv` and `.venv/bin/python` instead; Linux may require your distribution's `python3-tk` package.

YOLO weights download to `models/yolo11n.pt` on the first tracking session. You can place the official weights there manually for offline use. Once dependencies and weights are available, inference runs locally without an API key. NumPy and OpenCV versions are constrained for compatibility with older PyTorch installations.

## Use Orbit

1. Select **Webcam** and a camera index, or **Video file** and **Choose video file**.
2. Set confidence, object filter, inference resolution, and motion trails.
3. Click **Start tracking**. Initial model loading can take longer than subsequent frame processing.
4. Watch annotated frames and statistics. Objects waiting for a tracker ID are labeled `pending`.
5. Click **Stop session** before changing settings or switching sources. Video files stop at their end.
6. Click **Export session CSV** to choose where to save your report. A new session resets IDs and report data.
7. Close the window to exit. The app requests worker shutdown and briefly waits for resource release. If a native operation remains blocked, process exit releases the camera; stopping may wait for an in-progress model download or inference call.

## Processing behavior and limitations

OpenCV frames pass to `YOLO.track(..., persist=True, tracker='bytetrack.yaml')`. The worker draws boxes, labels, IDs, and up to 32 trail points per track, converts the image to RGB, and publishes it to the UI. Each session creates a fresh model/tracker so IDs cannot carry over between different sources.

Video processing is paced to the source FPS and slows down if inference takes longer. Frames are not intentionally skipped before tracking, though the UI may display only the latest processed frame. **Real-time speed depends on hardware.** Choose 320 px for faster CPU processing. Audio from video files is not played.

ByteTrack serves the same tracking purpose as SORT/Deep SORT; this project uses ByteTrack specifically. IDs can change after occlusion or missed detections. Unique IDs count assigned track IDs, not guaranteed unique real-world objects. YOLO detects its trained COCO classes, not every possible object.

## CSV columns

| Column | Meaning |
| --- | --- |
| `id` | Track identifier for this session. |
| `label` | Class recorded when the track first appeared. |
| `first_frame` / `last_frame` | First/latest frame containing the track. |
| `observations` | Number of frames where the ID was observed. |
| `max_confidence` | Highest confidence for the ID, from 0 to 1. |

## Tests

Run offline unit tests without opening a window or accessing a camera:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

These cover settings validation, local-file validation, CSV aggregation, snapshot isolation, session concurrency, stop/reset, and idle behavior.

Optional real-model verification creates a short moving clip from Ultralytics' bundled bus sample and checks detection, persistent IDs, RGB preview output, and source preservation:

```powershell
.\.venv\Scripts\python.exe tests/smoke_video.py
```

The smoke test may download model weights. It never opens your webcam.

Verified during this rebuild: all 8 unit tests passed, the real-model test processed 12 frames with 4 persistent track IDs, and the desktop window launched and was visually inspected. Physical webcam capture and interactive CSV saving were not tested.

## Troubleshooting

| Problem | Solution |
| --- | --- |
| Missing module | Install requirements with the same virtual-environment Python used to launch the app. |
| No desktop window | Ensure Tk and a graphical desktop are available. |
| Webcam cannot open | Close other camera apps, check OS camera permissions, and try another index. |
| Video cannot decode | Try an H.264 MP4 or another supported codec. |
| Model download fails | Check connectivity or place official weights in `models/yolo11n.pt`. |
| Slow preview | Select 320 px or configure a compatible PyTorch GPU installation. |
| Missing objects | Lower confidence and select All objects; check that subjects belong to COCO classes. |
| Export fails | Choose a writable directory and close the CSV in other applications. |

## Files

```text
app.py                  CustomTkinter interface, preview, and native dialogs
tracking.py             OpenCV / YOLO / ByteTrack worker and report aggregation
requirements.txt        Python dependencies
tests/test_tracking.py  Offline unit tests
tests/smoke_video.py    Optional real-model verification
models/                 Downloaded weights (ignored by Git)
.runtime/               Local Ultralytics settings (ignored by Git)
```

Video and tracking state remain local. CSV files are saved only when requested. Model downloads and library settings use Ultralytics' normal behavior. Review the [Ultralytics license](https://www.ultralytics.com/license) before commercial distribution.

References: [CustomTkinter](https://customtkinter.tomschimansky.com/), [Ultralytics tracking](https://docs.ultralytics.com/modes/track/), [OpenCV VideoCapture](https://docs.opencv.org/4.x/d8/dfe/classcv_1_1VideoCapture.html).
