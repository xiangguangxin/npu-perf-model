"""Shared test runner for pre-edge SystemC and RTL interface traces."""

import argparse
from pathlib import Path
import subprocess
import tempfile


def compare(case, label, stimulus, fields, wanted, actual):
    for index, (expected, observed) in enumerate(zip(wanted, actual)):
        if expected != observed:
            changes = [f"{field}: expected {left}, got {right}"
                       for field, left, right in zip(fields, expected, observed) if left != right]
            raise ValueError(f"{case}: {label}, first difference at cycle {index}\n"
                             f"  {', '.join(changes)}\n  stimulus: {stimulus[index]}")
    if len(wanted) != len(actual):
        raise ValueError(f"{case}: {label}, first missing or extra row at cycle "
                         f"{min(len(wanted), len(actual))} ({len(wanted)} vs {len(actual)} rows)")


def run_trace(command, fields):
    result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=30)
    trace = []
    for line in result.stdout.splitlines():
        values = line.split()
        if len(values) != len(fields):
            raise ValueError(f"unexpected trace row from {command[0]}: {line!r}")
        try:
            trace.append(tuple(map(int, values)))
        except ValueError as error:
            raise ValueError(f"invalid trace row from {command[0]}: {line!r}") from error
    return trace


def run_suite(description, testbench, sources, cases, fields, expected_trace):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("iverilog")
    parser.add_argument("vvp")
    parser.add_argument("systemc_trace")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[2]

    try:
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            executable = directory / f"{testbench}.vvp"
            subprocess.run([args.iverilog, "-g2012", "-s", testbench, "-o", str(executable),
                            *(str(repo / source) for source in sources)], check=True, timeout=30)
            for case, stimulus in cases.items():
                path = directory / f"{case}.txt"
                path.write_text("".join(" ".join(map(str, row)) + "\n" for row in stimulus),
                                encoding="ascii")
                rtl = run_trace([args.vvp, str(executable), f"+stimulus={path}"], fields)
                systemc = run_trace([args.systemc_trace, str(path)], fields)
                compare(case, "SystemC vs RTL", stimulus, fields, rtl, systemc)
                compare(case, "RTL vs scoreboard", stimulus, fields, list(expected_trace(stimulus)), rtl)
                print(f"PASS {case}: {len(stimulus)} cycles")
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"{error}\n{error.stdout or ''}{error.stderr or ''}")
    except (OSError, subprocess.TimeoutExpired, ValueError) as error:
        parser.exit(1, f"{error}\n")
