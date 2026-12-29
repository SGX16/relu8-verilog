module verify(input clk, input rst, input run, input en, input signed [7:0] x);
    wire [7:0] y;
    reg [7:0] previous;
    reg valid = 0;
    relu_accelerator dut(clk, rst, run, x, en, y);
    always @(posedge clk) begin
        valid <= 1;
        previous <= rst ? 8'b0 : (run && en) ? (x < 0 ? 8'b0 : x) : y;
    end
    always @(*) begin
        if(rst) assert(y == 0);
        if(valid && !rst) assert(y == previous);
    end
endmodule
