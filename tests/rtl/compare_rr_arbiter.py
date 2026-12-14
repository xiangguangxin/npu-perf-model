"""Check the two-source Round-Robin arbiter against an independent FIFO scoreboard."""

from collections import deque
from random import Random

from trace_compare import run_suite


def drive(req0=None, req1=None, *, ready=True, reset=False):
    return (int(not reset), int(req0 is not None), req0 or 0,
            int(req1 is not None), req1 or 0, int(ready))


class Scoreboard:
    def __init__(self):
        self.pending = (deque(), deque())
        self.preferred = 1
        self.held = None

    def step(self, cycle, inputs):
        running, valid0, id0, valid1, id1, out_ready = inputs
        if not running:
            self.pending[0].clear()
            self.pending[1].clear()
            self.preferred = 1
            self.held = None
            return (cycle, 0, 0, 0, 0, 0, 0)

        occupancy = sum(map(len, self.pending))
        source = self.held if self.held is not None else self.preferred
        if not self.pending[source]:
            source = 1 - source
        out_valid = bool(occupancy)
        out_id = self.pending[source][0] if out_valid else 0
        if out_valid and out_ready:
            self.pending[source].popleft()
            next_preferred = 1 - source
            self.held = None
        else:
            next_preferred = self.preferred
            if out_valid:
                self.held = source

        free = 2 - sum(map(len, self.pending))
        if free == 2:
            ready0 = ready1 = True
        elif free == 1:
            ready0 = not valid1 or self.preferred == 0
            ready1 = not valid0 or self.preferred == 1
        else:
            ready0 = ready1 = False
        if valid0 and ready0:
            self.pending[0].append(id0)
        if valid1 and ready1:
            self.pending[1].append(id1)
        self.preferred = next_preferred
        return (cycle, int(ready0), int(ready1), int(out_valid), source if out_valid else 0,
                out_id, occupancy)


def expected_trace(stimulus):
    reference = Scoreboard()
    for cycle, inputs in enumerate(stimulus):
        yield reference.step(cycle, inputs)


def randomized_stimulus():
    random = Random(29)
    reference = Scoreboard()
    stimulus = [drive(reset=True)]
    pending = [None, None]
    for cycle in range(1, 261):
        if cycle <= 256:
            for source in (0, 1):
                if pending[source] is None and random.randrange(4) != 0:
                    pending[source] = random.randrange(256)
        # Hold the same request until accepted. The last four cycles drain the queues.
        inputs = drive(*pending, ready=cycle > 256 or random.randrange(4) != 0)
        stimulus.append(inputs)
        output = reference.step(cycle, inputs)
        for source in (0, 1):
            if output[1 + source]:
                pending[source] = None
    if any(request is not None for request in pending) or any(reference.pending):
        raise ValueError("random traffic did not drain")
    return stimulus


RESET = drive(reset=True)
IDLE = drive()
CASES = {
    "single_source_fifo": [RESET, drive(0), drive(255), drive(33), IDLE, IDLE],
    "round_robin_full_queue_refill": [RESET, drive(10, 20), drive(11, 21), drive(11, 22),
                                     drive(None, 22), IDLE, IDLE, IDLE],
    "backpressure_with_late_contender": [RESET, drive(10, ready=False), drive(None, 20, ready=False),
                                         drive(11, 21, ready=False), drive(11, 21), drive(11),
                                         IDLE, IDLE, IDLE],
    "reset_with_held_grant": [RESET, drive(10, 20), drive(ready=False), RESET,
                              drive(11, 21), IDLE, IDLE, IDLE],
    "seeded_traffic": randomized_stimulus(),
}
FIELDS = ("cycle", "req0_ready", "req1_ready", "out_valid", "out_source", "out_id", "occupancy")


if __name__ == "__main__":
    run_suite(__doc__, "rr_arbiter_tb", ("rtl/interconnect/rr_arbiter_2x1.v", "tests/rtl/rr_arbiter_tb.v"),
              CASES, FIELDS, expected_trace)
