"""Rebuild redacted E34 windows and check against original local verdicts."""
import csv
from pathlib import Path
import struct
import unittest

from verify import HEAD, TAIL, SIZES, KINDS, crc, uart

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def rebuild(name):
    stream = bytearray()
    last_tick = {}
    first_offset = None
    last_rx = -1
    with (FIXTURES / (name + ".csv")).open(encoding="ascii", newline="") as src:
        for row in csv.DictReader(src):
            offset, rx, kind, seq, tick, gap = (int(row[key]) for key in
                ("offset", "rx_ms", "kind", "seq", "tick_ms", "gap_bytes"))
            if first_offset is None:
                first_offset = offset
            if offset != first_offset + len(stream) + gap or rx < last_rx:
                raise ValueError("inconsistent offsets or arrival order")
            if kind in last_tick and tick < last_tick[kind]:
                raise ValueError("unexpected tick reversal in this window")
            last_rx = rx
            last_tick[kind] = tick
            noise = bytearray(gap)
            markers = row["candidate_offset_kind"]
            if markers != "-":
                for item in markers.split("|"):
                    pos, candidate = map(int, item.split(":"))
                    if not (0 <= pos <= gap-3 and 0 <= candidate < len(SIZES)):
                        raise ValueError("invalid marker")
                    noise[pos:pos+3] = HEAD + bytes([candidate])
            body = HEAD + struct.pack("<BBI", kind, seq, tick) + bytes(SIZES[kind]-12)
            stream.extend(noise + body + struct.pack("<H", crc(body)) + TAIL)
    return bytes(stream)


class Recovery(unittest.TestCase):
    def check_window(self, name, size, counts, errors):
        expected = dict(status="FAIL" if errors else "PASS", bytes=size,
                        frames=dict(zip(KINDS, counts)), errors=errors, prefix=0, suffix=0)
        self.assertEqual(uart(rebuild(name)), expected)

    def test_clean1(self):
        self.check_window("clean1", 2112, (48, 12, 24), {})

    def test_clean2(self):
        self.check_window("clean2", 2265, (52, 13, 25), {})

    def test_restart1(self):
        self.check_window("restart1", 901, (14, 3, 7),
                          dict(bad_frame=11, inner_noise_bytes=296, sequence_break=14))

    def test_restart2(self):
        self.check_window("restart2", 871, (10, 4, 10),
                          dict(bad_frame=11, inner_noise_bytes=283, sequence_break=11))


if __name__ == "__main__":
    unittest.main(verbosity=2)
