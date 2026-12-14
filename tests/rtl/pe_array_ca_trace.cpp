#include "pe_array_ca.h"

#include <fstream>
#include <iostream>

int sc_main(int argc, char* argv[]) {
    using namespace sc_core;
    using npu_perf::PeArrayCA;

    if (argc != 2) {
        std::cerr << "usage: pe_array_ca_trace <stimulus>\n";
        return 1;
    }
    std::ifstream stimulus(argv[1]);
    if (!stimulus) {
        std::cerr << "cannot open " << argv[1] << '\n';
        return 1;
    }

    sc_signal<bool> clk, rst_n, weight_valid, weight_ready;
    sc_signal<bool> in_valid, in_ready, out_valid, out_ready;
    sc_signal<PeArrayCA::Operand> w00, w01, w10, w11, a0, a1;
    sc_signal<PeArrayCA::Result> c0, c1;
    PeArrayCA dut("pe_array");
    dut.clk(clk);
    dut.rst_n(rst_n);
    dut.weight_valid(weight_valid);
    dut.weight_ready(weight_ready);
    dut.w00(w00);
    dut.w01(w01);
    dut.w10(w10);
    dut.w11(w11);
    dut.in_valid(in_valid);
    dut.in_ready(in_ready);
    dut.a0(a0);
    dut.a1(a1);
    dut.out_valid(out_valid);
    dut.out_ready(out_ready);
    dut.c0(c0);
    dut.c1(c1);

    for (unsigned cycle = 0; stimulus >> std::ws && !stimulus.eof(); ++cycle) {
        bool reset_released, load_weights, row_valid, row_ready;
        int weight00, weight01, weight10, weight11, x0, x1;
        if (!(stimulus >> reset_released >> load_weights >> weight00 >> weight01 >>
              weight10 >> weight11 >> row_valid >> x0 >> x1 >> row_ready)) {
            std::cerr << "invalid stimulus at cycle " << cycle << '\n';
            return 1;
        }
        rst_n = reset_released;
        weight_valid = load_weights;
        w00 = weight00;
        w01 = weight01;
        w10 = weight10;
        w11 = weight11;
        in_valid = row_valid;
        a0 = x0;
        a1 = x1;
        out_ready = row_ready;

        sc_start(1, SC_NS);
        std::cout << cycle << ' ' << weight_ready.read() << ' ' << in_ready.read() << ' '
                  << out_valid.read() << ' ' << c0.read().to_int() << ' ' << c1.read().to_int() << '\n';
        clk = true;
        sc_start(1, SC_NS);
        clk = false;
    }
    return 0;
}
