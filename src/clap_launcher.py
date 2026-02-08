#!/usr/bin/env python3
"""
Voice Control - Voice-Activated App Launcher (Refactored)
Control your computer with voice and claps!

Say a wake word to activate, then use clap patterns to launch apps.
Uses Porcupine for fast, offline wake word detection.

GitHub: https://github.com/shaayar/voice-control
"""

import pyaudio
import numpy as np
import subprocess
import time
import sys
import os
import platform
import struct
import signal
import logging
from typing import Optional

try:
    import pvporcupine
except ImportError:
    print("❌ Porcupine not installed!")
    print("\nInstall it with:")
    print("  pip install pvporcupine")
    sys.exit(1)

# Import new modular components
from config_manager import ConfigManager
from logger import setup_logging
from audio_processor import AudioProcessor
from clap_detector import ClapDetector
from app_launcher import AppLauncher
from shutdown_detector import ShutdownDetector

# Your Porcupine API key - Get free key from https://console.picovoice.ai/
PORCUPINE_ACCESS_KEY = "07EYC57X2Sfz+B4pXojaPtCs5jU97JSfCrr4DSPDaf8HLrYnU64RTA=="


class UnifiedLauncher:
    """Unified wake word and clap detection with modular architecture"""
    
    def __init__(self, config_path: str = "config.yaml", debug: bool = False):
        self.debug = debug
        
        # Initialize configuration
        self.config_manager = ConfigManager(config_path)
        if not self.config_manager.validate_config():
            print("❌ Configuration validation failed!")
            sys.exit(1)
        
        # Setup logging
        logging_config = self.config_manager.get('logging', {})
        if debug:
            logging_config['level'] = 'DEBUG'
        self.logger = setup_logging(logging_config)
        
        # Detect operating system
        self.os_type = platform.system()
        self.logger.info(f"Detected OS: {self.os_type}")
        
        # Initialize components
        self._initialize_components()
        
        # State management
        self.is_active = False
        self.activation_time = 0
        self.waiting_for_triple = False
        self.triple_wait_time = 0
        self.running = True
        
        # Setup signal handler for clean exit
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully"""
        print("\n\n👋 Shutting down...")
        self.running = False
    
    def _initialize_components(self) -> None:
        """Initialize all modular components"""
        try:
            # Initialize Porcupine wake word detection
            self._initialize_porcupine()
            
            # Initialize audio processor
            audio_config = self.config_manager.get('audio', {})
            self.audio_processor = AudioProcessor(
                sample_rate=self.porcupine.sample_rate,
                frame_length=self.porcupine.frame_length,
                device_index=audio_config.get('device_index'),
                suppress_warnings=audio_config.get('suppress_warnings', True)
            )
            
            # Initialize clap detector
            clap_config = self.config_manager.get('clap_detection', {})
            self.clap_detector = ClapDetector(
                threshold=clap_config.get('threshold', 1200),
                interval=clap_config.get('interval', 0.7),
                debounce_time=clap_config.get('debounce_time', 0.1),
                adaptive_threshold=clap_config.get('adaptive_threshold', True),
                noise_reduction=clap_config.get('noise_reduction', True),
                debug=self.debug,
                sensitivity=clap_config.get('sensitivity', 'medium'),
                debug_clap_detection=clap_config.get('debug_clap_detection', False)
            )
            
            # Initialize app launcher
            self.app_launcher = AppLauncher(self.os_type)
            
            # Initialize shutdown detector if configured
            self.shutdown_detector = None
            shutdown_phrase = self.config_manager.get('wake_word.shutdown_phrase', None)
            if shutdown_phrase:
                try:
                    self.shutdown_detector = ShutdownDetector(PORCUPINE_ACCESS_KEY, shutdown_phrase)
                    self.logger.info(f"Shutdown detector initialized: '{shutdown_phrase}'")
                except Exception as e:
                    self.logger.warning(f"Failed to initialize shutdown detector: {e}")
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize components: {e}")
            raise
    
    def _initialize_porcupine(self) -> None:
        """Initialize Porcupine wake word detection"""
        wake_word = self.config_manager.get('wake_word.word', 'jarvis').lower()
        builtin_keywords = pvporcupine.KEYWORDS
        
        self.logger.info(f"Available wake words: {', '.join(builtin_keywords)}")
        
        if wake_word not in builtin_keywords:
            self.logger.warning(f"'{wake_word}' not available, using 'jarvis' instead")
            wake_word = "jarvis"
        
        try:
            self.porcupine = pvporcupine.create(
                access_key=PORCUPINE_ACCESS_KEY,
                keywords=[wake_word]
            )
            self.wake_word = wake_word
            self.logger.info(f"Wake word '{wake_word}' loaded successfully")
            self.logger.info("This runs 100% locally - no internet needed")
        except Exception as e:
            self.logger.error(f"Error initializing Porcupine: {e}")
            self.logger.error("Make sure you've added your API key")
            self.logger.error("Get a free key at: https://console.picovoice.ai/")
            raise
    def start_audio_stream(self) -> bool:
        """Start the unified audio stream"""
        try:
            if not self.audio_processor.initialize():
                return False
            
            if not self.audio_processor.start_stream():
                return False
            
            self.logger.info(f"Listening for '{self.wake_word}'...")
            self.logger.info("Say the wake word to start clap detection")
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting audio stream: {e}")
            return False
    
    def detect_wake_word(self, pcm: tuple) -> bool:
        """Detect wake word from audio data"""
        try:
            keyword_index = self.porcupine.process(pcm)
            return keyword_index >= 0
        except Exception as e:
            self.logger.debug(f"Wake word detection error: {e}")
            return False
    
    def detect_clap(self, amplitude: float) -> int:
        """Detect clap pattern from amplitude"""
        try:
            # Update amplitude history in clap detector
            self.clap_detector.update_amplitude_history(amplitude)
            
            # Process audio and detect patterns
            clap_type = self.clap_detector.process_audio(amplitude)
            
            if clap_type > 0:
                self.logger.info(f"Clap pattern detected: {clap_type} claps")
            
            return clap_type
            
        except Exception as e:
            self.logger.debug(f"Clap detection error: {e}")
            return 0
    
    def activate(self) -> None:
        """Activate clap listening mode"""
        self.is_active = True
        self.activation_time = time.time()
        
        activation_duration = self.config_manager.get('wake_word.activation_duration', 5)
        
        print("\n" + "="*60)
        print(f"✨ '{self.wake_word.upper()}' DETECTED! Listening for claps...")
        print("👏👏  Double clap = Launch apps + enable triple clap mode")
        print(f"⏱️  You have {activation_duration} seconds...")
        print("="*60 + "\n")
        
        self.logger.info(f"Activated clap listening mode for {activation_duration} seconds")
    
    def deactivate(self) -> None:
        """Deactivate clap listening mode"""
        self.is_active = False
        print(f"\n⏰ Time's up! Say '{self.wake_word}' to try again.\n")
        self.logger.info("Deactivated clap listening mode")
    
    def enter_triple_wait_mode(self) -> None:
        """Enter mode where only triple clap is allowed"""
        self.waiting_for_triple = True
        self.triple_wait_time = time.time()
        
        triple_wait_duration = self.config_manager.get('clap_detection.triple_wait_duration', 30)
        
        print("\n" + "="*60)
        print("⏳ WAITING FOR TRIPLE CLAP...")
        print("👏👏👏 Triple clap within 30 seconds = Open video")
        print("🚫 Double clap disabled during this time")
        print(f"⏱️  You have {triple_wait_duration} seconds...")
        print("="*60 + "\n")
        
        self.logger.info(f"Entered triple wait mode for {triple_wait_duration} seconds")
    
    def exit_triple_wait_mode(self) -> None:
        """Exit triple wait mode"""
        self.waiting_for_triple = False
        print(f"\n⏰ Triple clap window expired! Say '{self.wake_word}' to start again.\n")
        self.logger.info("Exited triple wait mode")
    
    def is_triple_wait_active(self) -> bool:
        """Check if still in triple wait window"""
        if not self.waiting_for_triple:
            return False
        
        triple_wait_duration = self.config_manager.get('clap_detection.triple_wait_duration', 30)
        elapsed = time.time() - self.triple_wait_time
        
        if elapsed > triple_wait_duration:
            self.exit_triple_wait_mode()
            return False
            
        return True
    
    def is_still_active(self) -> bool:
        """Check if still in active listening window"""
        if not self.is_active:
            return False
        
        activation_duration = self.config_manager.get('wake_word.activation_duration', 5)
        elapsed = time.time() - self.activation_time
        
        if elapsed > activation_duration:
            self.deactivate()
            return False
            
        return True
    
    def launch_all_apps(self) -> bool:
        """Launch all configured apps using the app launcher"""
        try:
            print("\n🚀 DOUBLE CLAP DETECTED! Launching apps...\n")
            
            # Get app configurations for double clap
            apps_config = self.config_manager.get('apps.double_clap', [])
            
            # Convert to platform-specific configurations
            platform_apps = []
            for app_config in apps_config:
                platform_config = self.config_manager.get_platform_specific_config(app_config, self.os_type)
                platform_apps.append(platform_config)
            
            # Launch apps
            success = self.app_launcher.launch_apps(platform_apps, "double_clap")
            
            if success:
                print("\n✨ All apps launched!\n")
                self.logger.info("Successfully launched apps for double clap pattern")
            else:
                print("\n⚠️ Some apps failed to launch\n")
                self.logger.warning("Some apps failed to launch for double clap pattern")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error launching apps: {e}")
            print(f"\n❌ Error launching apps: {e}\n")
            return False
    
    def play_youtube_video(self) -> bool:
        """Open video/URL using the app launcher"""
        try:
            print("\n🎵 TRIPLE CLAP DETECTED! Opening video...\n")
            
            # Get URL configuration for triple clap
            apps_config = self.config_manager.get('apps.triple_clap', [])
            
            if not apps_config:
                self.logger.warning("No URL configured for triple clap")
                print("\n⚠️ No video URL configured\n")
                return False
            
            # Get first app config (usually a URL launcher)
            app_config = apps_config[0]
            platform_config = self.config_manager.get_platform_specific_config(app_config, self.os_type)
            
            # Extract URL from command/args
            url = None
            if 'args' in platform_config and platform_config['args']:
                url = platform_config['args'][0]
            elif 'command' in platform_config and platform_config['command'].startswith('http'):
                url = platform_config['command']
            
            if not url:
                self.logger.error("No URL found in triple clap configuration")
                print("\n❌ No valid URL found\n")
                return False
            
            # Launch URL
            success = self.app_launcher.launch_url(url)
            
            if success:
                print(f"✅ Opening video: {url}")
                print("\n✨ Enjoy!\n")
                self.logger.info(f"Successfully opened video: {url}")
            else:
                print(f"\n❌ Failed to open video: {url}\n")
                self.logger.error(f"Failed to open video: {url}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error opening video: {e}")
            print(f"\n❌ Error opening video: {e}\n")
            return False
    
    def run(self) -> None:
        """Main run loop"""
        if not self.start_audio_stream():
            self.logger.error("Failed to start audio stream")
            return
        
        self.logger.info("Starting main loop")
        
        try:
            while self.running:
                # Read audio frame
                frame_data = self.audio_processor.read_frame()
                if not frame_data:
                    continue
                
                pcm, pcm_bytes = frame_data
                
                # Get amplitude for clap detection
                amplitude = self.audio_processor.get_amplitude(pcm)
                
                # Check for wake word when not active and not waiting for triple
                if not self.is_active and not self.waiting_for_triple:
                    if self.detect_wake_word(pcm):
                        self.activate()
                
                # Check for claps when active (initial activation window)
                elif self.is_still_active():
                    clap_type = self.detect_clap(amplitude)
                    
                    if clap_type == 2:  # Double clap
                        self.launch_all_apps()
                        self.deactivate()
                        self.enter_triple_wait_mode()
                        time.sleep(1)
                        
                    elif clap_type == 3:  # Triple clap (shouldn't happen in first window but handle it)
                        self.play_youtube_video()
                        self.deactivate()
                        time.sleep(1)
                
                # Check for triple clap during 30 second wait window
                elif self.is_triple_wait_active():
                    clap_type = self.detect_clap(amplitude)
                    
                    if clap_type == 3:  # Triple clap
                        self.play_youtube_video()
                        self.waiting_for_triple = False  # Reset everything
                        time.sleep(1)
                    # Double claps are ignored during this time
                        
        except KeyboardInterrupt:
            self.logger.info("Received keyboard interrupt")
            print("\n\n👋 Shutting down...")
        except Exception as e:
            self.logger.error(f"Error in main loop: {e}")
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.cleanup()
    
    def cleanup(self) -> None:
        """Clean up resources"""
        try:
            self.logger.info("Cleaning up resources...")
            
            # Clean up audio processor
            if hasattr(self, 'audio_processor'):
                self.audio_processor.cleanup()
            
            # Clean up Porcupine
            if hasattr(self, 'porcupine'):
                self.porcupine.delete()
            
            # Clean up shutdown detector
            if hasattr(self, 'shutdown_detector') and self.shutdown_detector:
                self.shutdown_detector.cleanup()
            
            # Log statistics
            if hasattr(self, 'clap_detector'):
                stats = self.clap_detector.get_statistics()
                self.logger.info(f"Detection statistics: {stats}")
            
            print("Goodbye!")
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
            print("Error during cleanup, but exiting anyway.")


def main():
    """Main entry point"""
    print("=" * 70)
    print("  👏 WAKE UP - Clap Launcher (Refactored)")
    print("=" * 70)
    print("\n🚀 100% LOCAL - No internet needed!")
    print("🗣️  Say wake word → 👏👏 Double clap → Launch apps")
    print("⏳  Then 30 sec window → 👏👏👏 Triple clap → Open video")
    print("\nPress Ctrl+C to exit\n")
    
    # Parse command line arguments
    debug_mode = "--debug" in sys.argv
    config_path = "config.yaml"
    
    # Get custom config path
    for i, arg in enumerate(sys.argv):
        if arg == "--config" and i + 1 < len(sys.argv):
            config_path = sys.argv[i + 1]
    
    try:
        # Initialize and run launcher
        launcher = UnifiedLauncher(config_path=config_path, debug=debug_mode)
        launcher.run()
        
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        if debug_mode:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()