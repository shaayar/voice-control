#!/usr/bin/env python3
"""
App Name Detector for Wake Up
Detects app names in speech to launch specific applications
"""

import pvporcupine
import pyaudio
import numpy as np
import struct
import logging
import time
import signal
from typing import Dict, Optional, List
from .app_launcher import AppLauncher
from .config_manager import ConfigManager

class AppNameDetector:
    """Detects app names in speech for voice-controlled app launching"""
    
    def __init__(self, access_key: str, config_manager: ConfigManager):
        self.access_key = access_key
        self.config_manager = config_manager
        self.logger = logging.getLogger(__name__)
        self.running = True
        self.os_type = self._get_os_type()
        
        # Initialize app launcher
        self.app_launcher = AppLauncher(self.os_type)
        
        # Get available apps from config
        self.available_apps = self._load_available_apps()
        
        # Initialize Porcupine for app name detection
        self._initialize_porcupine()
        
        # Audio setup
        self.sample_rate = self.porcupine.sample_rate
        self.frame_length = self.porcupine.frame_length
        self.pa = pyaudio.PyAudio()
        self.audio_stream = None
        
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def _get_os_type(self) -> str:
        """Get operating system type"""
        import platform
        return platform.system().lower()
    
    def _load_available_apps(self) -> Dict[str, Dict]:
        """Load available apps from configuration"""
        apps = {}
        
        # Load double clap apps
        double_apps = self.config_manager.get('apps.double_clap', [])
        for app in double_apps:
            app_name = app.get('name', '').lower()
            if app_name:
                apps[app_name] = app
        
        # Load triple clap apps
        triple_apps = self.config_manager.get('apps.triple_clap', [])
        for app in triple_apps:
            app_name = app.get('name', '').lower()
            if app_name:
                apps[app_name] = app
        
        return apps
    
    def _initialize_porcupine(self) -> None:
        """Initialize Porcupine for app name detection"""
        try:
            # Extract app names for Porcupine keywords
            app_names = list(self.available_apps.keys())
            
            # Filter to available Porcupine keywords
            available_keywords = pvporcupine.KEYWORDS
            valid_keywords = [name for name in app_names if name in available_keywords]
            
            if not valid_keywords:
                self.logger.warning("No app names match available Porcupine keywords")
                print("⚠️  No app names match available wake words")
                print("Available keywords:", ", ".join(available_keywords[:10]))  # Show first 10
                return
            
            self.porcupine = pvporcupine.create(
                access_key=self.access_key,
                keywords=valid_keywords
            )
            
            self.keyword_to_app = {kw: self.available_apps[kw] for kw in valid_keywords}
            
            print(f"🎯 App name detector initialized for: {', '.join(valid_keywords)}")
            self.logger.info(f"App name detector initialized with {len(valid_keywords)} keywords")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize app name detector: {e}")
            raise
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully"""
        print("\n\n👋 Stopping app name detector...")
        self.running = False
    
    def start_listening(self, wake_word_callback=None) -> None:
        """Start listening for app names"""
        try:
            self.audio_stream = self.pa.open(
                rate=self.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.frame_length
            )
            
            print(f"\n🎤 Listening for app names...")
            print(f"📱 Available apps: {', '.join(self.keyword_to_app.keys())}")
            print("💡 Say 'Jarvis, open [app name]' to launch specific app")
            print("Press Ctrl+C to stop\n")
            
            self.audio_stream.start_stream()
            
            while self.running:
                # Read audio frame
                pcm_bytes = self.audio_stream.read(self.frame_length, exception_on_overflow=False)
                pcm = struct.unpack_from("h" * self.frame_length, pcm_bytes)
                
                # Check for app names
                keyword_index = self.porcupine.process(pcm)
                if keyword_index >= 0:
                    detected_keyword = list(self.keyword_to_app.keys())[keyword_index]
                    self.launch_app(detected_keyword)
                    
                    # Optional: Call wake word callback if provided
                    if wake_word_callback:
                        wake_word_callback()
                    
        except Exception as e:
            self.logger.error(f"Error in app name detector: {e}")
        finally:
            self.cleanup()
    
    def launch_app(self, app_name: str) -> None:
        """Launch specific app by name"""
        if app_name not in self.keyword_to_app:
            print(f"❌ App '{app_name}' not configured")
            return
        
        app_config = self.keyword_to_app[app_name]
        
        try:
            print(f"\n🚀 Launching {app_name.title()}...")
            self.app_launcher.launch_app(app_config)
            print(f"✅ Successfully launched {app_name.title()}")
            self.logger.info(f"Launched app via voice command: {app_name}")
            
        except Exception as e:
            print(f"❌ Failed to launch {app_name.title()}: {e}")
            self.logger.error(f"Failed to launch app {app_name}: {e}")
    
    def get_available_apps(self) -> List[str]:
        """Get list of available app names"""
        return list(self.keyword_to_app.keys())
    
    def cleanup(self) -> None:
        """Clean up resources"""
        try:
            if self.audio_stream:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
            if self.pa:
                self.pa.terminate()
            if hasattr(self, 'porcupine'):
                self.porcupine.delete()
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")

def main():
    """Main entry point for standalone app name detector"""
    print("=" * 60)
    print("  🎯 APP NAME DETECTOR")
    print("=" * 60)
    print("\nLaunch apps by name using voice commands!")
    
    import sys
    import os
    
    # Add src to path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    
    from dotenv import load_dotenv
    load_dotenv()
    
    access_key = os.getenv('PORCUPINE_ACCESS_KEY')
    if not access_key:
        print("❌ Porcupine API key not found in .env file!")
        return
    
    try:
        config_manager = ConfigManager("config/config.yaml")
        detector = AppNameDetector(access_key, config_manager)
        detector.start_listening()
    except KeyboardInterrupt:
        print("\n👋 Stopped...")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
