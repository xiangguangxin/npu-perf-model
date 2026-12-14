// Round-Robin selection from a shared two-entry request queue.
module rr_arbiter_2x1 (
    input wire clk,
    input wire rst_n,
    input wire req0_valid,
    output wire req0_ready,
    input wire [7:0] req0_id,
    input wire req1_valid,
    output wire req1_ready,
    input wire [7:0] req1_id,
    output wire out_valid,
    input wire out_ready,
    output wire out_source,
    output wire [7:0] out_id,
    output wire [1:0] occupancy
);
    reg [1:0] count, next_count;
    // Each entry holds {source, request_id}.
    reg [8:0] head_entry, tail_entry;
    reg [8:0] next_head, next_tail;
    reg preferred_source;
    reg held_selection, held_tail;

    wire prefer_tail = count == 2 && head_entry[8] != preferred_source
                                && tail_entry[8] == preferred_source;
    wire selected_tail = held_selection ? held_tail : prefer_tail;
    wire [8:0] selected_entry = selected_tail ? tail_entry : head_entry;
    assign out_valid = rst_n && count != 0;
    assign out_source = out_valid ? selected_entry[8] : 1'b0;
    assign out_id = out_valid ? selected_entry[7:0] : 8'd0;
    assign occupancy = rst_n ? count : 2'd0;

    wire pop = out_valid && out_ready;
    wire [1:0] remaining = count - {1'b0, pop};
    // A slot freed on this edge can take a new request on the same edge.
    assign req0_ready = rst_n && (remaining == 0 ||
                      (remaining == 1 && (!req1_valid || !preferred_source)));
    assign req1_ready = rst_n && (remaining == 0 ||
                      (remaining == 1 && (!req0_valid || preferred_source)));
    wire push0 = req0_valid && req0_ready;
    wire push1 = req1_valid && req1_ready;

    always @* begin
        next_head = head_entry;
        next_tail = tail_entry;
        next_count = remaining;
        if (pop && !selected_tail && count == 2)
            next_head = tail_entry;

        if (push0) begin
            if (next_count == 0)
                next_head = {1'b0, req0_id};
            else
                next_tail = {1'b0, req0_id};
            next_count = next_count + 1'b1;
        end
        if (push1) begin
            if (next_count == 0)
                next_head = {1'b1, req1_id};
            else
                next_tail = {1'b1, req1_id};
            next_count = next_count + 1'b1;
        end
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            count <= 0;
            head_entry <= 0;
            tail_entry <= 0;
            preferred_source <= 1'b1;
            held_selection <= 1'b0;
            held_tail <= 1'b0;
        end else begin
            count <= next_count;
            head_entry <= next_head;
            tail_entry <= next_tail;
            if (pop) begin
                preferred_source <= !selected_entry[8];
                held_selection <= 1'b0;
            end else if (out_valid) begin
                // Appends can proceed during a stall, so lock the selected entry.
                held_selection <= 1'b1;
                held_tail <= selected_tail;
            end
        end
    end
endmodule
