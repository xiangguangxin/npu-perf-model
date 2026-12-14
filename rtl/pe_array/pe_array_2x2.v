// Weight-stationary 2x2 array. One activation row in, one result row out.
module pe_array_2x2 (
    input wire clk,
    input wire rst_n,
    input wire weight_valid,
    output wire weight_ready,
    input wire signed [7:0] w00, w01, w10, w11,
    input wire in_valid,
    output wire in_ready,
    input wire signed [7:0] a0, a1,
    output wire out_valid,
    input wire out_ready,
    output wire signed [16:0] c0, c1
);
    reg weights_loaded;
    reg signed [7:0] weight00, weight01, weight10, weight11;

    reg first_valid, second_valid, result_valid;
    reg signed [7:0] first_a0, first_a1, second_a1;
    reg signed [16:0] first_p00, second_c0, second_p01;
    reg signed [16:0] result_c0, result_c1;

    wire advance = !result_valid || out_ready;
    assign weight_ready = rst_n && !first_valid && !second_valid && !result_valid;
    assign in_ready = rst_n && weights_loaded && advance && !weight_valid;
    assign out_valid = rst_n && result_valid;
    assign c0 = out_valid ? result_c0 : 17'sd0;
    assign c1 = out_valid ? result_c1 : 17'sd0;

    // A sum of two signed INT8 products can reach +32768.
    function signed [16:0] product;
        input signed [7:0] activation, weight;
        reg signed [15:0] value;
        begin
            value = activation * weight;
            product = {value[15], value};
        end
    endfunction

    always @(posedge clk) begin
        if (!rst_n) begin
            weights_loaded <= 1'b0;
            first_valid <= 1'b0;
            second_valid <= 1'b0;
            result_valid <= 1'b0;
        end else begin
            if (weight_valid && weight_ready) begin
                weight00 <= w00;
                weight01 <= w01;
                weight10 <= w10;
                weight11 <= w11;
                weights_loaded <= 1'b1;
            end

            if (advance) begin
                first_valid <= in_valid && in_ready;
                second_valid <= first_valid;
                result_valid <= second_valid;

                // PE(0,0) starts column 0 and forwards the activation right.
                if (in_valid && in_ready) begin
                    first_a0 <= a0;
                    first_a1 <= a1;
                    first_p00 <= product(a0, weight00);
                end

                // PE(1,0) completes column 0. PE(0,1) starts column 1.
                if (first_valid) begin
                    second_a1 <= first_a1;
                    second_c0 <= first_p00 + product(first_a1, weight10);
                    second_p01 <= product(first_a0, weight01);
                end

                // PE(1,1) completes column 1. Deliver the two columns together.
                if (second_valid) begin
                    result_c0 <= second_c0;
                    result_c1 <= second_p01 + product(second_a1, weight11);
                end
            end
        end
    end
endmodule
