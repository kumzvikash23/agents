# Setup Guide

## Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- LiveKit server access (for development/production testing)
- API keys for:
  - LiveKit (URL, API Key, API Secret)
  - OpenAI (for LLM)
  - Deepgram (for STT)
  - Cartesia (for TTS)

## Installation Steps

### 1. Clone or Download the Project

```bash
cd "c:\Users\vikas\Internship work\livekit_interrupt_handler"
```

### 2. Create Virtual Environment (Recommended)

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**If you get execution policy error:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\venv\Scripts\Activate.ps1
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- livekit-agents (core framework)
- livekit-plugins-openai (LLM)
- livekit-plugins-silero (VAD)
- livekit-plugins-deepgram (STT)
- livekit-plugins-cartesia (TTS)
- python-dotenv (configuration)

### 4. Configure Environment Variables

**Copy the example file:**
```bash
cp .env.example .env
```

**Edit `.env` file with your API keys:**

```env
# LiveKit Configuration
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key_here
LIVEKIT_API_SECRET=your_api_secret_here

# AI Service API Keys
OPENAI_API_KEY=sk-...
DEEPGRAM_API_KEY=...
CARTESIA_API_KEY=...

# Filler Detection Configuration
IGNORED_WORDS=uh,umm,hmm,haan,er,ah,like,you know
IGNORED_WORDS_HINDI=हाँ,हं,उम्म,आ,ए
MIN_CONFIDENCE_THRESHOLD=0.6
FILLER_DETECTION_ENABLED=true
```

### 5. Get API Keys

#### LiveKit
1. Sign up at [livekit.io](https://livekit.io/)
2. Create a new project
3. Copy the WebSocket URL, API Key, and API Secret

#### OpenAI
1. Sign up at [platform.openai.com](https://platform.openai.com/)
2. Go to API keys section
3. Create a new API key

#### Deepgram
1. Sign up at [deepgram.com](https://deepgram.com/)
2. Get API key from console

#### Cartesia
1. Sign up at [cartesia.ai](https://cartesia.ai/)
2. Get API key from dashboard

## Verification

### 1. Test Filler Detection Logic

```bash
python test_filler_detection.py
```

Expected output:
```
✓ ALL TEST SUITES PASSED
```

### 2. Run Demo

```bash
python demo.py
```

This demonstrates the filler detection logic without requiring LiveKit server.

### 3. Test Locally (Console Mode)

```bash
python example_agent.py console
```

This runs the agent locally using your microphone and speakers.

### 4. Test with LiveKit Server (Development Mode)

```bash
python example_agent.py dev
```

Then connect via [Agents Playground](https://agents-playground.livekit.io/)

## Troubleshooting

### Issue: "Module not found" errors

**Solution:**
```bash
# Make sure virtual environment is activated
# Windows
.\venv\Scripts\Activate.ps1

# macOS/Linux
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: "ImportError: cannot import name 'Agent'"

**Solution:** Update to latest LiveKit agents:
```bash
pip install --upgrade livekit-agents
```

### Issue: API key errors

**Solution:**
1. Check `.env` file exists and has correct values
2. Ensure no extra spaces around the `=` sign
3. Verify API keys are valid and active
4. Check API key has necessary permissions

### Issue: Permission denied on Windows

**Solution:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Issue: Python version incompatible

**Solution:** Check Python version:
```bash
python --version  # Should be 3.10 or higher
```

If older, install Python 3.10+ from [python.org](https://python.org)

### Issue: LiveKit connection fails

**Solution:**
1. Verify `LIVEKIT_URL` starts with `wss://`
2. Check API key and secret are correct
3. Ensure LiveKit server is accessible
4. Check firewall/network settings

## Project Structure

```
livekit_interrupt_handler/
├── filler_detection.py        # Core filler detection logic
├── enhanced_agent.py          # Enhanced agent with filler handling
├── example_agent.py           # Working example agent
├── test_filler_detection.py   # Test suite
├── demo.py                    # Demo script
├── requirements.txt           # Python dependencies
├── .env.example              # Environment template
├── .env                      # Your configuration (create this)
├── README.md                 # Main documentation
├── TESTING.md                # Testing guide
├── ARCHITECTURE.md           # Technical architecture
└── SETUP.md                  # This file
```

## Next Steps

After successful setup:

1. **Read the README.md** for usage instructions
2. **Run the tests** to ensure everything works
3. **Try the demo** to understand how it works
4. **Run the example agent** to see it in action
5. **Read ARCHITECTURE.md** to understand the internals

## Development Tips

### Hot Reload

In development mode, the agent will automatically reload when you make changes:

```bash
python example_agent.py dev
```

### Debug Logging

Enable debug logging in `example_agent.py`:

```python
logging.basicConfig(level=logging.DEBUG)
```

### Custom Configuration

Create your own agent by copying `example_agent.py`:

```python
from enhanced_agent import EnhancedAgent
from filler_detection import FillerDetectionConfig

# Customize filler words
config = FillerDetectionConfig(
    ignored_words=['your', 'custom', 'fillers'],
    min_confidence=0.7
)

agent = EnhancedAgent(
    instructions="Your custom instructions",
    filler_config=config
)
```

## Getting Help

- Check TESTING.md for testing procedures
- Review ARCHITECTURE.md for technical details
- Check logs for error messages
- Ensure all API keys are valid

## Production Deployment

For production deployment:

1. Use `start` mode instead of `dev`:
   ```bash
   python example_agent.py start
   ```

2. Set up proper logging:
   - Configure log rotation
   - Store logs persistently
   - Set up monitoring

3. Configure for scale:
   - Use multiple worker processes
   - Set up load balancing
   - Monitor performance metrics

4. Security:
   - Use environment variables, not hardcoded keys
   - Rotate API keys regularly
   - Set up proper access controls

## Updates

To update the project:

```bash
# Update Python dependencies
pip install --upgrade -r requirements.txt

# Check for LiveKit updates
pip install --upgrade livekit-agents
```

## Uninstallation

To remove the project:

```bash
# Deactivate virtual environment
deactivate

# Remove project directory
# (Be careful with this command!)
cd ..
rm -rf livekit_interrupt_handler
```
