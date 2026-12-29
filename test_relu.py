import sys

# ==============================================================================
# 1. 常量定义 (适配新架构，添加ReLU指令)
# ==============================================================================

# 指令集定义
CMD_GRP = {
    "NOP": "000",
    "ACC": "001",
    "JMP": "010",
    "EXT": "011",
    "MOV": "100",
    "CONV": "101",
}

# 子指令定义 (添加ReLU)
SUB_CMD = {
    # MOV
    "PUR": "000",
    # ACC
    "UAD": "000",  # 无符号加法
    "SAD": "001",  # 有符号加法
    "UMT": "010",
    "SMT": "011",
    # EXT (添加RELU)
    "LDR": "000",
    "STR": "001",
    "MUL": "010",
    "MAC": "011",
    "RELU": "101",
    # CONV
    "EXEC": "000",
}

# 串口控制指令 (添加读取Dout2)
UART_CTRL = {
    "RESET_ADDR": "01",  # 写地址清零
    "RESET_IP": "02",  # 复位系统
    "INC_ADDR": "04",  # 写地址+1
    "RUN_CPU": "08",  # 启动 CPU
    "READ_D0": "C0",  # [读取] Dout0 (R254)
    "READ_D1": "C1",  # [读取] Dout1 (R253)
    "READ_D2": "C2",  # [新增] 读取ReLU输出 (R252)
    "TX_SEND": "F0",  # [发送] 触发回传
}

# ==============================================================================
# 2. 编译器核心工具
# ==============================================================================


def to_bin(val_str, bits):
    """数值转二进制字符串"""
    text = str(val_str).strip().lower()
    if text.startswith(("0x", "8'h")):
        val = int(text.removeprefix("8'h"), 16)
    else:
        val = int(text)
    return format(val & ((1 << bits) - 1), f"0{bits}b")


def parse_arg(arg_str):
    """
    解析参数，适配新的寄存器映射:
    R0-R255
    Dout0 -> R254
    Dout1 -> R253
    Dout2 -> R252 (ReLU输出)
    ACC_L -> R251
    RELU_IN -> R250
    Flags -> R255
    """
    arg_str = str(arg_str).strip().upper()

    # 更新别名映射表
    alias_map = {
        "DOUT": 254,
        "DOUT0": 254,
        "DOUT1": 253,
        "DOUT2": 252,
        "RELU_OUT": 252,
        "ACC_L": 251,
        "R251": 251,
        "RELU_IN": 250,
        "R250": 250,
        "FLAGS": 255,
        "R255": 255,
    }

    # 检查别名
    if arg_str in alias_map:
        return "1", to_bin(alias_map[arg_str], 8)

    # 检查标准寄存器格式 (Rn)
    if arg_str.startswith("R"):
        try:
            reg_num = int(arg_str[1:])
            return "1", to_bin(reg_num, 8)
        except:
            pass

    # 默认为立即数
    return "0", to_bin(arg_str, 8)


def compile_instruction(line):
    """编译单行汇编 -> 32位机器码"""
    parts = line.strip().split()
    if not parts or line.startswith("#"):
        return None

    cmd = parts[0].upper()
    grp = CMD_GRP.get(cmd, "000")
    sub = "000"
    a1_t = "0"
    a1_v = "00000000"
    a2_t = "0"
    a2_v = "00000000"
    addr = "00000000"

    # 指令解析逻辑
    if cmd == "MOV":
        sub = SUB_CMD["PUR"]
        if len(parts) > 1:
            a1_t, a1_v = parse_arg(parts[1])
        if len(parts) > 2:
            a2_t, a2_v = parse_arg(parts[2])

    elif cmd == "ACC":
        sub_key = parts[1].upper()
        sub = SUB_CMD.get(sub_key, "000")
        if len(parts) > 2:
            a1_t, a1_v = parse_arg(parts[2])
        if len(parts) > 3:
            a2_t, a2_v = parse_arg(parts[3])

    elif cmd == "EXT":
        sub_key = parts[1].upper()
        sub = SUB_CMD.get(sub_key, "000")
        if len(parts) > 2:
            a1_t, a1_v = parse_arg(parts[2])
        if len(parts) > 3:
            a2_t, a2_v = parse_arg(parts[3])

    return grp + sub + a1_t + a1_v + a2_t + a2_v + addr


def machine_code_to_uart_packets(bin_code):
    """32位机器码 -> 1x-8x 串口包"""
    packets = []
    bin_code = bin_code.zfill(32)
    for i in range(8):
        end = 32 - (i * 4)
        start = end - 4
        val = int(bin_code[start:end], 2)
        packets.append(f"{i + 1}{format(val, 'X')}")
    return packets


# ==============================================================================
# 3. 生成ReLU测试程序
# ==============================================================================


