#pragma once

#include <cstddef>
#include <deque>
#include <optional>
#include <systemc>

namespace npu_perf {

// Cycle-accurate model of the reference two-source arbiter and its shared queue.
class RrArbiterCA : public sc_core::sc_module {
public:
    using RequestId = sc_dt::sc_uint<8>;
    using Occupancy = sc_dt::sc_uint<2>;

    sc_core::sc_in<bool> clk{"clk"}, rst_n{"rst_n"};
    sc_core::sc_in<bool> req0_valid{"req0_valid"}, req1_valid{"req1_valid"};
    sc_core::sc_out<bool> req0_ready{"req0_ready"}, req1_ready{"req1_ready"};
    sc_core::sc_in<RequestId> req0_id{"req0_id"}, req1_id{"req1_id"};
    sc_core::sc_in<bool> out_ready{"out_ready"};
    sc_core::sc_out<bool> out_valid{"out_valid"}, out_source{"out_source"};
    sc_core::sc_out<RequestId> out_id{"out_id"};
    sc_core::sc_out<Occupancy> occupancy{"occupancy"};

    SC_HAS_PROCESS(RrArbiterCA);
    explicit RrArbiterCA(sc_core::sc_module_name name);

private:
    struct Request {
        bool source;
        RequestId id;
    };

    struct Decision {
        std::optional<std::size_t> selected;
        bool pop = false;
        bool req0_ready = false;
        bool req1_ready = false;
    };

    static constexpr std::size_t queue_capacity = 2;
    std::deque<Request> queue_;
    bool preferred_source_ = true;
    std::optional<bool> held_source_;
    sc_core::sc_event state_changed_;

    Decision decide() const;
    void tick();
    void drive_outputs();
};

}  // namespace npu_perf
