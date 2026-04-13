import re

OPCODE_TABLE = { # From Appendix
    'LDA': '00', 'LDX': '08', 'LDL': '14',
    'STA': '0C', 'STX': '10', 'STL': '18',
    'LDCH': '50', 'STCH': '54',
    'ADD': '18', 'SUB': '1C', 'MUL': '20', 'DIV': '24',
    'COMP': '28', 'J': '3C', 'JEQ': '30', 'JGT': '34', 'JLT': '38',
    'JSUB': '48', 'RSUB': '4C',
                'TIX': '2C', 'TD': 'E0', 'RD': 'D8', 'WD': 'DC'
}

# Assembler directives
ASM_DIRECTIVES = ['START', 'END', 'BYTE', 'WORD', 'RESW', 'RESB']

def parse_line(line):
    """Parse a line into label, opcode, operand"""
    line = line.strip()
    if not line or line.startswith('.'): # This ignores comments
        return None, None, None

    # Remove comments
    # line = re.split(r'\s+', line, maxsplit=3)[0] if ';' not in line else re.split(r'[;\s]+', line, maxsplit=3)[0]
    parts = re.split(r'\s+', line.strip(), maxsplit=3)
    
    if len(parts) == 3: # with label
        return parts[0], parts[1], parts[2]
    elif len(parts) == 2: # without label
        return None, parts[0], parts[1]
    elif len(parts) == 1: # no operand
        return None, parts[0], None
    else:
        return None, None, None

def hex4(n):
    """Convert number to 4-digit hex string"""
    return f"{n:04X}"

def first_pass(program_lines):
    """First pass: build symbol table and determine addresses"""
    symtab = {}
    locctr = 0
    program_name = ""
    start_line = program_lines[0]
    label, opcode, operand = parse_line(start_line)

    if opcode == 'START':
        program_name = label
        try:
            locctr = int(operand, 16)  # Gets the address from the operand if it exists
            if label:
                symtab[label] = hex4(locctr) # Add label to symbol table To be used in E record
        except:
            locctr = 0
        program_lines = program_lines[1:]  # Removes the start line
    else:
        locctr = 0

    intermediate = [] # Intermediate file contents
    intermediate.append(f"{hex4(locctr)}\t{start_line.strip()}")

    for line in program_lines:
        original_line = line.strip() # Removes extra spaces on the sides
        label, opcode, operand = parse_line(line)

        if label:
            if label in symtab:
                print(f"Error: Duplicate symbol {label}")
                exit(1)
            symtab[label] = hex4(locctr)

        if opcode == 'BYTE':
            if operand.startswith('C'):
                # Character constant: C'HELLO' -> len in bytes
                length = len(operand[2:-1])  # Exclude C' and ' # Length in Bytes
                locctr += length
            elif operand.startswith('X'):
                length = (len(operand[2:-1]) + 1) // 2  # Hex pairs
                locctr += length
        elif opcode == 'WORD':
            locctr += 3
        elif opcode == 'RESB':
            locctr += int(operand)
        elif opcode == 'RESW':
            locctr += 3 * int(operand)
        elif opcode == 'END':
            pass # Gets out of the function
        else:
            # Regular instruction
            if opcode in OPCODE_TABLE:
                locctr += 3
            else:
                print(f"Error: Invalid opcode {opcode}")
                exit(1)

        intermediate.append(f"{hex4(locctr)}\t{original_line}")

    return symtab, locctr, intermediate, program_name

