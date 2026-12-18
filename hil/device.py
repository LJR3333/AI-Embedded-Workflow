"""Explicit opt-in, receive-only adapter for the existing CRT-WXSC image."""
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import struct
import time

from verify import FIELDS


def digest(data):
    return hashlib.sha256(data).hexdigest()


def image(cfg):
    from elftools.elf.elffile import ELFFile
    blob = Path(cfg["axf"]).read_bytes()
    if digest(blob) != cfg["sha256"]:
        raise ValueError("AXF digest mismatch")
    elf = ELFFile(io.BytesIO(blob))
    loads = [p for p in elf.iter_segments() if p["p_type"] == "PT_LOAD" and p["p_filesz"]]
    if len(loads) != 1 or loads[0]["p_paddr"] != 0x08000000:
        raise ValueError("unsupported AXF layout")
    addresses = {}
    for s in elf.get_section_by_name(".symtab").iter_symbols():
        if s.name in FIELDS:
            addr = s["st_value"]
            if (s.name in addresses or s["st_size"] != 4 or addr % 4 or
                    not 0x20000000 <= addr <= 0x2001fffc):
                raise ValueError("unexpected symbol " + s.name)
            addresses[s.name] = addr
    if set(addresses) != set(FIELDS):
        raise ValueError("missing RAM counters")
    return loads[0].data(), addresses


def inventory():
    from pyocd.probe.stlink.usb import STLinkUSBInterface
    from serial.tools.list_ports import comports
    probes = list(STLinkUSBInterface.get_all_connected_devices())
    ports = [p.device for p in comports()]
    return probes, ports


def inspect(cfg):
    probes, ports = inventory()
    found = [p for p in probes if digest(p.serial_number.encode())[:12] == cfg.get("probe")]
    checks = {"unique_probe": len(found) == 1, "port_present": cfg.get("port") in ports,
              "board_label": bool(cfg.get("board", "").strip()), "rx_only_confirmed": cfg.get("rx_only") is True,
              "uart_profile": cfg.get("baud") == 115200}
    return checks, found


@contextmanager
def attached(probe):
    from pyocd.probe.stlink.stlink import STLink
    link = STLink(probe)
    link.open()
    try:
        link.set_swd_frequency(1000000)
        link.enter_debug(STLink.Protocol.SWD)
        link.open_ap(0)
        try:
            yield lambda a, n: bytes(link.read_mem32(a, n, 0, 0))
        finally:
            link.close_ap(0)
    finally:
        link.close()


def capture(read, stream, addresses, folder, seconds, clock=time.monotonic, delay=time.sleep,
            identity=None):
    base = min(addresses.values())
    size = max(addresses.values()) - base + 4
    rows = []
    with (folder/"uart.bin").open("xb") as raw, (folder/"ram.jsonl").open("x") as log:
        if identity:
            log.write(json.dumps(identity)+"\n")
        stream.reset_input_buffer()
        start = clock()
        for i in range(seconds*5+1):
            deadline = start + i/5
            while True:
                raw.write(stream.read(4096))
                left = deadline - clock()
                if left <= 0:
                    break
                delay(min(left, .01))
            buf = read(base, size)
            c = {k: struct.unpack_from("<I", buf, a-base)[0] for k, a in addresses.items()}
            row = dict(i=i, c=c, elapsed=clock()-start)
            log.write(json.dumps(row)+"\n")
            log.flush()
            rows.append(row)
        raw.write(stream.read(4096))
    return rows, (folder/"uart.bin").read_bytes()


def check_image(read, data):
    if int.from_bytes(read(0xe0042000, 4), "little") & 0xfff != 0x413:
        raise ValueError("device mismatch")
    if read(0x08000000, len(data)) != data:
        raise ValueError("board load segment mismatch")


def live(cfg, probe, data, addresses, folder):
    import serial
    with attached(probe) as read:
        check_image(read, data)
        stream = serial.Serial(port=None, baudrate=cfg["baud"], timeout=0)
        stream.dtr = stream.rts = False
        stream.port = cfg["port"]
        with stream:
            return capture(read, stream, addresses, folder, 61,
                           identity=dict(match=True, expected=digest(data), on_board=digest(data),
                                         sha256=cfg["sha256"]))
