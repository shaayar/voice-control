#!/usr/bin/env python3
"""
App Launcher for Wake Up
Handles cross-platform application launching
"""

import subprocess
import platform
import logging
import time
import os
from typing import List, Dict, Any, Optional

class AppLauncher:
    """Cross-platform application launcher"""
    
    def __init__(self, platform_name: Optional[str] = None):
        self.platform = platform_name or platform.system()
        self.logger = logging.getLogger(__name__)
        
        # Platform-specific command mappings
        self.platform_handlers = {
            'Darwin': self._launch_macos,
            'Windows': self._launch_windows,
            'Linux': self._launch_linux
        }
    
    def launch_apps(self, app_configs: List[Dict[str, Any]], pattern_type: str = "double_clap") -> bool:
        """Launch multiple applications for a specific pattern"""
        self.logger.info(f"Launching apps for {pattern_type} pattern")
        
        success_count = 0
        total_count = len(app_configs)
        
        for i, app_config in enumerate(app_configs):
            try:
                app_name = app_config.get('name', f'App {i+1}')
                self.logger.info(f"Launching {app_name}...")
                
                if self.launch_single_app(app_config):
                    success_count += 1
                    self.logger.info(f"✅ Successfully launched {app_name}")
                else:
                    self.logger.error(f"❌ Failed to launch {app_name}")
                
                # Small delay between launches to prevent overwhelming the system
                time.sleep(0.5)
                
            except Exception as e:
                self.logger.error(f"Error launching app {i}: {e}")
        
        success_rate = success_count / total_count if total_count > 0 else 0
        self.logger.info(f"Launch complete: {success_count}/{total_count} apps launched ({success_rate:.1%})")
        
        return success_count > 0
    
    def launch_single_app(self, app_config: Dict[str, Any]) -> bool:
        """Launch a single application"""
        try:
            handler = self.platform_handlers.get(self.platform)
            if not handler:
                self.logger.error(f"Unsupported platform: {self.platform}")
                return False
            
            return handler(app_config)
            
        except Exception as e:
            self.logger.error(f"Error launching app: {e}")
            return False
    
    def _launch_macos(self, app_config: Dict[str, Any]) -> bool:
        """Launch application on macOS"""
        try:
            command = app_config.get('command', '')
            args = app_config.get('args', [])
            path = app_config.get('path', '')
            
            if not command:
                self.logger.error("No command specified for macOS app launch")
                return False
            
            # Build macOS-specific command
            if path:
                # Launch with specific path/folder
                cmd = ['open', '-a', command, path]
            elif args:
                # Launch with arguments
                cmd = ['open', '-a', command, '--args'] + args
            else:
                # Simple launch
                cmd = ['open', '-a', command]
            
            subprocess.Popen(cmd, 
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            return True
            
        except Exception as e:
            self.logger.error(f"macOS launch error: {e}")
            return False
    
    def _launch_windows(self, app_config: Dict[str, Any]) -> bool:
        """Launch application on Windows"""
        try:
            command = app_config.get('command', '')
            args = app_config.get('args', [])
            
            if not command:
                self.logger.error("No command specified for Windows app launch")
                return False
            
            # Build Windows-specific command
            if args:
                cmd = [command] + args
            else:
                cmd = ['start', command]
            
            # Use shell=True for Windows start command
            subprocess.Popen(cmd, 
                           shell=True,
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            return True
            
        except Exception as e:
            self.logger.error(f"Windows launch error: {e}")
            return False
    
    def _launch_linux(self, app_config: Dict[str, Any]) -> bool:
        """Launch application on Linux"""
        try:
            command = app_config.get('command', '')
            args = app_config.get('args', [])
            fallback_command = app_config.get('fallback_command', '')
            fallback_args = app_config.get('fallback_args', [])
            
            if not command:
                self.logger.error("No command specified for Linux app launch")
                return False
            
            # Try primary command first
            cmd = [command] + args
            
            try:
                subprocess.Popen(cmd,
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
                return True
                
            except FileNotFoundError:
                # Try fallback command if available
                if fallback_command:
                    self.logger.info(f"Primary command '{command}' not found, trying fallback '{fallback_command}'")
                    fallback_cmd = [fallback_command] + fallback_args
                    
                    try:
                        subprocess.Popen(fallback_cmd,
                                       stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL)
                        return True
                        
                    except FileNotFoundError:
                        self.logger.error(f"Neither '{command}' nor fallback '{fallback_command}' found")
                        return False
                else:
                    self.logger.error(f"Command '{command}' not found and no fallback specified")
                    return False
            
        except Exception as e:
            self.logger.error(f"Linux launch error: {e}")
            return False
    
    def launch_url(self, url: str) -> bool:
        """Launch a URL in the default browser"""
        try:
            if self.platform == 'Darwin':  # macOS
                subprocess.Popen(['open', url],
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            elif self.platform == 'Windows':
                subprocess.Popen(['start', url], shell=True,
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            elif self.platform == 'Linux':
                subprocess.Popen(['xdg-open', url],
                               stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            else:
                self.logger.error(f"Unsupported platform for URL launch: {self.platform}")
                return False
            
            self.logger.info(f"Launched URL: {url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error launching URL {url}: {e}")
            return False
    
    def test_app_availability(self, app_config: Dict[str, Any]) -> bool:
        """Test if an app is available without launching it"""
        try:
            command = app_config.get('command', '')
            
            if self.platform == 'Linux':
                # On Linux, use 'which' to check command availability
                result = subprocess.run(['which', command], 
                                      capture_output=True, 
                                      text=True)
                return result.returncode == 0
            
            elif self.platform == 'Darwin':
                # On macOS, check if app exists in Applications folder
                app_path = f"/Applications/{command}.app"
                return os.path.exists(app_path)
            
            elif self.platform == 'Windows':
                # On Windows, try 'where' command
                result = subprocess.run(['where', command], 
                                      capture_output=True, 
                                      text=True)
                return result.returncode == 0
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error testing app availability: {e}")
            return False
    
    def get_platform_info(self) -> Dict[str, str]:
        """Get platform information"""
        return {
            'system': self.platform,
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'architecture': platform.architecture()[0]
        }
