"""OpenCV + YOLO + ByteTrack worker, independent of the desktop interface."""
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
import csv
import io
import math
import os
from pathlib import Path
import threading
import time

ROOT = Path(__file__).resolve().parent
CATEGORIES = {'All objects': None, 'People': [0], 'Vehicles': [1, 2, 3, 5, 7], 'Animals': list(range(14, 24))}
COLORS = [(148, 227, 184), (246, 184, 84), (206, 132, 226), (90, 198, 250)]


@dataclass(frozen=True)
class Options:
    source: str = 'Webcam'
    camera: int = 0
    video: str = ''
    confidence: float = .35
    resolution: int = 640
    category: str = 'All objects'
    trails: bool = True

    def validate(self):
        if self.source not in {'Webcam', 'Video file'}:
            raise ValueError('Select Webcam or Video file.')
        if self.camera not in range(10):
            raise ValueError('Camera index must be between 0 and 9.')
        if not .1 <= self.confidence <= .9:
            raise ValueError('Confidence must be between 10% and 90%.')
        if self.resolution not in {320, 640} or self.category not in CATEGORIES:
            raise ValueError('Choose a supported resolution and object filter.')
        if self.source == 'Video file' and not Path(self.video).is_file():
            raise ValueError('Choose an existing local video file.')


