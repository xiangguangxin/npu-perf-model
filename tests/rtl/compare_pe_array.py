"""Compare pre-edge interface traces from RTL and SystemC against a row scoreboard."""

from collections import deque

from trace_compare import run_suite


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


if __name__ == "__main__":
    run_suite(__doc__, "pe_array_tb", ("rtl/pe_array/pe_array_2x2.v", "tests/rtl/pe_array_tb.v"),
              CASES, FIELDS, expected_trace)
