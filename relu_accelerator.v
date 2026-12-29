`timescale 1ns/1ps
module relu_accelerator(
    input clk,
    input rst,
    input run,
    input [7:0] input_data,     // 输入数据（有符号）
    input relu_enable,          // ReLU使能信号
    output reg [7:0] output_data // 输出数据（无符号）
);

    // ReLU运算：小于0输出0，大于等于0保持不变
    always @(posedge clk or posedge rst) begin
        if (rst) begin
            output_data <= 8'd0;
        end else if (run && relu_enable) begin
            // 判断输入是否为负数（有符号数的最高位为1）
            if (input_data[7] == 1'b1) begin
                // 负数，输出0
                output_data <= 8'd0;
            end else begin
                // 非负数，原样输出
                output_data <= input_data;
            end
        end
    end
    
    // 可选：添加组合逻辑输出用于实时监控
    wire [7:0] relu_comb_output;
    assign relu_comb_output = (input_data[7] == 1'b1) ? 8'd0 : input_data;

endmodule
