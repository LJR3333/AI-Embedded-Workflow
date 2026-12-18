"""CRT-WXSC host-side assertions. No device imports."""
from collections import Counter
import struct

KINDS = ("adc", "nav", "motor")
SIZES = (27, 22, 23)
CLOCKS = ("uwTick", "xTickCount")
ACTIVITY = ("dbg_can1_isr", "dbg_accel_rx", "dbg_gyro_rx", "dbg_evt_imu_ready",
            "dbg_nav_loop", "dbg_gps_grp") + tuple("dbg_tx_" + k + "_ok" for k in KINDS)
ERRORS = ("dbg_can2_fail", "dbg_tx_adc_busy", "dbg_tx_adc_mutex",
          "dbg_tx_done_to", "dbg_evt_timeout")
FIELDS = CLOCKS + ACTIVITY + ERRORS + ("xSchedulerRunning", "uxCurrentNumberOfTasks")
HEAD, TAIL = b"\x55\xaa", b"\xaa\x55"


def crc(data):
    value = 0xffff
    for b in data:
        value ^= b
        for _ in range(8):
            value = (value >> 1) ^ (0xa001 if value & 1 else 0)
    return value


def uart(data):
    # An already-streaming UART can open and close mid-packet.
    pos = 0
    counts, errors, last = Counter(), Counter(), {}
    first = None
    end = 0
    while pos + 3 <= len(data):
        if data[pos:pos+2] != HEAD or data[pos+2] >= len(SIZES):
            pos += 1
            continue
        kind = data[pos+2]
        size = SIZES[kind]
        pkt = data[pos:pos+size]
        if len(pkt) < size:
            break
        if pkt[-2:] != TAIL or crc(pkt[:-4]) != int.from_bytes(pkt[-4:-2], "little"):
            errors["bad_frame"] += 1
            pos += 1
            continue
        if first is None:
            first = pos
        elif pos != end:
            errors["inner_noise_bytes"] += pos - end
        seq = pkt[3]
        if kind in last and (seq - last[kind]) % 256 != 1:
            errors["sequence_break"] += 1
        last[kind] = seq
        counts[KINDS[kind]] += 1
        pos += size
        end = pos
    suffix = data[end:]
    if first is None:
        errors["no_valid_frames"] += 1
    elif first >= max(SIZES):
        errors["excess_prefix"] += 1
    if suffix and not (HEAD.startswith(suffix) or
                       (suffix.startswith(HEAD) and len(suffix) >= 3 and
                        suffix[2] < len(SIZES) and len(suffix) < SIZES[suffix[2]])):
        errors["invalid_suffix"] += 1
    for k in KINDS:
        if counts[k] < 2:
            errors["insufficient_" + k] += 1
    return dict(status="FAIL" if errors else "PASS", frames=dict(counts),
                errors=dict(errors), prefix=first, suffix=len(suffix), bytes=len(data))


def rtos(rows, minimum_ms):
    if len(rows) < 2:
        return dict(status="BLOCKED", reason="incomplete RAM capture")
    failures = set()
    delta = Counter()
    for i, row in enumerate(rows):
        c = row["c"]
        if any(type(c[k]) is not int or not 0 <= c[k] <= 0xffffffff for k in FIELDS):
            raise ValueError("invalid counter")
        if row["i"] != i:
            failures.add("sample_index")
        if c["xSchedulerRunning"] != 1 or c["uxCurrentNumberOfTasks"] != 10:
            failures.add("scheduler")
        if not i:
            continue
        prev = rows[i-1]["c"]
        for key in CLOCKS + ACTIVITY + ERRORS:
            step = (c[key] - prev[key]) & 0xffffffff
            if key in ERRORS:
                if step:
                    failures.add(key)
            elif not 0 < step < (400 if key in CLOCKS else 0x80000000):
                failures.add(key)
            delta[key] += step
    if min(delta[k] for k in CLOCKS) < minimum_ms:
        failures.add("duration")
    return dict(status="FAIL" if failures else "PASS", samples=len(rows),
                failures=sorted(failures), delta=dict(delta))


def correlate(ram, wire):
    if ram["status"] != "PASS" or wire["status"] != "PASS":
        return dict(status="BLOCKED", reason="both channels must pass")
    differences = {}
    for k in KINDS:
        n = ram["delta"]["dbg_tx_" + k + "_ok"]
        diff = wire["frames"][k] - n
        if abs(diff) > max(3, n * 0.03):
            differences[k] = diff
    return dict(status="FAIL" if differences else "PASS", outside_tolerance=differences)


def fixture():
    # Synthetic, compressed 1-second fixture. Never used to qualify real hardware.
    rows, packets = [], []
    for i in range(6):
        c = dict.fromkeys(FIELDS, 0)
        c.update(uwTick=i*200, xTickCount=i*200, xSchedulerRunning=1, uxCurrentNumberOfTasks=10)
        for key in ACTIVITY:
            c[key] = 2*i
        rows.append(dict(i=i, c=c))
    for n in range(10):
        for kind, size in enumerate(SIZES):
            body = HEAD + struct.pack("<BBI", kind, (252+n) % 256, n*100) + bytes(size-12)
            packets.append(body + struct.pack("<H", crc(body)) + TAIL)
    return rows, packets
