#include "rr_arbiter_ca.h"

namespace npu_perf {

RrArbiterCA::RrArbiterCA(sc_core::sc_module_name name) : sc_module(name) {
    SC_METHOD(tick);
    sensitive << clk.pos();
    dont_initialize();

    SC_METHOD(drive_outputs);
    sensitive << rst_n << req0_valid << req1_valid << out_ready << state_changed_;
}

RrArbiterCA::Decision RrArbiterCA::decide() const {
    Decision decision;
    if (!rst_n.read()) {
        return decision;
    }

    if (!queue_.empty()) {
        const bool wanted_source = held_source_.value_or(preferred_source_);
        decision.selected = 0;
        for (std::size_t i = 0; i < queue_.size(); ++i) {
            if (queue_[i].source == wanted_source) {
                decision.selected = i;
                break;
            }
        }
        decision.pop = out_ready.read();
    }

    const auto free_slots = queue_capacity - queue_.size() + decision.pop;
    decision.req0_ready = free_slots == queue_capacity ||
                          (free_slots == 1 && (!req1_valid.read() || !preferred_source_));
    decision.req1_ready = free_slots == queue_capacity ||
                          (free_slots == 1 && (!req0_valid.read() || preferred_source_));
    return decision;
}

void RrArbiterCA::tick() {
    if (!rst_n.read()) {
        queue_.clear();
        preferred_source_ = true;
        held_source_.reset();
    } else {
        const auto decision = decide();
        if (decision.selected) {
            const auto index = *decision.selected;
            const auto source = queue_[index].source;
            if (decision.pop) {
                queue_.erase(queue_.begin() + index);
                preferred_source_ = !source;
                held_source_.reset();
            } else {
                held_source_ = source;
            }
        }

        if (req0_valid.read() && decision.req0_ready) {
            queue_.push_back({false, req0_id.read()});
        }
        if (req1_valid.read() && decision.req1_ready) {
            queue_.push_back({true, req1_id.read()});
        }
    }
    state_changed_.notify(sc_core::SC_ZERO_TIME);
}

void RrArbiterCA::drive_outputs() {
    const auto decision = decide();
    req0_ready.write(decision.req0_ready);
    req1_ready.write(decision.req1_ready);
    out_valid.write(decision.selected.has_value());
    const auto request = decision.selected ? queue_[*decision.selected] : Request{false, 0};
    out_source.write(request.source);
    out_id.write(request.id);
    occupancy.write(rst_n.read() ? queue_.size() : 0);
}

}  // namespace npu_perf
