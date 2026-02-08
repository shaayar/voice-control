#!/usr/bin/env python3
"""
Voice App Launcher for Wake Up
Launch apps by name using voice commands
"""

import sys
import os
import argparse

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from dotenv import load_dotenv
load_dotenv()

from src.config_manager import ConfigManager
from src.app_name_detector import AppNameDetector

def main():
    """Main entry point for voice app launcher"""
    parser = argparse.ArgumentParser(description="Wake Up - Voice App Launcher")
    parser.add_argument("--config", default="config/config.yaml", help="Path to configuration file")
    parser.add_argument("--list", action="store_true", help="List available apps")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    
    args = parser.parse_args()
    
    # Get API key
    access_key = os.getenv('PORCUPINE_ACCESS_KEY')
    if not access_key:
        print("❌ Porcupine API key not found in .env file!")
        print("\nPlease set your API key in .env file:")
        print("  PORCUPINE_ACCESS_KEY=your_api_key_here")
        print("\nGet free key from: https://console.picovoice.ai/")
        return
    
    try:
        config_manager = ConfigManager(args.config)
        detector = AppNameDetector(access_key, config_manager)
        
        if args.list:
            apps = detector.get_available_apps()
            if apps:
                print("🎯 Available voice commands:")
                for app in sorted(apps):
                    print(f"  • Jarvis, open {app.title()}")
            else:
                print("⚠️  No apps configured for voice launching")
                print("Add apps to config/config.yaml")
            return
        
        print("=" * 60)
        print("  🎤 VOICE CONTROL - PC Control System")
        print("=" * 60)
        print("\n🎤 Say 'Jarvis, open [app name]' to launch specific apps")
        print("🔄 Use Ctrl+C to stop\n")
        
        detector.start_listening()
        
    except KeyboardInterrupt:
        print("\n👋 Stopped...")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
