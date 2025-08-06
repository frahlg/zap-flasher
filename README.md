# Zap Flasher

ESP32-C3 firmware flashing tool that downloads the latest [srcful-zap-firmware](https://github.com/srcfl/srcful-zap-firmware) release and flashes it to an ESP32-C3 device.

## Features

- ✅ Automatically downloads the latest firmware from GitHub releases
- ✅ Auto-detects ESP32-C3 serial ports  
- ✅ Complete flash process (erase + flash bootloader, partitions, and firmware)
- ✅ Device verification and output reading
- ✅ Built with uv for fast dependency management

## Requirements

- Python 3.12+
- ESP32-C3 device connected via USB
- uv (for dependency management)

## Installation

```bash
git clone <this-repo>
cd zap-flasher
uv sync
```

## Usage

### Basic Usage (Recommended)
```bash
# Download latest firmware and flash to auto-detected ESP32-C3
uv run python main.py

# Or using the script entry point
uv run zap-flash
```

### Advanced Usage
```bash
# Specify serial port manually
uv run zap-flash --port /dev/ttyUSB0

# Skip firmware download (use existing build/firmware.bin)
uv run zap-flash --no-download

# Verify flash after writing
uv run zap-flash --verify

# List available serial ports
uv run zap-flash --list-ports

# Change baud rate
uv run zap-flash --baudrate 460800
```

## How It Works

1. **Download**: Fetches the latest `firmware.bin` from [srcful-zap-firmware releases](https://github.com/srcfl/srcful-zap-firmware/releases)
2. **Detect**: Auto-detects ESP32-C3 device on available serial ports
3. **Verify**: Confirms device connectivity and checks all required files
4. **Flash**: Erases and flashes:
   - `0x0`: bootloader.bin (ESP32-C3 bootloader)
   - `0x8000`: partitions.bin (partition table)
   - `0x10000`: firmware.bin (main application)
5. **Verify**: Reads device output to confirm successful boot

## File Structure

```
zap-flasher/
├── main.py           # Main flashing script
├── flasher.py        # Advanced multi-device flasher (legacy)
├── build/            # Flash files directory
│   ├── bootloader.bin
│   ├── partitions.bin
│   └── firmware.bin  # Downloaded automatically
├── pyproject.toml    # Project dependencies
└── README.md
```

## ESP32-C3 Flash Layout

| Address | File | Description |
|---------|------|-------------|
| 0x0 | bootloader.bin | ESP32-C3 bootloader |
| 0x8000 | partitions.bin | Partition table |
| 0x10000 | firmware.bin | Main application |

## Troubleshooting

### Device Not Detected
```bash
# List available ports
uv run zap-flash --list-ports

# Manually specify port
uv run zap-flash --port /dev/ttyUSB0  # Linux/macOS
uv run zap-flash --port COM3         # Windows
```

### Download Issues
```bash
# Use existing firmware.bin (skip download)
uv run zap-flash --no-download
```

### Flash Verification
```bash
# Enable flash verification (slower but more reliable)
uv run zap-flash --verify
```

## Dependencies

- `requests` - GitHub API and firmware download
- `pyserial` - Serial port communication  
- `esptool` - ESP32 flashing tool

## License

MIT License
