# 🎤 Voice Control - Voice-Activated PC Control System

A **voice-activated PC control system** that uses wake words and claps to control your computer. Uses Picovoice Porcupine API for fast, accurate voice detection while keeping all processing local on your machine.

## 🚀 Features

- **🎯 Wake Word Detection** - Say "Jarvis" to activate system
- **👏 Clap Detection** - Double/triple claps to launch apps and control PC
- **🎤 Voice App Launcher** - Launch apps by name ("Jarvis, open Spotify")
- **🔐 Voice Security** - Future voice locking system for owner-only access
- **⚡ Fast Response** - Uses Picovoice API for real-time voice processing
- **🖥️ PC Control** - Control your computer with voice commands
- **⚙️ Highly Configurable** - YAML-based configuration
- **📝 Debug Tools** - Calibration and amplitude testing utilities

## 📁 Project Structure

```
voice-control/
├── src/                    # Core application modules
│   ├── __init__.py
│   ├── clap_launcher.py      # Main application logic
│   ├── clap_detector.py      # Clap detection algorithm
│   ├── audio_processor.py    # Audio input handling
│   ├── app_launcher.py       # Cross-platform app launching
│   ├── config_manager.py     # Configuration management
│   ├── logger.py           # Structured logging
│   └── shutdown_detector.py # Voice command detection
├── tools/                  # Utility scripts
│   ├── __init__.py
│   ├── calibrate_claps.py   # Find optimal clap settings
│   └── test_amplitudes.py  # Debug amplitude detection
├── config/                 # Configuration files
│   └── config.yaml         # Main configuration
├── logs/                   # Log files
│   └── voice-control.log   # Application logs
├── backups/                # Backup archives
│   ├── voice-control-backup-V0.zip
│   └── voice-control-backup-V1.zip
├── docs/                   # Documentation
├── main.py                 # Application entry point
├── requirements.txt         # Python dependencies
├── voice_apps.py          # Voice app launcher
└── README.md              # This file
```

## 🛠️ Installation

1. **Clone and setup:**
   ```bash
   cd voice-control
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Get Porcupine API Key:**
   - Visit [Picovoice Console](https://console.picovoice.ai/)
   - Sign up for free account
   - Copy your access key

3. **Configure API Key:**
   Create a `.env` file in the root directory and add your API key:
   ```bash
   PORCUPINE_ACCESS_KEY=your_actual_api_key_here
   ```

## 🎯 Quick Start

1. **Run main application:**
   ```bash
   python main.py
   ```

2. **Run voice app launcher:**
   ```bash
   python voice_apps.py
   ```

3. **List available voice commands:**
   ```bash
   python voice_apps.py --list
   ```

**Basic usage:**
- Say "Jarvis" → Wake up system
- Double clap (👏👏) → Launch configured apps
- Triple clap (👏👏👏) → Open video/website
- Say "Jarvis, open [app]" → Launch specific app
- Say "shutdown computer" → Power off system
- 🚀 Fast voice processing with Picovoice API
- 🖥️ Control your PC with voice commands
- 🔐 Future: Voice locking for owner-only access

## ⚙️ Configuration

Edit `config/config.yaml` to customize:

### Wake Word
```yaml
wake_word:
  word: "jarvis"  # Multiple wake words available
  activation_duration: 5  # Seconds to listen for claps
  shutdown_phrase: "shutdown computer"  # Custom shutdown command
```

### Clap Detection
```yaml
clap_detection:
  threshold: 4931  # Amplitude threshold (calibrate with tools)
  sensitivity: "low"  # low, medium, high
  interval: 0.7  # Seconds between claps
```

### App Configuration
```yaml
apps:
  double_clap:
    - name: "Spotify"
      command: "spotify"
      platform_specific:
        darwin:
          command: "Spotify"
          args: ["-a"]
        windows:
          command: "spotify"
        linux:
          command: "spotify"
```

## 🔧 Tools

### Calibration
Find optimal clap settings for your environment:
```bash
python tools/calibrate_claps.py
```

### Amplitude Testing
Debug real-time amplitude detection:
```bash
python tools/test_amplitudes.py
```

### Voice App Launcher
Launch specific apps by name:
```bash
python voice_apps.py
```

### List Available Apps
See what apps you can launch by voice:
```bash
python voice_apps.py --list
```

### Standalone Shutdown
Run shutdown detector separately:
```bash
python src/shutdown_detector.py
python src/shutdown_detector.py --phrase "goodnight computer"
```

## 🎮 Advanced Usage

### Debug Mode
```bash
python main.py --debug
```

### Custom Config
```bash
python main.py --config path/to/custom.yaml
```

## 🐛 Troubleshooting

### Claps Not Detected?
1. Run calibration: `python tools/calibrate_claps.py`
2. Check amplitudes: `python tools/test_amplitudes.py`
3. Adjust threshold in `config/config.yaml`
4. Try different sensitivity levels

### Audio Issues?
1. Check microphone permissions
2. Try different audio device (set `device_index` in config)
3. Disable audio warnings (`suppress_warnings: false`)

### Shutdown Not Working?
1. Check Porcupine API key is valid
2. Ensure shutdown phrase is available keyword
3. Run standalone: `python src/shutdown_detector.py`

## 📝 Development

### Adding New Features
The modular architecture makes it easy to extend:

1. **New Detection Methods:** Add to `src/`
2. **New Actions:** Extend `src/app_launcher.py`
3. **New Config Options:** Update `config/config.yaml`

### Code Style
- Modular components with clear separation
- Comprehensive error handling
- Structured logging throughout
- Cross-platform compatibility

## 📄 License

This project uses:
- [Porcupine](https://picovoice.ai/) - Wake word detection
- [PyAudio](https://people.csail.mit.edu/hubert/pyaudio/) - Audio processing
- [PyYAML](https://pyyaml.org/) - Configuration management

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review debug logs
3. Run calibration tools
4. Check configuration files

---

**Wake Up v1.0.0** - Voice-controlled computing made simple! 🎤
