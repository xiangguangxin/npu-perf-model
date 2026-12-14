#include "pe_array_ca.h"

namespace npu_perf {

PeArrayCA::PeArrayCA(sc_core::sc_module_name name) : sc_module(name) {
    SC_METHOD(tick);
    sensitive << clk.pos();
    dont_initialize();

    SC_METHOD(drive_outputs);
    sensitive << rst_n << weight_valid << out_ready << state_changed_;
}

bool PeArrayCA::empty() const {
    return !valid_[0] && !valid_[1] && !valid_[2];
}

bool PeArrayCA::can_advance() const {
    return !valid_[2] || out_ready.read();
}

void PeArrayCA::tick() {
    if (!rst_n.read()) {
        weights_loaded_ = false;
        valid_[0] = valid_[1] = valid_[2] = false;
    } else {
        const bool accept_row = weights_loaded_ && in_valid.read() && !weight_valid.read();
        if (weight_valid.read() && empty()) {
            weight00_ = w00.read().to_int();
            weight01_ = w01.read().to_int();
            weight10_ = w10.read().to_int();
            weight11_ = w11.read().to_int();
            weights_loaded_ = true;
        }

        if (can_advance()) {
            for (int stage = 2; stage > 0; --stage) {
                valid_[stage] = valid_[stage - 1];
                if (valid_[stage]) {
                    rows_[stage] = rows_[stage - 1];
                }
            }
            valid_[0] = accept_row;
            if (accept_row) {
                // Evaluate the dot products on acceptance and delay the row by the
                // three visible pipeline stages. Internal PE partial sums stay abstract.
                const auto x0 = a0.read().to_int();
                const auto x1 = a1.read().to_int();
                rows_[0] = {x0 * weight00_ + x1 * weight10_, x0 * weight01_ + x1 * weight11_};
            }
        }
    }
    state_changed_.notify(sc_core::SC_ZERO_TIME);
}

void PeArrayCA::drive_outputs() {
    const bool running = rst_n.read();
    const bool output_available = running && valid_[2];
    weight_ready.write(running && empty());
    in_ready.write(running && weights_loaded_ && can_advance() && !weight_valid.read());
    out_valid.write(output_available);
    c0.write(output_available ? rows_[2].c0 : 0);
    c1.write(output_available ? rows_[2].c1 : 0);
}

}  // namespace npu_perf
