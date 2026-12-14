#pragma once

#include <cstdint>
#include <systemc>

namespace npu_perf {

// Cycle-accurate model of rtl/pe_array/pe_array_2x2.v at its row interface.
class PeArrayCA : public sc_core::sc_module {
public:
    using Operand = sc_dt::sc_int<8>;
    using Result = sc_dt::sc_int<17>;

    sc_core::sc_in<bool> clk{"clk"}, rst_n{"rst_n"};
    sc_core::sc_in<bool> weight_valid{"weight_valid"};
    sc_core::sc_out<bool> weight_ready{"weight_ready"};
    sc_core::sc_in<Operand> w00{"w00"}, w01{"w01"}, w10{"w10"}, w11{"w11"};
    sc_core::sc_in<bool> in_valid{"in_valid"};
    sc_core::sc_out<bool> in_ready{"in_ready"};
    sc_core::sc_in<Operand> a0{"a0"}, a1{"a1"};
    sc_core::sc_out<bool> out_valid{"out_valid"};
    sc_core::sc_in<bool> out_ready{"out_ready"};
    sc_core::sc_out<Result> c0{"c0"}, c1{"c1"};

    SC_HAS_PROCESS(PeArrayCA);
    explicit PeArrayCA(sc_core::sc_module_name name);

private:
    struct Row {
        std::int32_t c0 = 0;
        std::int32_t c1 = 0;
    };

    bool weights_loaded_ = false;
    std::int32_t weight00_ = 0, weight01_ = 0, weight10_ = 0, weight11_ = 0;
    bool valid_[3] = {};
    Row rows_[3];
    sc_core::sc_event state_changed_;

    bool empty() const;
    bool can_advance() const;
    void tick();
    void drive_outputs();
};

}  // namespace npu_perf
