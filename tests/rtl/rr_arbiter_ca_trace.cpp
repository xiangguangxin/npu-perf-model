#include "rr_arbiter_ca.h"

#include <fstream>
#include <iostream>

int sc_main(int argc, char* argv[]) {
    using namespace sc_core;
    using npu_perf::RrArbiterCA;

    if (argc != 2) {
        std::cerr << "usage: rr_arbiter_ca_trace <stimulus>\n";
        return 1;
    }
    std::ifstream stimulus(argv[1]);
    if (!stimulus) {
        std::cerr << "cannot open " << argv[1] << '\n';
        return 1;
    }

    sc_signal<bool> clk, rst_n, req0_valid, req1_valid, req0_ready, req1_ready;
    sc_signal<bool> out_valid, out_ready, out_source;
    sc_signal<RrArbiterCA::RequestId> req0_id, req1_id, out_id;
    sc_signal<RrArbiterCA::Occupancy> occupancy;
    RrArbiterCA dut("rr_arbiter");
    dut.clk(clk);
    dut.rst_n(rst_n);
    dut.req0_valid(req0_valid);
    dut.req0_ready(req0_ready);
    dut.req0_id(req0_id);
    dut.req1_valid(req1_valid);
    dut.req1_ready(req1_ready);
    dut.req1_id(req1_id);
    dut.out_valid(out_valid);
    dut.out_ready(out_ready);
    dut.out_source(out_source);
    dut.out_id(out_id);
    dut.occupancy(occupancy);

    for (unsigned cycle = 0; stimulus >> std::ws && !stimulus.eof(); ++cycle) {
        bool reset_released, valid0, valid1, ready;
        unsigned id0, id1;
        if (!(stimulus >> reset_released >> valid0 >> id0 >> valid1 >> id1 >> ready)) {
            std::cerr << "invalid stimulus at cycle " << cycle << '\n';
            return 1;
        }
        rst_n = reset_released;
        req0_valid = valid0;
        req0_id = id0;
        req1_valid = valid1;
        req1_id = id1;
        out_ready = ready;

        sc_start(1, SC_NS);
        std::cout << cycle << ' ' << req0_ready.read() << ' ' << req1_ready.read() << ' '
                  << out_valid.read() << ' ' << out_source.read() << ' ' << out_id.read().to_uint()
                  << ' ' << occupancy.read().to_uint() << '\n';
        clk = true;
        sc_start(1, SC_NS);
        clk = false;
    }
    return 0;
}
