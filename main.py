#!/usr/bin/env python3
"""
Zap Flasher - ESP32-C3 Firmware Flashing Tool

Downloads the latest firmware from https://github.com/srcfl/srcful-zap-firmware/releases
and flashes it to an ESP32-C3 device.

Usage:
    python main.py [--port /dev/ttyUSB0] [--no-download] [--verify]
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional
import requests

try:
    import serial.tools.list_ports
    from serial.serialutil import SerialException
    import serial
except ImportError:
    sys.exit("Error: pyserial not properly installed. Run: uv add pyserial")


class ZapFlasher:
    def __init__(self, baudrate: int = 115200):
        self.baudrate = baudrate
        self.build_dir = Path("build")
        self.firmware_file = self.build_dir / "firmware.bin"
        self.bootloader_file = self.build_dir / "bootloader.bin" 
        self.partitions_file = self.build_dir / "partitions.bin"
        
        # ESP32-C3 specific flash addresses
        self.flash_files = {
            "0x0": str(self.bootloader_file),      # ESP32-C3 bootloader at 0x0
            "0x8000": str(self.partitions_file),   # Partition table
            "0x10000": str(self.firmware_file)     # Main application
        }
    
    def download_latest_firmware(self) -> bool:
        """Download the latest firmware release from GitHub"""
        try:
            print("Fetching latest release information...")
            
            # Get latest release info
            api_url = "https://api.github.com/repos/srcfl/srcful-zap-firmware/releases/latest"
            response = requests.get(api_url, timeout=30)
            response.raise_for_status()
            
            release_data = response.json()
            print(f"Latest release: {release_data['tag_name']}")
            print(f"Published: {release_data['published_at']}")
            
            # Find firmware.bin asset
            firmware_asset = None
            for asset in release_data.get('assets', []):
                if asset['name'] == 'firmware.bin':
                    firmware_asset = asset
                    break
            
            if not firmware_asset:
                print("Error: firmware.bin not found in latest release assets")
                print("Available assets:")
                for asset in release_data.get('assets', []):
                    print(f"  - {asset['name']}")
                return False
            
            # Download firmware.bin
            print(f"Downloading firmware.bin ({firmware_asset['size']} bytes)...")
            download_url = firmware_asset['browser_download_url']
            
            response = requests.get(download_url, timeout=60)
            response.raise_for_status()
            
            # Ensure build directory exists
            self.build_dir.mkdir(exist_ok=True)
            
            # Save firmware
            with open(self.firmware_file, 'wb') as f:
                f.write(response.content)
            
            print(f"✓ Firmware downloaded to {self.firmware_file}")
            print(f"  Size: {len(response.content)} bytes")
            
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Download failed: {e}")
            return False
        except Exception as e:
            print(f"✗ Unexpected error during download: {e}")
            return False
    
    def verify_flash_files(self) -> bool:
        """Verify all required flash files exist"""
        print("Verifying flash files...")
        
        missing_files = []
        for address, file_path in self.flash_files.items():
            path = Path(file_path)
            if not path.exists():
                missing_files.append(f"{address}: {path.name}")
            else:
                size = path.stat().st_size
                print(f"  ✓ {address}: {path.name} ({size} bytes)")
        
        if missing_files:
            print("✗ Missing required files:")
            for file in missing_files:
                print(f"    {file}")
            return False
        
        return True
    
    def find_esp32_port(self) -> Optional[str]:
        """Find the first available ESP32-C3 serial port"""
        try:
            available_ports = list(serial.tools.list_ports.comports())
            print(f"Available ports: {[p.device for p in available_ports]}")
            
            # Look for common ESP32 USB-to-serial chips
            esp32_keywords = [
                'cp210', 'cp2102', 'cp2104',  # Silicon Labs
                'ch340', 'ch341',              # WCH
                'ftdi', 'ft232',               # FTDI
                'silicon labs',                # Silicon Labs full name
                'usb-serial',                  # Generic USB serial
                'uart'                         # UART bridges
            ]
            
            for port in available_ports:
                port_desc = port.description.lower()
                port_mfg = (port.manufacturer or '').lower()
                
                print(f"  {port.device}: {port.description}")
                
                # Check description and manufacturer for ESP32 chips
                if any(keyword in port_desc or keyword in port_mfg for keyword in esp32_keywords):
                    print(f"✓ Auto-detected ESP32 port: {port.device}")
                    return port.device
            
            # Fallback to USB ports
            usb_ports = [p for p in available_ports 
                        if '/dev/ttyUSB' in p.device or '/dev/ttyACM' in p.device or 'COM' in p.device]
            
            if usb_ports:
                selected_port = usb_ports[0].device
                print(f"✓ Using USB port: {selected_port}")
                return selected_port
            
            print("Could not auto-detect ESP32 port")
            return None
                
        except ImportError:
            print("Warning: pyserial tools not available for port detection")
            return None
    
    def test_device_connection(self, port: str) -> bool:
        """Test if ESP32-C3 device is connected and responding"""
        try:
            print(f"Testing connection to {port}...")
            
            cmd = ['esptool.py', '--port', port, '--chip', 'esp32c3', 'chip_id']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                print("✓ ESP32-C3 detected and responding")
                return True
            else:
                print(f"✗ Device not responding on {port}")
                print("Error:", result.stderr)
                return False
                
        except subprocess.TimeoutExpired:
            print(f"✗ Connection timeout on {port}")
            return False
        except FileNotFoundError:
            print("✗ esptool.py not found. Install with: uv add esptool")
            return False
        except Exception as e:
            print(f"✗ Connection test error: {e}")
            return False
    
    def erase_flash(self, port: str) -> bool:
        """Erase the ESP32-C3 flash"""
        try:
            print("Erasing flash...")
            
            cmd = [
                'esptool.py',
                '--port', port,
                '--chip', 'esp32c3',
                '--baud', str(self.baudrate),
                'erase_flash'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                print("✓ Flash erased successfully")
                return True
            else:
                print("✗ Flash erase failed")
                print("Error:", result.stderr)
                return False
                
        except subprocess.TimeoutExpired:
            print("✗ Flash erase timeout")
            return False
        except Exception as e:
            print(f"✗ Flash erase error: {e}")
            return False
    
    def flash_firmware(self, port: str, verify: bool = False) -> bool:
        """Flash the firmware to ESP32-C3"""
        try:
            print("Flashing firmware...")
            
            cmd = [
                'esptool.py',
                '--port', port,
                '--chip', 'esp32c3',
                '--baud', str(self.baudrate),
                'write_flash',
                '--flash_mode', 'dio',
                '--flash_freq', '80m',
                '--flash_size', 'detect'
            ]
            
            if verify:
                cmd.append('--verify')
            
            # Add each file with its address
            for address, file_path in self.flash_files.items():
                cmd.extend([address, file_path])
                print(f"  {address}: {Path(file_path).name}")
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                print("✓ Firmware flashed successfully")
                return True
            else:
                print("✗ Firmware flash failed")
                print("Error:", result.stderr)
                return False
                
        except subprocess.TimeoutExpired:
            print("✗ Firmware flash timeout")
            return False
        except Exception as e:
            print(f"✗ Firmware flash error: {e}")
            return False
    
    def read_device_output(self, port: str, timeout: int = 30) -> Optional[dict]:
        """Read serial output to get device information"""
        try:
            print("Reading device output...")
            
            with serial.Serial(port, self.baudrate, timeout=1) as ser:
                # Reset the device
                ser.setDTR(False)
                time.sleep(0.1)
                ser.setDTR(True)
                time.sleep(0.1)
                ser.setDTR(False)
                time.sleep(1.0)
                
                ser.flushInput()
                
                output_lines = []
                start_time = time.time()
                device_id = None
                
                while time.time() - start_time < timeout:
                    if ser.in_waiting > 0:
                        line = ser.readline().decode('utf-8', errors='ignore').strip()
                        if line:
                            output_lines.append(line)
                            print(f"[Device] {line}")
                            
                            # Look for device ID/serial number
                            if 'serial' in line.lower() or 'device id' in line.lower():
                                # Extract device ID if present
                                if 'zap-' in line.lower():
                                    words = line.split()
                                    for word in words:
                                        if word.lower().startswith('zap-'):
                                            device_id = word
                                            break
                    
                    time.sleep(0.1)
                
                return {
                    'device_id': device_id,
                    'output_lines': output_lines
                }
                
        except Exception as e:
            print(f"✗ Serial read error: {e}")
            return None
    
    def flash_device(self, port: str, verify: bool = False) -> bool:
        """Complete device flashing process"""
        print(f"\n{'='*60}")
        print("STARTING ZAP FIRMWARE FLASH")
        print(f"{'='*60}")
        
        # Step 1: Test connection
        if not self.test_device_connection(port):
            return False
        
        # Step 2: Erase flash
        if not self.erase_flash(port):
            return False
        
        # Step 3: Flash firmware
        if not self.flash_firmware(port, verify):
            return False
        
        # Step 4: Read device output
        print("\nWaiting for device to boot...")
        time.sleep(3)
        
        device_info = self.read_device_output(port)
        if device_info and device_info['device_id']:
            print(f"\n✓ Device flashed successfully!")
            print(f"Device ID: {device_info['device_id']}")
        else:
            print(f"\n⚠️  Device flashed but could not read device ID")
            print("Device may need more time to boot.")
        
        return True


def main():
    parser = argparse.ArgumentParser(description='Zap Flasher - ESP32-C3 Firmware Flash Tool')
    parser.add_argument('--port', help='Serial port (auto-detect if not specified)')
    parser.add_argument('--no-download', action='store_true', 
                       help='Skip firmware download (use existing firmware.bin)')
    parser.add_argument('--verify', action='store_true', 
                       help='Verify flash after writing')
    parser.add_argument('--list-ports', action='store_true', 
                       help='List available serial ports and exit')
    parser.add_argument('--baudrate', type=int, default=115200, 
                       help='Serial baudrate (default: 115200)')
    
    args = parser.parse_args()
    
    # Handle port listing
    if args.list_ports:
        try:
            available_ports = list(serial.tools.list_ports.comports())
            print("Available serial ports:")
            for port in available_ports:
                print(f"  {port.device}: {port.description}")
        except ImportError:
            print("Error: pyserial not installed")
        return
    
    try:
        flasher = ZapFlasher(baudrate=args.baudrate)
        
        # Step 1: Download firmware (unless skipped)
        if not args.no_download:
            if not flasher.download_latest_firmware():
                print("Failed to download firmware. Use --no-download to use existing firmware.bin")
                sys.exit(1)
        
        # Step 2: Verify flash files
        if not flasher.verify_flash_files():
            sys.exit(1)
        
        # Step 3: Get serial port
        if args.port:
            port = args.port
            print(f"Using specified port: {port}")
        else:
            port = flasher.find_esp32_port()
            if not port:
                print("No ESP32 port detected. Please specify with --port")
                print("Use --list-ports to see available ports")
                sys.exit(1)
        
        # Step 4: Flash device
        success = flasher.flash_device(port, args.verify)
        
        if success:
            print(f"\n🎉 Zap firmware flashed successfully!")
        else:
            print(f"\n❌ Flashing failed!")
            sys.exit(1)
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
