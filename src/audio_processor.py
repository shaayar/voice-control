#!/usr/bin/env python3
"""
Audio Processor for Wake Up
Handles audio stream management and processing
"""

import pyaudio
import numpy as np
import struct
import logging
import platform
import os
from typing import Optional, Callable

class AudioProcessor:
    """Manages audio input and processing"""
    
    def __init__(self, sample_rate: int = 16000, frame_length: int = 512, 
                 device_index: Optional[int] = None, suppress_warnings: bool = True):
        self.sample_rate = sample_rate
        self.frame_length = frame_length
        self.device_index = device_index
        self.suppress_warnings = suppress_warnings
        self.logger = logging.getLogger(__name__)
        
        self.pa = None
        self.audio_stream = None
        self.is_running = False
        
        # Suppress audio system warnings if requested
        if suppress_warnings:
            self._suppress_audio_warnings()
    
    def _suppress_audio_warnings(self) -> None:
        """Suppress audio system warnings"""
        import warnings
        warnings.filterwarnings("ignore", category=RuntimeWarning)
        
        # Suppress ALSA/JACK warnings
        if platform.system() == "Linux":
            os.environ['ALSA_LOG_LEVEL'] = '0'
    
    def initialize(self) -> bool:
        """Initialize audio system"""
        try:
            self.pa = pyaudio.PyAudio()
            self.logger.info("Audio system initialized")
            return True
        except Exception as e:
            self.logger.error(f"Failed to initialize audio system: {e}")
            return False
    
    def list_devices(self) -> list:
        """List available audio input devices"""
        if not self.pa:
            self.initialize()
        
        devices = []
        for i in range(self.pa.get_device_count()):
            device_info = self.pa.get_device_info_by_index(i)
            if device_info['maxInputChannels'] > 0:
                devices.append({
                    'index': i,
                    'name': device_info['name'],
                    'channels': device_info['maxInputChannels'],
                    'sample_rate': int(device_info['defaultSampleRate'])
                })
        
        return devices
    
    def start_stream(self, audio_callback: Optional[Callable] = None) -> bool:
        """Start audio stream"""
        try:
            if not self.pa:
                self.initialize()
            
            # Use default device if not specified
            device_index = self.device_index
            if device_index is None:
                device_index = self.pa.get_default_input_device_info()['index']
            
            self.audio_stream = self.pa.open(
                rate=self.sample_rate,
                channels=1,
                format=pyaudio.paInt16,
                input=True,
                frames_per_buffer=self.frame_length,
                input_device_index=device_index,
                stream_callback=audio_callback
            )
            
            self.audio_stream.start_stream()
            self.is_running = True
            self.logger.info(f"Audio stream started on device {device_index}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start audio stream: {e}")
            return False
    
    def read_frame(self) -> Optional[tuple]:
        """Read a single audio frame"""
        if not self.audio_stream or not self.is_running:
            return None
        
        try:
            pcm_bytes = self.audio_stream.read(self.frame_length, exception_on_overflow=False)
            pcm = struct.unpack_from("h" * self.frame_length, pcm_bytes)
            return pcm, pcm_bytes
        except Exception as e:
            self.logger.error(f"Error reading audio frame: {e}")
            return None
    
    def stop_stream(self) -> None:
        """Stop audio stream"""
        if self.audio_stream:
            try:
                self.audio_stream.stop_stream()
                self.audio_stream.close()
                self.logger.info("Audio stream stopped")
            except Exception as e:
                self.logger.error(f"Error stopping audio stream: {e}")
            finally:
                self.audio_stream = None
                self.is_running = False
    
    def cleanup(self) -> None:
        """Clean up audio resources"""
        self.stop_stream()
        if self.pa:
            try:
                self.pa.terminate()
                self.logger.info("Audio system cleaned up")
            except Exception as e:
                self.logger.error(f"Error during audio cleanup: {e}")
            finally:
                self.pa = None
    
    def get_amplitude(self, pcm_data: tuple) -> float:
        """Get maximum amplitude from PCM data"""
        try:
            audio_array = np.array(pcm_data, dtype=np.int16)
            return float(np.abs(audio_array).max())
        except Exception as e:
            self.logger.error(f"Error calculating amplitude: {e}")
            return 0.0
    
    def normalize_amplitude(self, amplitude: float, max_value: int = 32767) -> float:
        """Normalize amplitude to prevent overflow"""
        try:
            return min(amplitude / max_value, 1.0) * max_value
        except Exception:
            return 0.0
    
    def __enter__(self):
        """Context manager entry"""
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.cleanup()
