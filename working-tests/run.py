"""Install and exercise a disposable Frost probe on a booted iOS simulator."""

import argparse
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

from build import BUNDLE, build

SUITES = ("bleed-edges-rotate", "safe", "split", "live-plain")
ORIENTATIONS = ("landscapeLeft", "landscapeRight", "portrait")


def rotate(device, orientation):
    subprocess.run(
        [
            "xcrun",
            "devicectl",
            "device",
            "orientation",
            "set",
            "--device",
            device,
            orientation,
            "--timeout",
            "60",
        ],
        check=True,
        timeout=65,
    )


def exercise(device, mode, output):
    out = output / f"{mode}.log"
    err = output / f"{mode}.err"
    result = subprocess.check_output(
        [
            "xcrun",
            "simctl",
            "launch",
            "--terminate-running-process",
            f"--stdout={out}",
            f"--stderr={err}",
            device,
            BUNDLE,
        ],
        env=dict(os.environ, SIMCTL_CHILD_PROBE_MODE=mode),
        text=True,
        timeout=90,
    )
    pid = int(result.rsplit(":", 1)[1])
    print(mode, pid, flush=True)
    turns = 0
    deadline = time.monotonic() + 180
    data = ""
    while time.monotonic() < deadline:
        time.sleep(0.4)
        data = out.read_text(errors="replace") if out.exists() else ""
        if '"event": "done"' in data:
            break
        if err.exists() and "Application has crashed!" in err.read_text(
            errors="replace"
        ):
            break
        if data.count('"event": "rotate"') > turns:
            rotate(device, ORIENTATIONS[turns])
            turns += 1
    native = subprocess.check_output(
        [
            "xcrun",
            "simctl",
            "spawn",
            device,
            "log",
            "show",
            "--style",
            "compact",
            "--last",
            "200s",
            "--predicate",
            (
                f'processID == {pid} AND (senderImagePath ENDSWITH "Python" '
                'OR eventMessage CONTAINS "Unsatisfiable" '
                'OR eventMessage CONTAINS "Unable to simultaneously satisfy")'
            ),
        ],
        text=True,
        timeout=60,
    )
    (output / f"{mode}.native").write_text(native)
    events = [
        json.loads(line[6:]) for line in data.splitlines() if line.startswith("PROBE {")
    ]
    if not events or events[-1]["event"] != "done":
        raise RuntimeError(f"{mode} did not finish. See {output}")
    diagnostics = native + (err.read_text(errors="replace") if err.exists() else "")
    for marker in (
        "Traceback",
        "AssertionError",
        "Unable to simultaneously satisfy",
        "Application has crashed!",
        "Fatal Python error",
    ):
        if marker in diagnostics:
            raise RuntimeError(f"{marker} in {mode}. See {output}")
    if events[-1]["errors"] or not events[0]["assertions"]:
        raise RuntimeError(f"{mode} failed. See {out} {events[-1]['errors']}")
    if "rotate" in mode and [e["after"] for e in events if e["event"] == "turned"] != [
        3,
        4,
        1,
    ]:
        raise RuntimeError(f"Unexpected orientation sequence. See {out}")
    print(mode, "passed", events[-1]["counts"], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "template", type=Path, help="Briefcase simulator .app with Frost installed"
    )
    parser.add_argument("device", help="Booted simulator UDID")
    parser.add_argument(
        "--suite",
        choices=(*SUITES, "quick", "sync-quick", "plain", "late-plain", "bleed-edges"),
        action="append",
    )
    parser.add_argument("--output", type=Path, help="New directory for this run")
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        output = args.output.resolve()
    else:
        output = Path(tempfile.mkdtemp(prefix="frost-layout-"))
    print("Logs", output, flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        app = Path(tmp) / "FrostLayoutProbe.app"
        build(args.template.resolve(), app)
        subprocess.run(
            ["xcrun", "simctl", "install", args.device, app], check=True, timeout=180
        )
    for mode in dict.fromkeys(args.suite or SUITES):
        exercise(args.device, mode, output)


if __name__ == "__main__":
    main()
