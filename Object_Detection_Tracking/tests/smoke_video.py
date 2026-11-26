"""Optional real-model check; downloads official weights if absent. No webcam access."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tracking import Options, TrackingEngine


def main():
    import cv2
    import numpy as np
    package = Path(importlib.util.find_spec('ultralytics').origin).parent
    frame = cv2.imread(str(package / 'assets' / 'bus.jpg'))
    assert frame is not None, 'Ultralytics sample image not found'
    frame = cv2.resize(frame, (480, 640))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'sample.avi'
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 10, (480, 640))
        assert writer.isOpened(), 'Cannot create sample video'
        for shift in range(12):
            writer.write(cv2.warpAffine(frame, np.float32([[1, 0, shift], [0, 1, 0]]), (480, 640)))
        writer.release()
        engine = TrackingEngine()
        engine.start(Options(source='Video file', video=str(path), resolution=320))
        deadline = time.monotonic() + 180
        while engine.running() and time.monotonic() < deadline:
            engine.thread.join(1)
        if engine.running():
            engine.stop()
            raise AssertionError('Processing timed out')
        state, image, _ = engine.snapshot()
        assert state['status'] == 'completed', state['message']
        assert state['frame'] == 12, state
        assert state['unique'] > 0, 'No tracks detected'
        assert any(row['observations'] >= 8 for row in engine.records.values()), 'IDs did not persist'
        assert image is not None and image.mode == 'RGB', 'No RGB preview frame'
        assert path.exists(), 'Source video must never be removed by the app'
        print(f"PASS: {state['frame']} frames, {state['unique']} track IDs, persistent IDs, RGB preview, source preserved.")
        print(engine.report())


if __name__ == '__main__':
    main()
