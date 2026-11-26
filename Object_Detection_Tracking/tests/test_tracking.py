import csv
import io
import tempfile
import threading
import unittest
from pathlib import Path

from tracking import Options, TrackingEngine


class WaitingEngine(TrackingEngine):
    def _run(self, options):
        self.stop_event.wait(3)
        with self.lock:
            self.state.update(status='stopped')


class TrackingTests(unittest.TestCase):
    def test_default_options(self):
        Options().validate()

    def test_invalid_options(self):
        for options in [Options(source='URL'), Options(camera=-1), Options(camera=10), Options(confidence=float('nan')),
                        Options(confidence=.95), Options(resolution=800), Options(category='Unknown'), Options(source='Video file')]:
            with self.subTest(options=options), self.assertRaises(ValueError):
                options.validate()

    def test_existing_video_path(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.mp4'
            path.write_bytes(b'sample')
            Options(source='Video file', video=str(path)).validate()
            self.assertEqual(path.read_bytes(), b'sample')

    def test_records_and_csv(self):
        engine = TrackingEngine()
        engine.record(2, 'person', .8, 1)
        engine.record(2, 'person', .9, 4)
        rows = list(csv.DictReader(io.StringIO(engine.report())))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['observations'], '2')
        self.assertEqual(rows[0]['first_frame'], '1')
        self.assertEqual(rows[0]['last_frame'], '4')
        self.assertEqual(rows[0]['max_confidence'], '0.9')

    def test_snapshot_does_not_expose_mutable_state(self):
        engine = TrackingEngine()
        state, image, sequence = engine.snapshot()
        state['objects'].append({'id': 1})
        self.assertEqual(engine.state['objects'], [])
        self.assertIsNone(image)
        self.assertEqual(sequence, 0)

    def test_session_conflict_stop_and_reset(self):
        engine = WaitingEngine()
        engine.start(Options())
        self.assertTrue(engine.running())
        with self.assertRaises(RuntimeError):
            engine.start(Options())
        engine.record(1, 'bus', .9, 1)
        engine.stop()
        engine.thread.join(2)
        self.assertFalse(engine.running())
        engine.start(Options())
        try:
            self.assertEqual(engine.records, {})
            self.assertEqual(engine.state['frame'], 0)
            self.assertFalse(engine.stop_event.is_set())
        finally:
            engine.stop()
            engine.thread.join(2)

    def test_empty_report_has_headers(self):
        self.assertIn('id,label,first_frame,last_frame,observations,max_confidence', TrackingEngine().report())

    def test_stop_when_idle_is_safe(self):
        engine = TrackingEngine()
        engine.stop()
        self.assertFalse(engine.running())
        self.assertEqual(engine.state['status'], 'idle')


if __name__ == '__main__':
    unittest.main()
