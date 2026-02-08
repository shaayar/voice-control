#!/usr/bin/env python3
"""
Voice Command Detector for Wake Up
Detects specific phrases like "shutdown computer" to trigger system actions
"""

import pvporcupine
import pyaudio
import numpy as np
import struct
import logging
import subprocess
import platform
import time
import signal
from typing import Optional

class ShutdownDetector:
    """Detects voice commands for system control"""
    
    def __init__(self, access_key: str, shutdown_phrase: str = "shutdown computer"):
        self.access_key = access_key
        self.shutdown_phrase = shutdown_phrase.lower()
        self.logger = logging.getLogger(__name__)
        self.running = True
        
        # Initialize Porcupine for keyword detection
        try:
            self.porcupine = pvporcupine.create(
                access_key=access_key,
                keywords=[shutdown_phrase]
            )
            self.logger.info(f"Shutdown phrase detector initialized: '{shutdown_phrase}'")
        except Exception as e:
            self.logger.error(f"Failed to initialize shutdown detector: {e}")
            raise
        
        # Audio setup
        self.sample_rate = self.porcupine.sample_rate
        self.frame_length = self.porcupine.frame_length
        self.pa = pyaudio.PyAudio()
        self.audio_stream = None
        
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C gracefully"""
        print("\n\n👋 Shutting down...")
        self.running = False
    
    def start_listening(self) -> None:
        """Start listening for shutdown command"""
        try:
            self.audio_stream = self.pa.open(
                rate=self.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.frame_length
            )
            
            print(f"🎤 Listening for shutdown phrase: '{self.shutdown_phrase}'")
            print("💡 Say the phrase to shutdown your computer")
            print("Press Ctrl+C to stop\n")
            
            self.audio_stream.start_stream()
            
            while self.running:
                # Read audio frame
                pcm_bytes = self.audio_stream.read(self.frame_length, exception_on_overflow=False)
                pcm = struct.unpack_from("h" * self.frame_length, pcm_bytes)
                
                # Check for shutdown phrase
                keyword_index = self.porcupine.process(pcm)
                if keyword_index >= 0:
                    self.execute_shutdown()
                    break
                    
        except Exception as e:
            self.logger.error(f"Error in shutdown detector: {e}")
        finally:
            self.cleanup()
    
    def execute_shutdown(self) -> None:
        """Execute system shutdown"""
        print(f"\n🔴 SHUTDOWN PHRASE DETECTED: '{self.shutdown_phrase}'")
        print("💻 Shutting down computer in 5 seconds...")
        print("Press Ctrl+C to cancel\n")
        
        # Wait 5 seconds for cancellation
        time.sleep(5)
        
        try:
            # Execute shutdown command based on platform
            if platform.system() == "Windows":
                subprocess.run(["shutdown", "/s", "/t", "0"], check=True)
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["sudo", "shutdown", "-h", "now"], check=True)
            else:  # Linux
                subprocess.run(["systemctl", "poweroff"], check=True)
                
            print("✅ Shutdown command executed!")
            
        except Exception as e:
            print(f"❌ Error executing shutdown: {e}")
            self.logger.error(f"Shutdown failed: {e}")
    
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
    """Main entry point"""
    print("=" * 60)
    print("  🔴 SHUTDOWN DETECTOR")
    print("=" * 60)
    print("\nThis tool listens for a specific phrase to shutdown your computer.")
    print("Perfect for use with Wake Up clap launcher!\n")
    
    # Get API key and phrase
    access_key = "07EYC57X2Sfz+B4pXojaPtCs5jU97JSfCrr4DSPDaf8HLrYnU64RTA=="
    phrase = "shutdown computer"
    
    # Allow custom phrase
    import sys
    for i, arg in enumerate(sys.argv):
        if arg == "--phrase" and i + 1 < len(sys.argv):
            phrase = sys.argv[i + 1]
        elif arg == "--help":
            print("\nUsage:")
            print("  python shutdown_detector.py [--phrase 'your phrase']")
            print("\nDefault phrase: 'shutdown computer'")
            print("\nExamples:")
            print("  python shutdown_detector.py")
            print("  python shutdown_detector.py --phrase 'goodnight computer'")
            return
    
    try:
        detector = ShutdownDetector(access_key, phrase)
        detector.start_listening()
    except KeyboardInterrupt:
        print("\n👋 Stopped...")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
