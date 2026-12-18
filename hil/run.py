"""Passive HIL runner. Default simulation; no firmware download path."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import tempfile

import device
from verify import fixture, uart, rtos, correlate


def replay(path):
    records = [json.loads(line) for line in path.read_bytes().splitlines()]
    matches = [r for r in records if r.get("match") is True]
    if len(matches) != 1 or not matches[0].get("expected") or matches[0]["expected"] != matches[0].get("on_board"):
        raise ValueError("missing unambiguous image match")
    return [r for r in records if "c" in r], matches[0]["sha256"]


def execute(args, out, report):
    mode = args.mode
    report["hardware"] = "BLOCKED" if mode == "live" else "NOT_RUN"
    if mode == "list":
        probes, ports = device.inventory()
        report["devices"] = dict(ports=ports, probes=[device.digest(p.serial_number.encode())[:12]
                                                     for p in probes])
        return "PASS"
    if mode == "simulate":
        rows, packets = fixture()
        data = b"".join(packets)
        (out/"synthetic.bin").write_bytes(data)
        (out/"synthetic.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
    elif mode == "replay":
        if not args.ram and not args.uart:
            raise ValueError("provide --ram or --uart")
        if args.ram:
            rows, report["axf_sha256"] = replay(args.ram)
            report["ram_input_sha256"] = device.digest(args.ram.read_bytes())
            report["rtos"] = rtos(rows, 60000)
        if args.uart:
            data = args.uart.read_bytes()
            report["uart_input_sha256"] = device.digest(data)
            report["uart"] = uart(data)
        # Independent files have no trusted common capture window.
        states = [report[k]["status"] for k in ("rtos", "uart") if k in report]
        return "FAIL" if "FAIL" in states else "BLOCKED" if "BLOCKED" in states else "PASS"
    else:
        if not args.config:
            raise ValueError("provide --config")
        cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
        report["local_config"] = cfg
        image, addresses = device.image(cfg)
        report.update(axf_sha256=cfg["sha256"], load_sha256=device.digest(image),
                      load_bytes=len(image), counters=len(addresses))
        checks, probes = device.inspect(cfg)
        report["preflight"] = checks
        if not all(checks.values()):
            return "BLOCKED"
        if mode == "preflight":
            return "PASS"
        if not args.confirm_read_only:
            raise ValueError("live requires --confirm-read-only")
        rows, data = device.live(cfg, probes[0], image, addresses, out)
        report["image_matched"] = True
    report["rtos"] = rtos(rows, 1000 if mode == "simulate" else 60000)
    report["uart"] = uart(data)
    report["correlation"] = correlate(report["rtos"], report["uart"])
    states = [report[k]["status"] for k in ("rtos", "uart", "correlation")]
    status = "FAIL" if "FAIL" in states else "BLOCKED" if "BLOCKED" in states else "PASS"
    if mode == "live":
        report["hardware"] = status
    return status


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", nargs="?", default="simulate",
                   choices=["simulate", "replay", "list", "preflight", "live"])
    p.add_argument("--ram", type=Path)
    p.add_argument("--uart", type=Path)
    p.add_argument("--config", type=Path)
    p.add_argument("--confirm-read-only", action="store_true")
    args = p.parse_args()
    if (args.ram or args.uart) and args.mode != "replay":
        p.error("file inputs require replay")
    if args.confirm_read_only and args.mode != "live":
        p.error("confirmation only applies to live")
    base = Path(__file__).resolve().parents[1]/"private"/"hil"
    base.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    out = Path(tempfile.mkdtemp(prefix=now.strftime("%Y%m%dT%H%M%SZ-")+args.mode+"-", dir=base))
    report = dict(mode=args.mode, time=now.isoformat(), command=sys.argv,
                  target="CRT-WXSC", flash="NOT_RUN", reset="NOT_RUN")
    try:
        status = execute(args, out, report)
    except Exception as exc:
        report["error"] = type(exc).__name__ + ": " + str(exc)
        status = "BLOCKED"
    code = {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[status]
    report.update(status=status, exit_code=code,
                  artifacts={x.name: device.digest(x.read_bytes()) for x in out.iterdir()})
    (out/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = [f"# CRT-WXSC / {args.mode} / {status}", "", now.isoformat(),
             "", "Hardware: "+report["hardware"]+" · Flash: NOT_RUN · Reset: NOT_RUN", ""]
    for k in ("devices", "preflight", "rtos", "uart", "correlation", "error"):
        if k in report:
            lines.append("- "+k+" `"+json.dumps(report[k])+"`")
    (out/"report.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(args.mode, status, "hardware", report["hardware"], out.name)
    for line in lines[6:]:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main())