def second_pass(program_lines, symtab):
    """Second pass: generate object code"""
    object_code = []
    locctr = 0
    start_line = program_lines[0]
    _, opcode, operand = parse_line(start_line)
    starting_addr = ""

    if opcode == 'START':
        locctr = int(operand, 16) if operand else 0
        program_lines = program_lines[1:]
    else:
        locctr = 0

    program_started = True
    text_record = ""
    text_record_start = None
    max_record_length = 30  # Max 30 bytes per text record

    for line in program_lines:
        original_line = line.strip()
        _, opcode, operand = parse_line(line)

        if opcode == 'END':
            # Finalize last text record
            if text_record:
                length = len(text_record) // 2
                object_code.append(f"T^{hex4(text_record_start)}^{length:02X}^{text_record}")
            # Add end record
            entry_point = symtab.get(operand, '0000') if operand else ''
            object_code.append(f"E^{entry_point}")
            break

        if opcode == 'BYTE':
            value = ""
            if operand.startswith('C'):
                chars = operand[2:-1]
                value = ''.join(f"{ord(c):02X}" for c in chars)
            elif operand.startswith('X'):
                value = operand[2:-1]
                if len(value) % 2 != 0:
                    value += '0'  # pad if odd
            if len(text_record) + len(value) > max_record_length * 2:
                # Flush current record
                if text_record:
                    length = len(text_record) // 2
                    object_code.append(f"T^{hex4(text_record_start)}^{length:02X}^{text_record}")
                text_record = value
                text_record_start = locctr
            else:
                if not text_record:
                    text_record_start = locctr
                text_record += value
            locctr += len(value) // 2

        elif opcode == 'WORD':
            try:
                val = int(operand)
                word_hex = f"{val:06X}"[-6:]  # 3 bytes, rightmost 6 hex digits
            except:
                # If symbol, use its address
                word_hex = symtab.get(operand, "000000")[-6:]
                word_hex = word_hex + "00" if len(word_hex) == 4 else word_hex  # pad to 6
                word_hex = word_hex[-6:]

            if len(text_record) + 6 > max_record_length * 2:
                length = len(text_record) // 2
                object_code.append(f"T^{hex4(text_record_start)}^{length:02X}^{text_record}")
                text_record = word_hex
                text_record_start = locctr
            else:
                if not text_record:
                    text_record_start = locctr
                text_record += word_hex
            locctr += 3

        elif opcode in ['RESB', 'RESW']:
            # No object code, but update locctr
            if text_record:
                length = len(text_record) // 2
                object_code.append(f"T^{hex4(text_record_start)}^{length:02X}^{text_record}")
                text_record = ""
            if opcode == 'RESB':
                locctr += int(operand)
            else: # RESW
                locctr += 3 * int(operand)
        else:
            # Regular instruction
            if opcode in OPCODE_TABLE:
                op = OPCODE_TABLE[opcode]
                addr = "0000"
                if operand:
                    if operand.endswith(',X'): # Index addressing
                        operand = operand[:-2]
                        # Indexed addressing: add 8000 to address
                        addr = symtab.get(operand, "0000") # Get operand OR 0000
                        addr = f"{int(addr, 16) + 0x8000:04X}"[-4:]
                    else:
                        addr = symtab.get(operand, "0000")
                else:
                    addr = "0000"
                machine_code = op + addr
                if len(text_record) + 6 > max_record_length * 2:
                    if text_record:
                        length = len(text_record) // 2
                        object_code.append(f"T^{hex4(text_record_start)}^{length:02X}^{text_record}")
                    text_record = machine_code
                    text_record_start = locctr
                else:
                    if not text_record:
                        text_record_start = locctr
                    text_record += machine_code
                locctr += 3
            else:
                print(f"Unknown opcode: {opcode}")
                exit(1)

    return object_code

def main():
    # Read input file
    filename = input("Enter assembly file name: ").strip()
    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print("File not found!")
        return

    # First Pass
    print("\n=== FIRST PASS ===")
    symtab, final_loc, intermediate, prog_name = first_pass(lines)

    print("\nIntermediate File:")
    for line in intermediate:
        print(line)

    print("\nSymbol Table:")
    for label, addr in sorted(symtab.items()):
        print(f"{label}\t{addr}")

    print(f"\nProgram Length: {hex(final_loc - int(intermediate[0].split()[0], 16))}")

    # Second Pass
    print("\n=== SECOND PASS ===")
    object_program = second_pass(lines, symtab)

    print("\nObject Program (in SIC format):")
    header = f"H^{prog_name}^{intermediate[0].split()[0]}^{final_loc - int(intermediate[0].split()[0], 16):06X}"
    print(header)
    for record in object_program:
        print(record)

    # Optional: Save to file
    save = input("\nSave object code to file? (y/n): ").strip().lower()
    if save == 'y':
        out_filename = filename.replace('.asm', '.obj') if filename.endswith('.asm') else filename + '.obj'
        with open(out_filename, 'w') as f:
            f.write(header + '\n')
            for record in object_program:
                f.write(record + '\n')
        print(f"Object code saved to {out_filename}")

if __name__ == "__main__":
    main()
