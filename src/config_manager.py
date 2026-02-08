#!/usr/bin/env python3
"""
Configuration Manager for Wake Up
Handles loading, validation, and management of configuration settings
"""

import yaml
import os
import logging
from typing import Dict, Any, Optional

class ConfigManager:
    """Manages configuration loading and validation"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = config_path
        self.config = {}
        self.logger = logging.getLogger(__name__)
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from YAML file"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    self.config = yaml.safe_load(f) or {}
                self.logger.info(f"Configuration loaded from {self.config_path}")
            else:
                self.logger.warning(f"Config file {self.config_path} not found, using defaults")
                self.config = self._get_default_config()
                self.save_config()
        except Exception as e:
            self.logger.error(f"Error loading config: {e}")
            self.config = self._get_default_config()
    
    def save_config(self) -> None:
        """Save current configuration to file"""
        try:
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False, indent=2)
            self.logger.info(f"Configuration saved to {self.config_path}")
        except Exception as e:
            self.logger.error(f"Error saving config: {e}")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation (e.g., 'clap_detection.threshold')"""
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any) -> None:
        """Set configuration value using dot notation"""
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        
        config[keys[-1]] = value
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'wake_word': {
                'word': 'jarvis',
                'activation_duration': 5
            },
            'clap_detection': {
                'threshold': 1800,
                'interval': 0.7,
                'triple_wait_duration': 30,
                'debounce_time': 0.1,
                'adaptive_threshold': True,
                'noise_reduction': True
            },
            'audio': {
                'device_index': None,
                'sample_rate': None,
                'frame_length': None,
                'suppress_warnings': True
            },
            'apps': {
                'double_clap': [
                    {
                        'name': 'VS Code',
                        'command': 'code',
                        'args': []
                    },
                    {
                        'name': 'Chrome',
                        'command': 'google-chrome',
                        'args': ['https://claude.ai']
                    }
                ],
                'triple_clap': [
                    {
                        'name': 'Instagram Video',
                        'command': 'xdg-open',
                        'args': ['https://www.instagram.com/p/DMZ58Whvfir/']
                    }
                ]
            },
            'logging': {
                'level': 'INFO',
                'file': 'voice-control.log',
                'max_size': '10MB',
                'backup_count': 5,
                'console_output': True
            },
            'debug': {
                'enabled': False,
                'show_amplitude': False,
                'show_timing': False,
                'save_audio': False
            }
        }
    
    def validate_config(self) -> bool:
        """Validate configuration values"""
        try:
            # Validate wake word
            wake_word = self.get('wake_word.word', 'jarvis')
            if not isinstance(wake_word, str) or not wake_word:
                self.logger.error("Invalid wake word configuration")
                return False
            
            # Validate clap detection settings
            threshold = self.get('clap_detection.threshold', 1800)
            if not isinstance(threshold, (int, float)) or threshold <= 0:
                self.logger.error("Invalid clap threshold")
                return False
            
            # Validate activation duration
            duration = self.get('wake_word.activation_duration', 5)
            if not isinstance(duration, (int, float)) or duration <= 0:
                self.logger.error("Invalid activation duration")
                return False
            
            self.logger.info("Configuration validation passed")
            return True
            
        except Exception as e:
            self.logger.error(f"Configuration validation error: {e}")
            return False
    
    def get_platform_specific_config(self, app_config: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Get platform-specific configuration for an app"""
        platform_specific = app_config.get('platform_specific', {}).get(platform, {})
        
        # Merge base config with platform-specific overrides
        result = {
            'name': app_config.get('name', ''),
            'command': platform_specific.get('command', app_config.get('command', '')),
            'args': platform_specific.get('args', app_config.get('args', []))
        }
        
        # Add fallback options for Linux
        if platform == 'linux' and 'fallback_command' in platform_specific:
            result['fallback_command'] = platform_specific['fallback_command']
            result['fallback_args'] = platform_specific.get('fallback_args', [])
        
        return result
