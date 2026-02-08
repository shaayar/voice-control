#!/usr/bin/env python3
"""
Simple amplitude test to see what's happening during clap detection
"""

import time
import numpy as np
import pyaudio
import struct
import signal
import sys

class AmplitudeTester:
    def __init__(self):
        self.running = True
        self.threshold = 4931  # Your calibrated threshold
        
        # Audio setup
        self.pa = pyaudio.PyAudio()
        self.sample_rate = 16000
        self.frame_length = 512
        
        signal.signal(signal.SIGINT, self.signal_handler)
    
    def signal_handler(self, sig, frame):
        self.running = False
        print("\n\nStopping...")
    
    def test(self):
        print("=" * 50)
        print("🎤 AMPLITUDE TESTER")
        print("=" * 50)
        print(f"Threshold: {self.threshold}")
        print("Make some claps and see the amplitudes...")
        print("Press Ctrl+C to stop\n")
        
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
                pcm_bytes = stream.read(self.frame_length, exception_on_overflow=False)
                pcm = struct.unpack_from("h" * self.frame_length, pcm_bytes)
                
                # Calculate amplitude
                amplitude = np.abs(np.array(pcm, dtype=np.int16)).max()
                
                # Show amplitude if it's significant
                if amplitude > 500:
                    status = "👏 CLAP!" if amplitude > self.threshold else f"({amplitude:.0f} < {self.threshold})"
                    print(f"Amplitude: {amplitude:.0f} - {status}")
                
        except KeyboardInterrupt:
            pass
        finally:
            stream.stop_stream()
            stream.close()
            self.pa.terminate()

if __name__ == "__main__":
    tester = AmplitudeTester()
    tester.test()
