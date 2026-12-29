"""Check the immediate field and low-nibble-first UART packing."""
from test_relu import compile_instruction, machine_code_to_uart_packets

for x in range(-128, 128):
    raw = x & 255
    for literal in (str(x), f"0x{raw:02X}", f"8'h{raw:02x}"):
        word = compile_instruction(f"MOV R250 {literal}")
        assert len(word) == 32
        assert int(word[16:24], 2) == raw, literal
        packets = machine_code_to_uart_packets(word)
        assert [p[0] for p in packets] == list("12345678")
        assert int("".join(p[1] for p in reversed(packets)), 16) == int(word, 2)
print("PASS: 256 inputs x 3 spellings")
