# 八位 ReLU · 从补码到串口测试

[硬件模块](relu_accelerator.v) 在时钟上升沿采样八位补码。`run` 和 `relu_enable` 同时为高时，负数归零，非负数保持原值。任一使能关闭时保留上一次结果。高电平异步复位优先。

| 输入 | 十进制 | 使能时的输出 |
| --- | ---: | --- |
| 80 | -128 | 00 |
| FB | -5 | 00 |
| 00 | 0 | 00 |
| 0F | 15 | 0F |
| 7F | 127 | 7F |

## 分两层核对

使用 Icarus Verilog 运行 [testbench](tb_relu.v)，覆盖 256 个输入、两种保持条件和异步复位。

```sh
iverilog -g2012 -s tb_relu -o sim.vvp relu_accelerator.v tb_relu.v
vvp sim.vvp
```

使用 Python 3.9+ 检查课程 CPU 的指令编码，并生成串口字节序列。

```sh
python check_encoding.py
python test_relu.py
```

脚本中 R250 对应输入，R252 对应输出。选择 1 生成 +15 的用例，选择 2 生成 -5 的用例。脚本只打印报文。完整 CPU 和板卡串口逻辑需另行提供。

**一次容易漏掉的假通过**　参数转成大写后，原解析器无法识别 `0XFB`，把立即数错误地写成了零。零经过 ReLU 也会输出零。现在先验证 MOV 指令中的立即数，再核对十进制、十六进制和 Verilog 字面量的串口编码。

## 用 Yosys 核对寄存器行为

[有界检查](relu-check.v) 将当前输出与上一拍的有符号比较结果或保持值对照，同时断言复位时输出为零。

```sh
yosys -p 'read_verilog -formal relu_accelerator.v relu-check.v; prep -top verify -flatten; async2sync; chformal -lower; opt; sat -seq 3 -prove-asserts -verify'
```

在 Yosys 0.72 上完成三步检查，未找到反例。该检查覆盖离散时钟步上的功能行为，不能代替板级时序测试。
