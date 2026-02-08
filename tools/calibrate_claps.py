#!/usr/bin/env python3
"""
Clap Detection Calibration Tool
Helps find optimal threshold and sensitivity settings for your environment
"""

import time
import numpy as np
import pyaudio
import struct
import signal
import sys
from collections import deque

class ClapCalibrator:
    """Calibrates clap detection by measuring actual clap amplitudes"""
    
    def __init__(self):
        self.running = True
        self.amplitudes = deque(maxlen=100)
        self.clap_amplitudes = []
        
        # Audio setup
        self.pa = pyaudio.PyAudio()
        self.sample_rate = 16000
        self.frame_length = 512
        
        # Setup signal handler
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        """Handle Ctrl+C"""
        print("\n\n🛑 Calibration stopped...")
        self.running = False
    
    def start_calibration(self):
        """Start clap calibration"""
        print("=" * 60)
        print("🎯 CLAP DETECTION CALIBRATION")
        print("=" * 60)
        print("\nInstructions:")
        print("1. Make normal claps (not too soft, not too loud)")
        print("2. Make 5-10 claps at normal volume")
        print("3. Press Ctrl+C when done")
        print("4. Tool will suggest optimal settings")
        print("\n🎤 Listening for claps...")
        print("Press Ctrl+C to stop and see results\n")
        
        # Start audio stream
        stream = self.pa.open(
            rate=self.sample_rate,
            channels=1,
            format=pyaudio.paInt16,
            input=True,
            frames_per_buffer=self.frame_length
        )
        
        stream.start_stream()
        
        try:
            while self.running:
                # Read audio frame
                pcm_bytes = stream.read(self.frame_length, exception_on_overflow=False)
                pcm = struct.unpack_from("h" * self.frame_length, pcm_bytes)
                
                # Calculate amplitude
                amplitude = np.abs(np.array(pcm, dtype=np.int16)).max()
                self.amplitudes.append(amplitude)
                
                # Simple clap detection (just for calibration)
                if amplitude > 800:  # Low threshold for calibration
                    print(f"👏 Clap detected: {amplitude:.0f}")
                    self.clap_amplitudes.append(amplitude)
                    time.sleep(0.3)  # Prevent multiple detections
                
        except KeyboardInterrupt:
            pass
        finally:
            stream.stop_stream()
            stream.close()
            self.pa.terminate()
            self.analyze_results()
    
    def analyze_results(self):
        """Analyze calibration results and suggest settings"""
        print("\n" + "=" * 60)
        print("📊 CALIBRATION RESULTS")
        print("=" * 60)
        
        if not self.clap_amplitudes:
            print("❌ No claps detected! Try making louder claps.")
            return
        
        # Calculate statistics
        clap_amps = np.array(self.clap_amplitudes)
        all_amps = np.array(list(self.amplitudes))
        
        clap_mean = np.mean(clap_amps)
        clap_min = np.min(clap_amps)
        clap_max = np.max(clap_amps)
        clap_std = np.std(clap_amps)
        
        noise_level = np.percentile(all_amps, 75)  # 75th percentile as noise estimate
        
        print(f"\n🎯 Clap Analysis:")
        print(f"   Average clap amplitude: {clap_mean:.0f}")
        print(f"   Min clap amplitude: {clap_min:.0f}")
        print(f"   Max clap amplitude: {clap_max:.0f}")
        print(f"   Standard deviation: {clap_std:.0f}")
        
        print(f"\n🔊 Noise Analysis:")
        print(f"   Estimated noise level: {noise_level:.0f}")
        print(f"   Signal-to-noise ratio: {clap_mean/noise_level:.1f}x")
        
        # Suggest settings
        print(f"\n💡 Recommended Settings:")
        
        # Threshold suggestion
        suggested_threshold = max(800, noise_level * 2.0, clap_mean * 0.6)
        print(f"   threshold: {int(suggested_threshold)}")
        
        # Sensitivity suggestion
        if clap_std / clap_mean > 0.3:
            sensitivity = "low"  # High variation
        elif clap_std / clap_mean > 0.2:
            sensitivity = "medium"
        else:
            sensitivity = "high"  # Consistent claps
        
        print(f"   sensitivity: '{sensitivity}'")
        
        # Adaptive threshold suggestion
        adaptive_threshold = noise_level < clap_mean * 0.4
        print(f"   adaptive_threshold: {adaptive_threshold}")
        
        print(f"\n📝 Copy this to your config.yaml:")
        print(f"clap_detection:")
        print(f"  threshold: {int(suggested_threshold)}")
        print(f"  sensitivity: '{sensitivity}'")
        print(f"  adaptive_threshold: {adaptive_threshold}")
        print(f"  debug_clap_detection: false  # Turn off after testing")

if __name__ == "__main__":
    calibrator = ClapCalibrator()
    calibrator.start_calibration()
