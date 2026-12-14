`timescale 1ns/1ps

module rr_arbiter_tb;
    reg clk = 0;
    reg rst_n, req0_valid, req1_valid, out_ready;
    reg [7:0] req0_id, req1_id;
    wire req0_ready, req1_ready, out_valid, out_source;
    wire [7:0] out_id;
    wire [1:0] occupancy;

    rr_arbiter_2x1 dut (
        .clk(clk), .rst_n(rst_n),
        .req0_valid(req0_valid), .req0_ready(req0_ready), .req0_id(req0_id),
        .req1_valid(req1_valid), .req1_ready(req1_ready), .req1_id(req1_id),
        .out_valid(out_valid), .out_ready(out_ready), .out_source(out_source),
        .out_id(out_id), .occupancy(occupancy)
    );

    string stimulus_path;
    reg [8*128-1:0] line;
    integer stimulus;
    integer cycle = 0;

    initial begin
        if (!$value$plusargs("stimulus=%s", stimulus_path))
            $fatal(1, "missing +stimulus=<path>");
        stimulus = $fopen(stimulus_path, "r");
        if (!stimulus)
            $fatal(1, "cannot open %s", stimulus_path);

        while ($fgets(line, stimulus) != 0) begin
            if ($sscanf(line, "%d %d %d %d %d %d",
                        rst_n, req0_valid, req0_id, req1_valid, req1_id, out_ready) != 6)
                $fatal(1, "invalid stimulus at cycle %0d", cycle);
            #1;
            $display("%0d %0d %0d %0d %0d %0d %0d", cycle,
                     req0_ready, req1_ready, out_valid, out_source, out_id, occupancy);
            clk = 1;
            #1 clk = 0;
            cycle = cycle + 1;
        end
        $fclose(stimulus);
    end
endmodule
