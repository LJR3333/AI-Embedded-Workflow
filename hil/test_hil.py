"""Exercise the verifier and capture loop without device libraries or USB."""
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import argparse
import device
import run
from verify import FIELDS, fixture, uart, rtos, correlate, crc


class Pipeline(unittest.TestCase):
    def setUp(self):
        self.rows, self.p = fixture()
        self.wire = b"".join(self.p)

    def test_crc_oracle(self):
        self.assertEqual(crc(b"123456789"), 0x4b37)

    def test_clean_and_sequence_wrap(self):
        self.assertEqual(uart(self.wire)["frames"], dict(adc=10, nav=10, motor=10))
        self.assertEqual(uart(self.wire)["status"], "PASS")

    def test_partial_edges(self):
        self.assertEqual(uart(self.wire[7:-4])["status"], "PASS")

    def test_bad_crc_tail_noise(self):
        for offset in (8, 25):
            data = bytearray(self.wire)
            data[offset] ^= 1
            self.assertIn("bad_frame", uart(data)["errors"])
        self.assertIn("inner_noise_bytes", uart(self.wire[:27]+b"X"+self.wire[27:])["errors"])

    def test_missing_duplicate_reordered(self):
        for replacement in ([], self.p[3:6]*2, self.p[6:9]+self.p[3:6]):
            data = b"".join(self.p[:3]+replacement+self.p[6:])
            self.assertIn("sequence_break", uart(data)["errors"])

    def test_empty_missing_kind(self):
        self.assertEqual(uart(b"")["status"], "FAIL")
        self.assertIn("insufficient_motor", uart(b"".join(self.p[::3]))["errors"])

    def test_duration(self):
        self.assertIn("duration", rtos(self.rows, 1001)["failures"])

    def test_stall_and_error(self):
        self.rows[2]["c"]["dbg_nav_loop"] = 2
        self.rows[2]["c"]["dbg_tx_done_to"] = 1
        self.assertEqual(rtos(self.rows, 1000)["failures"], ["dbg_nav_loop", "dbg_tx_done_to"])

    def test_cross_channel(self):
        short = uart(b"".join(self.p[:15]))
        self.assertEqual(short["status"], "PASS")
        self.assertEqual(correlate(rtos(self.rows, 1000), short)["status"], "FAIL")

    def test_image_mismatch(self):
        def read(addr, n):
            return struct.pack("<I", 0x413) if addr == 0xe0042000 else bytes(n)
        with self.assertRaisesRegex(ValueError, "segment mismatch"):
            device.check_image(read, b"abcd")

    def test_capture_with_fake_clock(self):
        now = [0.0]
        addresses = {k: 4*i for i,k in enumerate(FIELDS)}
        def delay(t):
            now[0] += t
        def read(addr, size):
            row = self.rows[round(now[0]*5)]["c"]
            return b"".join(struct.pack("<I", row[k]) for k in FIELDS)
        data = self.wire
        class Stream:
            def reset_input_buffer(self):
                self.pos = 0
            def read(self, n):
                pos = self.pos
                self.pos += 13
                return data[pos:self.pos]
        with tempfile.TemporaryDirectory() as d:
            rows, wire = device.capture(read, Stream(), addresses, Path(d), 1,
                                        lambda: now[0], delay,
                                        dict(match=True, expected="test", on_board="test", sha256="fixture"))
            self.assertEqual(run.replay(Path(d)/"ram.jsonl"), (rows, "fixture"))
            self.assertEqual(data, wire)
            self.assertEqual(correlate(rtos(rows, 1000), uart(wire))["status"], "PASS")

    def test_replay_without_proof(self):
        with tempfile.TemporaryDirectory() as d:
            sample = Path(d)/"ram.jsonl"
            sample.write_text('{"match":true,"expected":"A","on_board":"B"}')
            with self.assertRaises(ValueError):
                run.replay(sample)

    def test_no_probe(self):
        with patch.object(device, "inventory", return_value=([], ["COM1"])):
            checks, probes = device.inspect(dict(port="COM1", board="test", baud=115200,
                                                 rx_only=True))
            self.assertFalse(checks["unique_probe"])
            self.assertEqual(probes, [])

    def test_live_gate(self):
        with tempfile.TemporaryDirectory() as d:
            config = Path(d)/"test.json"
            config.write_text('{"sha256":"mock"}')
            args = argparse.Namespace(mode="live", config=config, confirm_read_only=False)
            with patch.object(device, "image", return_value=(b"x", {})), \
                 patch.object(device, "inspect", return_value=({"probe":True}, [None])), \
                 patch.object(device, "live") as live:
                with self.assertRaisesRegex(ValueError, "confirm"):
                    run.execute(args, Path(d), {})
                live.assert_not_called()

    def test_simulation_is_offline(self):
        with tempfile.TemporaryDirectory() as d, patch.object(device, "inspect") as probe:
            report = {}
            self.assertEqual(run.execute(argparse.Namespace(mode="simulate"), Path(d), report), "PASS")
            self.assertEqual(report["hardware"], "NOT_RUN")
            probe.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
