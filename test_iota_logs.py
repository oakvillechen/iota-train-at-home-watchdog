import io
import tempfile
import unittest
from unittest.mock import patch

from iota_logs import read_tail
from iota_watchdog import analyze_log


class LogTests(unittest.TestCase):
    def test_tail_matches_text_mode_and_resumes_at_end(self):
        for data in (b"", b"one\r\n\r\ntwo\n", b"first\n" + b"\xe4\xb8\xad" * 22000 + b"\nlast\xff"):
            with self.subTest(size=len(data)):
                stream = io.BytesIO(data)
                expected = io.TextIOWrapper(io.BytesIO(data), errors="ignore", encoding="utf-8")
                self.assertEqual(read_tail(stream, 2), expected.readlines()[-2:])
                self.assertEqual(stream.tell(), len(data))

    def test_short_tail_skips_large_prefix(self):
        stream = io.BytesIO(b"x\n" * 500000)
        with patch.object(stream, "read", wraps=stream.read) as read:
            self.assertEqual(read_tail(stream, 300), ["x\n"] * 300)
            sizes = [call.args[0] for call in read.call_args_list]
            self.assertTrue(all(size > 0 for size in sizes))
            self.assertLess(sum(sizes), 100000)

    def test_only_latest_heartbeat_in_window_counts(self):
        with tempfile.NamedTemporaryFile() as log:
            log.write(b"response: {'status': 'running'}\nresponse: {'status': 'initializing'}\n")
            log.write(b"event\n" * 199)
            log.flush()
            self.assertEqual(analyze_log(log.name)[0], "INITIALIZING")
            log.write(b"event\n")
            log.flush()
            self.assertEqual(analyze_log(log.name)[0], "ACTIVE")
