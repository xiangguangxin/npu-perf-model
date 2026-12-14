"""Compare pre-edge interface traces from RTL and SystemC against a row scoreboard."""

import argparse
from collections import deque
from pathlib import Path
import subprocess
import tempfile


def drive(*, reset=False, weights=None, row=None, ready=True):
    return (int(not reset), int(weights is not None), *(weights or (0, 0, 0, 0)),
            int(row is not None), *(row or (0, 0)), int(ready))


IDLE = drive()
RESET = drive(reset=True)
LOAD = drive(weights=(1, -2, 3, 4))
RELOAD = drive(weights=(-128, 127, -128, 127))
CASES = {
    "single_tile": ([RESET, LOAD, drive(row=(1, 2)), IDLE, drive(row=(3, 4))]
                    + [IDLE] * 4),
    "consecutive_tiles": ([RESET, LOAD]
                          + [drive(row=(i, -i)) for i in range(1, 5)] + [IDLE] * 4),
    "output_backpressure": ([RESET, LOAD, drive(row=(1, 2)), drive(row=(3, 4)),
                             drive(row=(5, 6)), drive(row=(7, 8), ready=False),
                             drive(row=(7, 8), ready=False), drive(row=(7, 8)),
                             drive(row=(9, 10))] + [IDLE] * 4),
    "weight_reload": ([RESET, LOAD, drive(row=(3, 4))] + [RELOAD] * 4
                      + [drive(row=(-128, -128)), drive(row=(127, 127))] + [IDLE] * 4),
    "reset_with_pending_work": ([RESET, LOAD, drive(row=(3, 4)), RESET,
                                 drive(row=(5, 6)), drive(weights=(1, -2, 3, 4), row=(5, 6)),
                                 drive(row=(5, 6))] + [IDLE] * 4),
}
FIELDS = ("cycle", "weight_ready", "in_ready", "out_valid", "c0", "c1")


def expected_trace(stimulus):
    weights = None
    pending = deque()
    for cycle, inputs in enumerate(stimulus):
        running, weight_valid, w00, w01, w10, w11, in_valid, a0, a1, out_ready = inputs
        if not running:
            weights = None
            pending.clear()
            yield (cycle, 0, 0, 0, 0, 0)
            continue

        weight_ready = not pending
        out_valid = bool(pending and pending[0][0] <= cycle)
        stalled = out_valid and not out_ready
        in_ready = weights is not None and not stalled and not weight_valid
        result = pending[0][1] if out_valid else (0, 0)
        yield (cycle, int(weight_ready), int(in_ready), int(out_valid), *result)

        if weight_valid and weight_ready:
            weights = (w00, w01, w10, w11)
        if stalled:
            pending = deque((due + 1, value) for due, value in pending)
        elif out_valid:
            pending.popleft()
        if in_valid and in_ready:
            u00, u01, u10, u11 = weights
            pending.append((cycle + 3, (a0 * u00 + a1 * u10, a0 * u01 + a1 * u11)))


def compare(case, label, stimulus, wanted, actual):
    for index, (expected, observed) in enumerate(zip(wanted, actual)):
        if expected != observed:
            changes = [f"{field}: expected {left}, got {right}"
                       for field, left, right in zip(FIELDS, expected, observed) if left != right]
            raise ValueError(f"{case}: {label}, first difference at cycle {index}\n"
                             f"  {', '.join(changes)}\n  stimulus: {stimulus[index]}")
    if len(wanted) != len(actual):
        raise ValueError(f"{case}: {label}, first missing or extra row at cycle "
                         f"{min(len(wanted), len(actual))} ({len(wanted)} vs {len(actual)} rows)")


def run_trace(command):
    result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=30)
    trace = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) != len(FIELDS):
            raise ValueError(f"unexpected trace row from {command[0]}: {line!r}")
        try:
            trace.append(tuple(map(int, fields)))
        except ValueError as error:
            raise ValueError(f"invalid trace row from {command[0]}: {line!r}") from error
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iverilog")
    parser.add_argument("vvp")
    parser.add_argument("systemc_trace")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]

    try:
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            executable = directory / "pe_array.vvp"
            subprocess.run([args.iverilog, "-g2012", "-s", "pe_array_tb", "-o", str(executable),
                            str(repo / "rtl/pe_array/pe_array_2x2.v"),
                            str(repo / "tests/rtl/pe_array_tb.v")], check=True, timeout=30)
            for case, stimulus in CASES.items():
                path = directory / f"{case}.txt"
                path.write_text("".join(" ".join(map(str, row)) + "\n" for row in stimulus),
                                encoding="ascii")
                rtl = run_trace([args.vvp, str(executable), f"+stimulus={path}"])
                systemc = run_trace([args.systemc_trace, str(path)])
                compare(case, "SystemC vs RTL", stimulus, rtl, systemc)
                compare(case, "RTL vs scoreboard", stimulus, list(expected_trace(stimulus)), rtl)
                print(f"PASS {case}: {len(stimulus)} cycles")
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"{error}\n{error.stdout or ''}{error.stderr or ''}")
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
