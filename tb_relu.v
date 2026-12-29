`timescale 1ns/1ps
module tb_relu;
    reg clk = 0, rst = 0, run = 0, en = 0;
    reg [7:0] data = 0;
    wire [7:0] out;
    integer i;
    relu_accelerator dut(clk, rst, run, data, en, out);
    always #5 clk = ~clk;

    task check;
        input [7:0] expected;
        begin
            #1;
            if (out !== expected)
                $fatal(1, "input=%h expected=%h got=%h", data, expected, out);
        end
    endtask

    initial begin
        #1 rst = 1;
        check(0);
        @(negedge clk);
        rst = 0; run = 1; en = 1;
        for (i = -128; i < 128; i = i + 1) begin
            data = i[7:0];
            @(posedge clk);
            check(i < 0 ? 8'd0 : i[7:0]);
            @(negedge clk);
        end
        data = 8'hff; run = 0;
        @(posedge clk); check(127);
        @(negedge clk); run = 1; en = 0;
        @(posedge clk); check(127);
        #1 rst = 1; check(0);
        $display("PASS: 256 inputs, hold and asynchronous reset");
        $finish;
    end
endmodule
