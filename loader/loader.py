# absolute_loader.py

def load_object_program(filename):
    """Load an object program from file using absolute loading."""
    
    # Simulate memory (we'll use a dictionary or list)
    memory = {}
    current_location = 0

    try:
        with open(filename, 'r') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        return

    # Parse each line
    for line in lines:
        line = line.strip()
        if not line:
            continue

        parts = line.split('^')
        record_type = parts[0]

        if record_type == 'H':
            # H^program_name^start_address^length
            prog_name = parts[1]
            start_addr = int(parts[2], 16)
            length = int(parts[3], 16)
            print(f"Loading program: {prog_name}")
            print(f"Start Address: {start_addr:06X}, Length: {length:06X}")

        elif record_type == 'T':
            # T^load_address^length^object_code
            load_addr = int(parts[1], 16)
            rec_length = int(parts[2], 16)
            hex_code = parts[3]

            hex_code = hex_code.removeprefix("0")
            hex_code = hex_code.removeprefix("00000")

            # Convert hex string to bytes
            byte_data = bytes.fromhex(hex_code)
            for i, byte in enumerate(byte_data):
                addr = load_addr + i
                memory[addr] = byte
                # Optional: print debug info
                # print(f"Storing {byte:02X} at {addr:04X}")

        elif record_type == 'E':
            # E^entry_point
            entry_point = int(parts[1], 16) if parts[1] != '' else 0
            print(f"Entry point: {entry_point:06X}")
            break  # Done reading

    # Simulate "jump to entry point"
    print("\n=== LOADING COMPLETE ===")
    print(f"Program loaded into memory from {min(memory.keys()):04X} to {max(memory.keys()):04X}")
    print(f"Jumping to entry point: {entry_point:06X}")

    # Optional: Show memory contents
    print("\nMemory Contents (first 10 words):")
    for addr in sorted(memory.keys())[:10]:
        value = memory[addr]
        print(f"{addr:04X}: {value:02X}")

    # Simulate CPU jump
    print(f"\nExecuting program at address {entry_point:06X}...")

# Main function
if __name__ == "__main__":
    filename = input("Enter object file name (e.g., copy.obj): ").strip()
    load_object_program(filename)
