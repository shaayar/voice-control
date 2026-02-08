#!/usr/bin/env python3
"""
Clap Detector for Wake Up
Handles clap pattern recognition and detection
"""

import time
import numpy as np
import logging
from collections import deque
from typing import List, Optional

class ClapDetector:
    """Detects clap patterns from audio data"""
    
    def __init__(self, threshold: float = 1200, interval: float = 0.7, 
                 debounce_time: float = 0.1, adaptive_threshold: bool = True,
                 noise_reduction: bool = True, debug: bool = False,
                 sensitivity: str = "medium", debug_clap_detection: bool = False):
        self.threshold = threshold
        self.interval = interval
        self.debounce_time = debounce_time
        self.adaptive_threshold = adaptive_threshold
        self.noise_reduction = noise_reduction
        self.debug = debug
        self.sensitivity = sensitivity.lower()
        self.debug_clap_detection = debug_clap_detection
        
        # Sensitivity multipliers
        self.sensitivity_settings = {
            "low": {"threshold_mult": 1.5, "noise_mult": 2.0, "attack_mult": 0.25},
            "medium": {"threshold_mult": 1.2, "noise_mult": 1.5, "attack_mult": 0.15},
            "high": {"threshold_mult": 1.0, "noise_mult": 1.2, "attack_mult": 0.10}
        }
        
        self.sensitivity_config = self.sensitivity_settings.get(self.sensitivity, self.sensitivity_settings["medium"])
        
        self.logger = logging.getLogger(__name__)
        
        # Detection state
        self.clap_times: List[float] = []
        self.last_clap_time = 0.0
        self.previous_amplitude = 0.0
        self.amplitude_history = deque(maxlen=20)
        self.noise_floor = deque(maxlen=50)
        
        # Adaptive threshold parameters
        self.adaptive_threshold_value = threshold
        self.noise_samples_collected = 0
        
        # Statistics
        self.total_claps_detected = 0
        self.false_positives_prevented = 0
    
    def process_audio(self, amplitude: float) -> int:
        """Process audio amplitude and detect claps
        Returns: 0 (no clap), 2 (double clap), 3 (triple clap)
        """
        current_time = time.time()
        
        # Update noise floor for adaptive thresholding
        if self.adaptive_threshold:
            self._update_noise_floor(amplitude)
        
        # Apply noise reduction
        if self.noise_reduction:
            amplitude = self._apply_noise_reduction(amplitude)
        
        # Check for clap characteristics
        is_clap = self._is_clap(amplitude, current_time)
        
        if is_clap:
            self._register_clap(current_time)
            
            # Check for clap patterns
            clap_type = self._detect_clap_pattern(current_time)
            if clap_type > 0:
                return clap_type
        
        # Clean up old claps
        self._cleanup_old_claps(current_time)
        
        self.previous_amplitude = amplitude
        return 0
    
    def _update_noise_floor(self, amplitude: float) -> None:
        """Update noise floor for adaptive thresholding"""
        if self.noise_samples_collected < 100:
            # Collect initial noise samples
            self.noise_floor.append(amplitude)
            self.noise_samples_collected += 1
        else:
            # Update noise floor with smoothing
            current_noise = np.mean(self.noise_floor)
            if amplitude < current_noise * 3:  # Not a loud sound
                self.noise_floor.append(amplitude)
            
            # Update adaptive threshold
            noise_level = np.mean(self.noise_floor)
            noise_multiplier = self.sensitivity_config["noise_mult"]
            self.adaptive_threshold_value = max(
                self.threshold,
                noise_level * noise_multiplier  # Use sensitivity-based multiplier
            )
    
    def _apply_noise_reduction(self, amplitude: float) -> float:
        """Apply noise reduction to amplitude"""
        if len(self.amplitude_history) < 3:
            return amplitude
        
        # Calculate moving average
        recent_avg = np.mean(list(self.amplitude_history)[-5:])
        
        # If amplitude is significantly higher than recent average, keep it
        # Otherwise, reduce it (noise suppression)
        threshold_mult = self.sensitivity_config["threshold_mult"]
        if amplitude > recent_avg * threshold_mult:
            return amplitude
        else:
            return amplitude * 0.5  # Less aggressive suppression
    
    def _is_clap(self, amplitude: float, current_time: float) -> bool:
        """Determine if current amplitude represents a clap"""
        # Check debounce time
        if current_time - self.last_clap_time < self.debounce_time:
            return False
        
        # Use adaptive threshold
        threshold = self.adaptive_threshold_value if self.adaptive_threshold else self.threshold
        
        # Check if loud enough
        loud_enough = amplitude > threshold
        
        if not loud_enough:
            if self.debug or self.debug_clap_detection:
                self.logger.debug(f"Sound rejected - not loud enough: amplitude={amplitude:.1f}, threshold={threshold:.1f}")
            return False
        
        # Additional validation: claps should have quick decay
        # For now, just check if it's loud enough (relaxed validation)
        is_clap_candidate = loud_enough
        
        if is_clap_candidate:
            # Skip shape validation for now - just accept loud sounds
            if self.debug or self.debug_clap_detection:
                self.logger.debug(f"Clap detected: amplitude={amplitude:.1f}, threshold={threshold:.1f}")
            return True
        else:
            if self.debug or self.debug_clap_detection:
                self.logger.debug(f"Sound rejected: amplitude={amplitude:.1f}, threshold={threshold:.1f}, loud_enough={loud_enough}, sharp_attack={sharp_attack}")
        
        return False
    
    def _validate_clap_shape(self, amplitude: float) -> bool:
        """Validate if amplitude pattern matches clap characteristics"""
        if len(self.amplitude_history) < 3:
            return True  # Not enough history, assume it's valid
        
        # Claps should have a sharp peak followed by quick decay
        recent_amplitudes = list(self.amplitude_history)[-3:]
        
        # Check if current amplitude is significantly higher than recent ones
        max_recent = max(recent_amplitudes)
        if amplitude < max_recent * 1.1:  # More lenient peak detection
            return False
        
        # Check for peak characteristic (current should be the highest)
        if amplitude <= max_recent:
            return False
        
        return True
    
    def _register_clap(self, current_time: float) -> None:
        """Register a detected clap"""
        self.clap_times.append(current_time)
        self.last_clap_time = current_time
        self.total_claps_detected += 1
        
        if self.debug:
            self.logger.debug(f"Clap #{len(self.clap_times)} registered at {current_time:.3f}")
    
    def _detect_clap_pattern(self, current_time: float) -> int:
        """Detect clap patterns (double or triple clap)
        Returns: 2 for double clap, 3 for triple clap, 0 for no pattern
        """
        if len(self.clap_times) < 2:
            return 0
        
        # Check for triple clap first (more specific)
        if len(self.clap_times) >= 3:
            time_span = self.clap_times[-1] - self.clap_times[-3]
            if time_span < self.interval * 3.0:  # More lenient timing (2.1 seconds)
                if self.debug or self.debug_clap_detection:
                    self.logger.debug("Triple clap pattern detected")
                self.clap_times.clear()  # Clear after triple detection
                return 3
        
        # Check for double clap (only if triple not detected)
        if len(self.clap_times) >= 2:
            time_span = self.clap_times[-1] - self.clap_times[-2]
            if time_span < self.interval:
                if self.debug:
                    self.logger.debug("Double clap pattern detected")
                self.clap_times.clear()  # Clear after double detection
                return 2
        
        return 0
    
    def _cleanup_old_claps(self, current_time: float) -> None:
        """Remove old clap timestamps"""
        # Remove claps older than 2x the interval
        self.clap_times = [t for t in self.clap_times 
                          if current_time - t < self.interval * 2.5]
    
    def reset(self) -> None:
        """Reset detector state"""
        self.clap_times.clear()
        self.last_clap_time = 0.0
        self.previous_amplitude = 0.0
        self.amplitude_history.clear()
        self.total_claps_detected = 0
        self.false_positives_prevented = 0
    
    def get_statistics(self) -> dict:
        """Get detection statistics"""
        return {
            'total_claps_detected': self.total_claps_detected,
            'false_positives_prevented': self.false_positives_prevented,
            'current_threshold': self.adaptive_threshold_value,
            'noise_level': np.mean(self.noise_floor) if self.noise_floor else 0.0
        }
    
    def update_amplitude_history(self, amplitude: float) -> None:
        """Update amplitude history for processing"""
        self.amplitude_history.append(amplitude)