class TrackingEngine:
    def __init__(self):
        self.lock = threading.RLock()
        self.thread = None
        self.stop_event = threading.Event()
        self.image = None
        self.sequence = 0
        self.records = {}
        self.state = self.initial_state()

    @staticmethod
    def initial_state():
        return dict(status='idle', message='Choose a source to begin.', fps=0., inference_ms=0,
                    frame=0, total=0, active=0, unique=0, elapsed=0., progress=0., objects=[])

    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def snapshot(self):
        with self.lock:
            return deepcopy(self.state), self.image, self.sequence

    def start(self, options):
        options.validate()
        with self.lock:
            if self.running():
                raise RuntimeError('Stop the current session before starting another.')
            self.stop_event.clear()
            self.image = None
            self.sequence += 1
            self.records = {}
            self.state = self.initial_state()
            self.state.update(status='loading', message='Loading YOLO. First use may download model weights…')
            self.thread = threading.Thread(target=self._run, args=(options,), daemon=True)
            self.thread.start()

    def stop(self):
        self.stop_event.set()
        with self.lock:
            if self.running():
                self.state.update(status='stopping', message='Stopping after the current operation; releasing the source…')

    def report(self):
        with self.lock:
            rows = deepcopy(list(self.records.values()))
        output = io.StringIO(newline='')
        writer = csv.DictWriter(output, fieldnames=['id', 'label', 'first_frame', 'last_frame', 'observations', 'max_confidence'])
        writer.writeheader()
        writer.writerows(rows)
        return output.getvalue()

    def record(self, track_id, label, confidence, frame):
        with self.lock:
            row = self.records.setdefault(track_id, dict(id=track_id, label=label, first_frame=frame,
                                                        last_frame=frame, observations=0, max_confidence=0))
            row.update(last_frame=frame, observations=row['observations'] + 1,
                       max_confidence=round(max(row['max_confidence'], confidence), 4))

    def _run(self, options):
        cap = None
        try:
            os.environ.setdefault('YOLO_CONFIG_DIR', str(ROOT / '.runtime' / 'ultralytics'))
            import cv2
            import numpy as np
            from PIL import Image
            from ultralytics import YOLO

            (ROOT / 'models').mkdir(exist_ok=True)
            # Independent model/tracker for every source: no cross-session ID state.
            model = YOLO(str(ROOT / 'models' / 'yolo11n.pt'))
            if self.stop_event.is_set():
                return
            if options.source == 'Webcam':
                cap = cv2.VideoCapture(options.camera, cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY)
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            else:
                cap = cv2.VideoCapture(options.video)
            if not cap.isOpened():
                raise RuntimeError('Cannot open source. Check camera access/index or choose a playable video.')
            fps = cap.get(cv2.CAP_PROP_FPS)
            fps = fps if math.isfinite(fps) and 1 <= fps <= 240 else 30
            raw_total = cap.get(cv2.CAP_PROP_FRAME_COUNT) if options.source == 'Video file' else 0
            total = max(0, int(raw_total)) if math.isfinite(raw_total) else 0
            count = 0
            history = {}
            started = time.monotonic()
            with self.lock:
                if not self.stop_event.is_set():
                    self.state.update(status='running', total=total, message='Tracking is live.')
            while not self.stop_event.is_set():
                tick = time.monotonic()
                ok, frame = cap.read()
                if not ok:
                    if options.source == 'Webcam' or count == 0:
                        raise RuntimeError('No readable frames. Check the camera or video codec.')
                    if total and count < total - 1:
                        raise RuntimeError('Video decoding stopped before the end. Try an H.264 MP4 file.')
                    with self.lock:
                        self.state.update(status='completed', message='Video complete. Export your session report.', progress=1.)
                    break
                height, width = frame.shape[:2]
                scale = min(1., 1280 / width, 960 / height)
                if scale < 1:
                    frame = cv2.resize(frame, (round(width * scale), round(height * scale)))
                begin = time.monotonic()
                result = model.track(frame, persist=True, tracker='bytetrack.yaml',
                                     conf=options.confidence, imgsz=options.resolution,
                                     classes=CATEGORIES[options.category], verbose=False)[0]
                latency = round((time.monotonic() - begin) * 1000)
                count += 1
                objects = []
                boxes = result.boxes
                if boxes is not None:
                    coords = boxes.xyxy.cpu().tolist()
                    classes = boxes.cls.int().cpu().tolist()
                    confidences = boxes.conf.cpu().tolist()
                    ids = boxes.id.int().cpu().tolist() if boxes.id is not None else [None] * len(coords)
                    for xyxy, cls, confidence, track_id in zip(coords, classes, confidences, ids):
                        x1, y1, x2, y2 = map(int, xyxy)
                        label = model.names[cls]
                        color = COLORS[(track_id if track_id is not None else cls) % len(COLORS)]
                        tag = f'{label}  {"#" + str(track_id) if track_id is not None else "pending"}  {confidence:.0%}'
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, .5, 1)
                        label_y = max(th + 12, y1)
                        cv2.rectangle(frame, (x1, label_y - th - 12), (x1 + tw + 12, label_y), color, -1)
                        cv2.putText(frame, tag, (x1 + 6, label_y - 6), cv2.FONT_HERSHEY_SIMPLEX, .5, (20, 28, 22), 1, cv2.LINE_AA)
                        if track_id is not None:
                            trail, _ = history.get(track_id, (deque(maxlen=32), count))
                            trail.append(((x1 + x2) // 2, (y1 + y2) // 2))
                            history[track_id] = trail, count
                            if options.trails and len(trail) > 1:
                                cv2.polylines(frame, [np.array(trail, dtype=np.int32)], False, color, 2, cv2.LINE_AA)
                            self.record(track_id, label, confidence, count)
                        objects.append(dict(id=track_id, label=label, confidence=confidence))
                history = {key: value for key, value in history.items() if count - value[1] < 90}
                image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                if options.source == 'Video file':
                    self.stop_event.wait(max(0, 1 / fps - (time.monotonic() - tick)))
                with self.lock:
                    # Only the latest image is retained; a slow UI cannot build a frame queue.
                    self.image = image
                    self.sequence += 1
                    self.state.update(frame=count, fps=round(1 / max(.001, time.monotonic() - tick), 1),
                                      inference_ms=latency, active=sum(o['id'] is not None for o in objects),
                                      unique=len(self.records), elapsed=time.monotonic() - started,
                                      objects=objects, progress=min(1., count / total) if total else 0.)
        except Exception as exc:
            with self.lock:
                self.state.update(status='error', message=f'Tracking stopped: {exc}')
        finally:
            if cap is not None:
                cap.release()
            with self.lock:
                if self.state['status'] not in {'error', 'completed'}:
                    self.state.update(status='stopped', message='Session stopped. Source released.')
