`timescale 1ns/1ps

module pe_array_tb;
    reg clk = 0;
    reg rst_n, weight_valid, in_valid, out_ready;
    reg signed [7:0] w00, w01, w10, w11, a0, a1;
    wire weight_ready, in_ready, out_valid;
    wire signed [16:0] c0, c1;

    pe_array_2x2 dut (
        .clk(clk), .rst_n(rst_n),
        .weight_valid(weight_valid), .weight_ready(weight_ready),
        .w00(w00), .w01(w01), .w10(w10), .w11(w11),
        .in_valid(in_valid), .in_ready(in_ready), .a0(a0), .a1(a1),
        .out_valid(out_valid), .out_ready(out_ready), .c0(c0), .c1(c1)
    );

    string stimulus_path;
    reg [8*128-1:0] line;
    integer stimulus, fields;
    integer cycle = 0;

    initial begin
        if (!$value$plusargs("stimulus=%s", stimulus_path))
            $fatal(1, "missing +stimulus=<path>");
        stimulus = $fopen(stimulus_path, "r");
        if (!stimulus)
            $fatal(1, "cannot open %s", stimulus_path);

        while ($fgets(line, stimulus) != 0) begin
            fields = $sscanf(line, "%d %d %d %d %d %d %d %d %d %d",
                             rst_n, weight_valid, w00, w01, w10, w11,
                             in_valid, a0, a1, out_ready);
            if (fields != 10)
                $fatal(1, "invalid stimulus at cycle %0d", cycle);

            // Observe settled interface values immediately before the rising edge.
            #1;
            $display("%0d %0d %0d %0d %0d %0d",
                     cycle, weight_ready, in_ready, out_valid, c0, c1);
            clk = 1;
            #1 clk = 0;
            cycle = cycle + 1;
        end
        $fclose(stimulus);
    end
endmodule