def generate_relu_simple_test():
    """
    简化版ReLU测试：只测试正数15
    指令序列：
    1. MOV RELU_IN 15     # 将15写入R250
    2. EXT RELU RELU_OUT RELU_IN # 执行ReLU运算
    3. MOV DOUT0 RELU_OUT # 复制结果到Dout0
    """

    print("=" * 60)
    print("ReLU硬件加速器 - 简化测试")
    print("=" * 60)
    print("测试输入: 15 (正数)")
    print("预期输出: 15 (0x0F)")
    print("=" * 60)

    assembly_code = [
        "# ReLU测试程序",
        "MOV R250 15",  # 将15写入R250 (RELU_IN)
        "EXT RELU R252 R250",  # 执行ReLU，结果存入R252 (RELU_OUT)
        "MOV R254 R252",  # 复制结果到R254 (DOUT0)用于回传
    ]

    full_uart_sequence = []

    # 1. 系统初始化
    full_uart_sequence.append(UART_CTRL["RESET_IP"])
    full_uart_sequence.append(UART_CTRL["RESET_ADDR"])

    # 2. 编译并生成下载序列
    for idx, line in enumerate(assembly_code):
        if line.startswith("#"):
            print(line)
            continue

        bin_code = compile_instruction(line)
        if bin_code:
            packets = machine_code_to_uart_packets(bin_code)
            full_uart_sequence.extend(packets)
            full_uart_sequence.append(UART_CTRL["INC_ADDR"])
            print(f"[{idx}] {line:<25} -> {' '.join(packets)}")

    # 3. 启动CPU运行
    full_uart_sequence.append(UART_CTRL["RUN_CPU"])
    print(f"CMD: {UART_CTRL['RUN_CPU']} (CPU Start)")

    # 4. 请求回传结果（使用C0读取Dout0）
    full_uart_sequence.append(UART_CTRL["READ_D0"])
    print(f"CMD: {UART_CTRL['READ_D0']} (Select Dout0)")

    # 发送F0指令，触发回传
    full_uart_sequence.append(UART_CTRL["TX_SEND"])
    print(f"CMD: {UART_CTRL['TX_SEND']} (Trigger Send)")

    return full_uart_sequence


# ==============================================================================
# 4. 生成负数ReLU测试程序
# ==============================================================================
def generate_relu_negative_test():
    """
    负数测试：测试-5的ReLU运算
    -5的8位有符号补码表示：0xFB
    预期输出：0 (0x00)
    """

    print("=" * 60)
    print("ReLU负数测试")
    print("=" * 60)
    print("测试输入: -5 (二进制补码: 0xFB)")
    print("预期输出: 0 (0x00)")
    print("=" * 60)

    assembly_code = [
        "# ReLU负数测试程序",
        "MOV R250 0xFB",  # 将-5的补码写入R250
        "EXT RELU R252 R250",  # 执行ReLU运算
        "MOV R254 R252",  # 复制结果到Dout0
    ]

    full_uart_sequence = []

    # 1. 系统初始化
    full_uart_sequence.append(UART_CTRL["RESET_IP"])
    full_uart_sequence.append(UART_CTRL["RESET_ADDR"])

    # 2. 编译并生成下载序列
    for idx, line in enumerate(assembly_code):
        if line.startswith("#"):
            print(line)
            continue

        bin_code = compile_instruction(line)
        if bin_code:
            packets = machine_code_to_uart_packets(bin_code)
            full_uart_sequence.extend(packets)
            full_uart_sequence.append(UART_CTRL["INC_ADDR"])
            print(f"[{idx}] {line:<25} -> {' '.join(packets)}")

    # 3. 启动CPU运行
    full_uart_sequence.append(UART_CTRL["RUN_CPU"])
    print(f"CMD: {UART_CTRL['RUN_CPU']} (CPU Start)")

    # 4. 请求回传结果
    full_uart_sequence.append(UART_CTRL["READ_D0"])
    print(f"CMD: {UART_CTRL['READ_D0']} (Select Dout0)")

    # 发送F0指令，触发回传
    full_uart_sequence.append(UART_CTRL["TX_SEND"])
    print(f"CMD: {UART_CTRL['TX_SEND']} (Trigger Send)")

    return full_uart_sequence


# ==============================================================================
# 5. 主程序
# ==============================================================================

if __name__ == "__main__":
    print("ReLU硬件加速器测试")
    print("=" * 60)
    print("选择测试类型:")
    print("1. 正数测试 (15)")
    print("2. 负数测试 (-5)")

    choice = input("\n请选择 (1或2, 默认1): ").strip()

    if choice == "2":
        print("\n" + "=" * 60)
        print("执行负数测试...")
        uart_seq = generate_relu_negative_test()
    else:
        print("\n" + "=" * 60)
        print("执行正数测试...")
        uart_seq = generate_relu_simple_test()

    print("\n" + "=" * 60)
    print("完整串口序列:")
    print("=" * 60)
    print(" ".join(uart_seq))
    print("=" * 60)

    if choice == "2":
        print("\n负数测试预期结果:")
        print("如果ReLU工作正常，应该接收到: 00")
        print("如果接收到FB，说明ReLU没有将负数置0")
    else:
        print("\n正数测试预期结果:")
        print("如果ReLU工作正常，应该接收到: 0F")
