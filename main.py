#!/usr/bin/env python3
"""
Wake Up - Voice and Clap Detection System
Main entry point for voice-controlled application launcher
"""

import sys
import os
import argparse
import signal
import platform
import logging
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Add src directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

try:
    import pvporcupine
except ImportError:
    print("❌ Porcupine not installed!")
    print("\nInstall it with:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

# Import new modular components
from src.config_manager import ConfigManager
from src.logger import setup_logging
from src.audio_processor import AudioProcessor
from src.clap_detector import ClapDetector
from src.app_launcher import AppLauncher
from src.shutdown_detector import ShutdownDetector
from src.app_name_detector import AppNameDetector

# Get API key from environment variable
PORCUPINE_ACCESS_KEY = os.getenv('PORCUPINE_ACCESS_KEY')

if not PORCUPINE_ACCESS_KEY:
    print("❌ Porcupine API key not found!")
    print("\nPlease set your API key in .env file:")
    print("  PORCUPINE_ACCESS_KEY=your_api_key_here")
    print("\nGet free key from: https://console.picovoice.ai/")
    sys.exit(1)


class UnifiedLauncher:
    """Unified wake word and clap detection with modular architecture"""
    
    def __init__(self, config_path: str = "config/config.yaml", debug: bool = False):
        self.debug = debug
        self.config_path = config_path
        self.os_type = platform.system().lower()
        
        # Initialize components
        self._initialize_components()
        
        # State management
        self.is_active = False
        self.triple_wait_mode = False
        self.triple_wait_start_time = 0
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully"""
        print("\n\n👋 Shutting down...")
        self.cleanup()
        sys.exit(0)
    
    def _initialize_components(self) -> None:
        """Initialize all components"""
        try:
            # Initialize configuration
            self.config_manager = ConfigManager(self.config_path)
            
            # Initialize logging
            log_config = self.config_manager.get('logging', {})
            self.logger = setup_logging(
                level=log_config.get('level', 'INFO'),
                log_file=log_config.get('file', 'logs/voice-control.log'),
                console_output=log_config.get('console_output', True)
            )
            
            self.logger.info(f"Detected OS: {self.os_type}")
            
            # Initialize Porcupine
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
            
            # Initialize app name detector
            self.app_name_detector = None
            try:
                self.app_name_detector = AppNameDetector(PORCUPINE_ACCESS_KEY, self.config_manager)
                self.logger.info("App name detector initialized")
            except Exception as e:
                self.logger.warning(f"Failed to initialize app name detector: {e}")
            
            self.logger.info("All components initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize components: {e}")
            raise
    
    def _initialize_porcupine(self) -> None:
        """Initialize Porcupine wake word detection"""
        wake_word = self.config_manager.get('wake_word.word', 'jarvis').lower()
        builtin_keywords = pvporcupine.KEYWORDS
        
        if wake_word not in builtin_keywords:
            available = ', '.join(builtin_keywords)
            raise ValueError(f"Wake word '{wake_word}' not available. Available: {available}")
        
        self.porcupine = pvporcupine.create(
            access_key=PORCUPINE_ACCESS_KEY,
            keywords=[wake_word]
        )
        
        self.logger.info(f"Wake word '{wake_word}' loaded successfully")
        self.logger.info("This runs 100% locally - no internet needed")
    
    def start_audio_stream(self) -> None:
        """Start the audio stream"""
        self.audio_processor.start_stream()
    
    def detect_wake_word(self, frame) -> bool:
        """Detect wake word in audio frame"""
        return self.porcupine.process(frame) >= 0
    
    def detect_clap(self, frame) -> int:
        """Process audio frame for clap detection"""
        amplitude = self.audio_processor.calculate_amplitude(frame)
        return self.clap_detector.process_frame(amplitude)
    
    def activate(self) -> None:
        """Activate clap listening mode"""
        self.is_active = True
        activation_duration = self.config_manager.get('wake_word.activation_duration', 5)
        self.deactivate_time = time.time() + activation_duration
        
        print("\n" + "="*60)
        print("✨ 'JARVIS' DETECTED! Listening for claps...")
        print("👏👏  Double clap = Launch apps + enable triple clap mode")
        print(f"⏱️  You have {activation_duration} seconds...")
        print("="*60)
        
        self.logger.info("Activated clap listening mode for {} seconds".format(activation_duration))
    
    def deactivate(self) -> None:
        """Deactivate clap listening mode"""
        self.is_active = False
        print("\n⏰ Time's up! Say 'jarvis' to try again.")
        self.logger.info("Deactivated clap listening mode")
    
    def enter_triple_wait_mode(self) -> None:
        """Enter triple clap waiting mode"""
        self.triple_wait_mode = True
        self.triple_wait_start_time = time.time()
        triple_wait_duration = self.config_manager.get('clap_detection.triple_wait_duration', 30)
        
        print("\n" + "="*60)
        print("⏳ WAITING FOR TRIPLE CLAP...")
        print("👏👏👏 Triple clap within 30 seconds = Open video")
        print("🚫 Double clap disabled during this time")
        print(f"⏱️  You have {triple_wait_duration} seconds...")
        print("="*60)
        
        self.logger.info("Entered triple wait mode for {} seconds".format(triple_wait_duration))
    
    def exit_triple_wait_mode(self) -> None:
        """Exit triple clap waiting mode"""
        self.triple_wait_mode = False
        print("\n⏰ Triple clap window expired! Say 'jarvis' to start again.")
        self.logger.info("Exited triple wait mode")
    
    def is_triple_wait_active(self) -> bool:
        """Check if triple wait mode is active"""
        if not self.triple_wait_mode:
            return False
        
        triple_wait_duration = self.config_manager.get('clap_detection.triple_wait_duration', 30)
        if time.time() - self.triple_wait_start_time > triple_wait_duration:
            self.exit_triple_wait_mode()
            return False
        
        return True
    
    def is_still_active(self) -> bool:
        """Check if clap listening mode is still active"""
        if not self.is_active:
            return False
        
        if time.time() > self.deactivate_time:
            self.deactivate()
            return False
        
        return True
    
    def launch_all_apps(self) -> None:
        """Launch all configured applications"""
        apps_config = self.config_manager.get('apps.double_clap', [])
        
        print("\n🚀 DOUBLE CLAP DETECTED! Launching apps...")
        self.logger.info("Double clap detected - launching applications")
        
        for app_config in apps_config:
            try:
                self.app_launcher.launch_app(app_config)
                print(f"✅ Launched {app_config.get('name', 'Unknown app')}")
            except Exception as e:
                print(f"❌ Failed to launch {app_config.get('name', 'Unknown app')}: {e}")
                self.logger.error(f"Failed to launch app {app_config.get('name')}: {e}")
        
        print("\n✨ All apps launched!")
        self.logger.info("Successfully launched apps for double clap pattern")
    
    def play_youtube_video(self) -> None:
        """Play YouTube video for triple clap"""
        video_config = self.config_manager.get('apps.triple_clap', [])
        
        print("\n🎬 TRIPLE CLAP DETECTED! Opening video...")
        self.logger.info("Triple clap detected - opening video")
        
        for video_config_item in video_config:
            try:
                self.app_launcher.launch_app(video_config_item)
                print(f"✅ Opened {video_config_item.get('name', 'Unknown video')}")
            except Exception as e:
                print(f"❌ Failed to open {video_config_item.get('name', 'Unknown video')}: {e}")
                self.logger.error(f"Failed to open video {video_config_item.get('name')}: {e}")
    
    def run(self) -> None:
        """Main execution loop"""
        print("\n" + "="*60)
        print("  🎤 VOICE CONTROL - PC Control System")
        print("="*60)
        print("\n🚀 Fast voice processing with Picovoice API!")
        print("🖥️ Control your PC with voice commands")
        print("🗣️  Say wake word → 👏👏 Double clap → Launch apps")
        print("⏳  Then 30 sec window → 👏👏👏 Triple clap → Open video")
        print("🔄 Say wake word anytime to exit triple wait mode")
        print("🔐 Future: Voice locking for owner-only access")
        print("\nPress Ctrl+C to exit\n")
        
        self.start_audio_stream()
        self.logger.info("Listening for '{}'...".format(self.config_manager.get('wake_word.word', 'jarvis')))
        print("Say the wake word to start clap detection")
        self.logger.info("Starting main loop")
        
        try:
            while True:
                # Read audio frame
                frame = self.audio_processor.read_frame()
                
                # Check for wake word (always listen, even during triple wait)
                if self.detect_wake_word(frame):
                    if not self.is_active and not self.is_triple_wait_active():
                        self.activate()
                    elif self.triple_wait_mode:
                        # Exit triple wait mode on wake word
                        print("\n🗣️ Wake word detected! Exiting triple wait mode...")
                        self.exit_triple_wait_mode()
                    continue
                
                # Check for app name commands (always active)
                if self.app_name_detector:
                    # This would need a separate audio stream or more complex logic
                    # For now, we'll add this as a separate mode
                    pass
                
                # Process claps if active
                if self.is_active or self.is_triple_wait_active():
                    clap_pattern = self.detect_clap(frame)
                    
                    if clap_pattern == 2 and not self.triple_wait_mode:
                        # Double clap detected
                        self.launch_all_apps()
                        self.enter_triple_wait_mode()
                    elif clap_pattern == 3 and self.triple_wait_mode:
                        # Triple clap detected
                        self.play_youtube_video()
                        self.exit_triple_wait_mode()
                
                # Check timeouts
                if self.is_active and not self.is_still_active():
                    continue
                
                if self.is_triple_wait_active():
                    continue
                
        except KeyboardInterrupt:
            pass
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
    parser = argparse.ArgumentParser(description="Wake Up - Voice and Clap Detection System")
    parser.add_argument("--config", default="config/config.yaml", help="Path to configuration file")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--version", action="version", version="Wake Up 1.0.0")
    
    args = parser.parse_args()
    
    try:
        launcher = UnifiedLauncher(config_path=args.config, debug=args.debug)
        launcher.run()
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
