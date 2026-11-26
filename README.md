# CodeAlpha AI Internship Projects

This repository contains two Python desktop applications developed for the **CodeAlpha AI Internship**:

- **Lingua — Language Translation Tool:** translate text across languages, copy results, and listen using installed system voices.
- **Orbit — Object Detection & Tracking:** detect and track objects from a webcam or local video, with labeled bounding boxes and persistent tracking IDs.

Both applications use **CustomTkinter** interfaces and run directly on your desktop. No Node.js, browser, or web server is required.

## Contents

- [Projects](#projects)
- [Features](#features)
- [Repository structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Run Lingua](#run-lingua)
- [Run Orbit](#run-orbit)
- [Testing](#testing)
- [Usage notes](#usage-notes)
- [Troubleshooting](#troubleshooting)

## Projects

| Project | Features | Technologies | Documentation |
| --- | --- | --- | --- |
| **Lingua - Language Translation Tool** | Python desktop translation across 31 languages, copy, offline speech, and language swapping. | Python, CustomTkinter, requests, pyttsx3, MyMemory / Microsoft Translator | [Project README](Language_Translation_Tool/README.md) |
| **Orbit - Object Detection & Tracking (Task 4)** | Desktop webcam/video detection, tracking IDs, boxes, motion trails, statistics, and CSV export. | Python, CustomTkinter, OpenCV, YOLO11n, ByteTrack | [Project README](Object_Detection_Tracking/README.md) |

## Features

### Lingua — Language Translation Tool

- Source and target selection across **31 languages**.
- API translation through **MyMemory**, with optional **Microsoft Translator** configuration.
- Side-by-side input and output, language swapping, clear controls, and sample phrases.
- Copy results to the clipboard and play text with **pyttsx3** system voices.
- Keyboard shortcut, UTF-8 byte counter, progress feedback, and helpful error messages.
- Background requests keep the interface responsive and prevent outdated results from replacing edited text.

### Orbit — Object Detection & Tracking

- **OpenCV** video input from a webcam or local file.
- Pretrained **YOLO11 Nano** detection across **80 COCO classes**.
- **ByteTrack** association across frames, with bounding boxes, labels, confidence scores, and tracking IDs.
- Optional motion trails, confidence adjustment, object filters, and inference-resolution controls.
- Live preview, active/unique track counts, FPS, inference latency, and video progress.
- Start/stop controls and **CSV export** of session tracking statistics.

## Repository structure

```text
codealpha_tasks/
|-- README.md
|-- Language_Translation_Tool/
|   |-- README.md
|   |-- requirements.txt
|   |-- app.py
|   |-- translator.py
|   |-- speech.py
|   |-- .env.example
|   `-- tests/test_translator.py
`-- Object_Detection_Tracking/
    |-- README.md
    |-- requirements.txt
    |-- app.py
    |-- tracking.py
    `-- tests/
        |-- test_tracking.py
        `-- smoke_video.py
```

## Prerequisites

- **Python 3.10 or later** with pip for both projects.
- Tk support and a graphical desktop for both apps; no browser or web server is required.
- Internet access for translation requests, dependency installation, and the first YOLO model download.
- A webcam or supported video file for object detection.
- Installed speech voices for Lingua's audio feature; a GPU is optional for Orbit.

Use a separate virtual environment in each project folder. The commands below are for **Windows PowerShell**, starting from the repository root.

## Run Lingua

From the repository root:

```powershell
cd Language_Translation_Tool
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The Lingua desktop window opens directly; no browser or Node.js is needed. No API key is required for the default MyMemory integration. Enter text, choose the source and target languages, and click **Translate text**. After initial setup, run only the last command from the project folder.

MyMemory requests are limited to 500 UTF-8 bytes. Optional Microsoft Translator setup and audio requirements are covered in the [Lingua README](Language_Translation_Tool/README.md).

## Run Orbit

In a separate terminal, from the repository root:

```powershell
cd Object_Detection_Tracking
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

The Orbit desktop window opens directly. Select **Webcam** or **Video file**, adjust settings, and click **Start tracking**. Choose a local video through the file picker. The first session downloads pretrained YOLO weights if absent. Use **Stop session** to release the source and **Export session CSV** to save tracking statistics.

After initial setup, run only `.\.venv\Scripts\python.exe app.py` from the project folder. On macOS/Linux, use `python3` to create the environment and `.venv/bin/python` to install dependencies and run the app.

Both applications can run simultaneously. Close their desktop windows to exit; stop an active Orbit session first for immediate source release.

## Testing

Run these commands from the respective project folders:

| Project | Command | Coverage |
| --- | --- | --- |
| Lingua | `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` | Validation, provider requests, quota/errors, timeouts, and installed-voice matching. |
| Orbit | `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` | Settings, local files, reports, session concurrency, snapshot isolation, and stop/reset behavior. |
| Orbit - real model | `.\.venv\Scripts\python.exe tests/smoke_video.py` | A 12-frame sample clip, persistent tracking IDs, RGB preview output, and source preservation. |

Both projects have offline Python unit tests. Lingua's provider responses are mocked; Orbit's unit tests do not activate a camera or download weights. The optional Orbit smoke test exercises the real model using a generated sample video.

### Verification from the Python rebuilds

| Check | Result |
| --- | --- |
| Lingua unit tests | **9 passed**. |
| Orbit unit tests | **8 passed**. |
| Orbit real-model smoke test | **12 frames processed**, with 4 track IDs, persistent tracking, RGB preview output, and the source video preserved. |
| Desktop startup | Both application windows launched; Orbit's layout was visually inspected. |

Live translation through the rebuilt Python app, physical webcam capture, speech playback, and interactive CSV saving were not fully verified. Microsoft Translator requires your own credentials for live testing.

## Usage notes

- Lingua sends submitted text to the selected translation provider. Credentials belong in its ignored `.env` file.
- Orbit opens videos directly and preserves the originals. Model weights and virtual environments are excluded from Git.
- Lingua audio depends on installed system voices. Detection speed depends on hardware and resolution.
- Tracking IDs can change after missed detections or occlusion; unique IDs do not guarantee unique real-world objects.
- Both applications are intended for local use. See the project READMEs for configuration, limitations, dependency licensing, and troubleshooting.

MyMemory requires internet access and applies a **500 UTF-8 byte limit per request** plus service quotas. Microsoft mode supports larger input within the app's configured limits. Orbit can process video offline once its dependencies and model weights are available. Detection speed depends on your machine; use **320 px** inference resolution for faster CPU processing.

## Troubleshooting

| Issue | Suggested action |
| --- | --- |
| Missing Python package | Install `requirements.txt` using the same virtual-environment interpreter that launches the app. |
| Desktop window does not open | Ensure Python has Tk support and you are running in a graphical desktop session. |
| Translation fails | Check internet access, provider quota, and any Microsoft credentials in `.env`. |
| Speech voice unavailable | Install a matching system speech voice and check audio output. |
| Camera cannot open | Close other camera applications, check OS camera access, or select another camera index. |
| Video does not decode | Try a video with a supported codec, such as an H.264 MP4. |
| YOLO weights cannot download | Check connectivity or place official `yolo11n.pt` weights in `Object_Detection_Tracking/models/`. |

For detailed configuration, architecture, limitations, and dependency references, see the [Lingua documentation](Language_Translation_Tool/README.md) and [Orbit documentation](Object_Detection_Tracking/README.md).
