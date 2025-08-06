#!/usr/bin/env python3
"""
Test script to verify the Zap Flasher download functionality
"""

from main import ZapFlasher

def test_download():
    print("🧪 Testing Zap Flasher Download Functionality")
    print("=" * 50)
    
    flasher = ZapFlasher()
    
    # Test download
    print("\n1. Testing firmware download...")
    success = flasher.download_latest_firmware()
    if success:
        print("✅ Download test passed")
    else:
        print("❌ Download test failed")
        return False
    
    # Test file verification  
    print("\n2. Testing file verification...")
    success = flasher.verify_flash_files()
    if success:
        print("✅ File verification test passed")
    else:
        print("❌ File verification test failed")
        return False
    
    print("\n🎉 All tests passed! Ready to flash ESP32-C3 devices.")
    print("\nTo flash a device:")
    print("  uv run python main.py")
    
    return True

if __name__ == "__main__":
    test_download()
