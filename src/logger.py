#!/usr/bin/env python3
"""
Logging utilities for Wake Up
Provides structured logging with configurable levels and output
"""

import logging
import logging.handlers
import os
import sys
from typing import Optional

class WakeUpLogger:
    """Centralized logging system for Wake Up"""
    
    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self.logger = logging.getLogger('wake_up')
        self._setup_logger()
    
    def _setup_logger(self) -> None:
        """Setup logger with configuration"""
        # Clear any existing handlers
        self.logger.handlers.clear()
        
        # Set log level
        level_str = self.config.get('level', 'INFO').upper()
        level = getattr(logging, level_str, logging.INFO)
        self.logger.setLevel(level)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        if self.config.get('console_output', True):
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)
        
        # File handler with rotation
        log_file = self.config.get('file', 'voice-control.log')
        if log_file:
            try:
                max_size = self._parse_size(self.config.get('max_size', '10MB'))
                backup_count = self.config.get('backup_count', 5)
                
                file_handler = logging.handlers.RotatingFileHandler(
                    log_file,
                    maxBytes=max_size,
                    backupCount=backup_count
                )
                file_handler.setFormatter(formatter)
                self.logger.addHandler(file_handler)
                
            except Exception as e:
                # If file logging fails, still continue with console logging
                self.logger.warning(f"Failed to setup file logging: {e}")
        
        # Prevent propagation to root logger
        self.logger.propagate = False
    
    def _parse_size(self, size_str: str) -> int:
        """Parse size string (e.g., '10MB') to bytes"""
        size_str = size_str.upper()
        if size_str.endswith('KB'):
            return int(size_str[:-2]) * 1024
        elif size_str.endswith('MB'):
            return int(size_str[:-2]) * 1024 * 1024
        elif size_str.endswith('GB'):
            return int(size_str[:-2]) * 1024 * 1024 * 1024
        else:
            return int(size_str)
    
    def get_logger(self) -> logging.Logger:
        """Get the configured logger instance"""
        return self.logger

# Global logger instance
_logger_instance = None

def setup_logging(config: Optional[dict] = None) -> logging.Logger:
    """Setup and return the global logger"""
    global _logger_instance
    _logger_instance = WakeUpLogger(config)
    return _logger_instance.get_logger()

def get_logger() -> logging.Logger:
    """Get the global logger instance"""
    if _logger_instance is None:
        # Setup with default config if not already setup
        return setup_logging()
    return _logger_instance.get_logger()

# Convenience functions
def debug(message: str) -> None:
    """Log debug message"""
    get_logger().debug(message)

def info(message: str) -> None:
    """Log info message"""
    get_logger().info(message)

def warning(message: str) -> None:
    """Log warning message"""
    get_logger().warning(message)

def error(message: str) -> None:
    """Log error message"""
    get_logger().error(message)

def critical(message: str) -> None:
    """Log critical message"""
    get_logger().critical(message)
