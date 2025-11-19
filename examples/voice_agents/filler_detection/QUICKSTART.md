# Quick Start Guide

Get up and running with LiveKit Filler Detection in 5 minutes!

## 🚀 Fast Track Setup

### Step 1: Install Dependencies (1 min)

```bash
pip install livekit-agents livekit-plugins-openai livekit-plugins-silero livekit-plugins-deepgram livekit-plugins-cartesia python-dotenv
```

### Step 2: Test Without LiveKit (1 min)

No API keys needed for this test:

```bash
python demo.py
```

Or run the test suite:

```bash
python test_filler_detection.py
```

Expected output: `✓ ALL TEST SUITES PASSED`

### Step 3: Configure API Keys (2 min)

Create a `.env` file:

```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key
LIVEKIT_API_SECRET=your_api_secret
OPENAI_API_KEY=sk-...
DEEPGRAM_API_KEY=...
CARTESIA_API_KEY=...
IGNORED_WORDS=uh,umm,hmm,haan
```

### Step 4: Run the Agent (1 min)

**Local test (no server needed):**
```bash
python example_agent.py console
```

**With LiveKit server:**
```bash
python example_agent.py dev
```

Then connect via [Agents Playground](https://agents-playground.livekit.io/)

## 🎯 What to Test

Once running, try these scenarios:

1. **While agent is speaking**, say "umm" → Agent should continue ✓
2. **While agent is speaking**, say "wait stop" → Agent should stop ✓
3. **While agent is quiet**, say "hmm" → Should register as speech ✓
4. **While agent is speaking**, say "umm okay stop" → Agent should stop ✓

## 📝 Quick Integration

Add filler detection to your existing agent:

```python
from enhanced_agent import EnhancedAgent
from filler_detection import FillerDetectionConfig

# Create agent with filler detection
agent = EnhancedAgent(
    instructions="You are a helpful assistant.",
    filler_config=FillerDetectionConfig(
        ignored_words=['uh', 'umm', 'hmm', 'haan'],
        min_confidence=0.6
    )
)

# Use like a normal LiveKit agent
session = AgentSession(
    vad=silero.VAD.load(),
    stt=deepgram.STT(),
    llm=openai.LLM(),
    tts=cartesia.TTS()
)

await session.start(agent=agent, room=ctx.room)
```

## 🔧 Configuration Options

### Via Environment Variables

```env
IGNORED_WORDS=uh,umm,hmm,er,ah
IGNORED_WORDS_HINDI=हाँ,हं,उम्म
MIN_CONFIDENCE_THRESHOLD=0.6
FILLER_DETECTION_ENABLED=true
```

### Via Code

```python
config = FillerDetectionConfig(
    ignored_words=['uh', 'umm', 'hmm'],
    min_confidence=0.6,
    enabled=True
)

agent = EnhancedAgent(
    instructions="Your instructions here",
    filler_config=config
)
```

### Runtime Updates

```python
# Update filler words at runtime
agent.update_filler_config(
    ignored_words=['uh', 'umm', 'okay'],
    min_confidence=0.7
)

# Add new filler words
agent.add_filler_words(['basically', 'literally'])

# Enable/disable
agent.set_filler_detection_enabled(False)
```

## 📊 Check Logs

Look for these log messages:

**Filler ignored (expected):**
```
[FILLER IGNORED] text='umm', confidence=0.95, agent_speaking=True
```

**Valid interruption (expected):**
```
[FILLER VALID] text='wait stop', confidence=0.95, agent_speaking=True
```

**Configuration loaded:**
```
Filler detection config loaded: 12 English words, 3 Hindi words, enabled=True
```

## ⚠️ Common Issues

### "Module not found"
```bash
pip install -r requirements.txt
```

### "Missing API keys"
Create `.env` file with required keys (see `.env.example`)

### Agent doesn't ignore fillers
- Check `FILLER_DETECTION_ENABLED=true` in `.env`
- Verify `IGNORED_WORDS` is set
- Enable debug logging: `logging.basicConfig(level=logging.DEBUG)`

### Agent stops on all speech
- Check if `IGNORED_WORDS` list is too broad
- Review logs for false positives

## 📚 Learn More

- **Full Documentation**: See README.md
- **Testing Guide**: See TESTING.md
- **Architecture**: See ARCHITECTURE.md
- **Setup Details**: See SETUP.md

## 🎓 Example Scenarios

### Scenario 1: Filler while agent speaks
```
User: "umm"
Agent: [continues speaking]
Log: [FILLER IGNORED] text='umm'
```

### Scenario 2: Real interruption
```
User: "wait stop"
Agent: [stops immediately]
Log: [FILLER VALID] text='wait stop'
```

### Scenario 3: Filler when quiet
```
User: "hmm"
Agent: [registers as valid speech]
Log: [FILLER VALID] text='hmm', agent_speaking=False
```

### Scenario 4: Mixed input
```
User: "umm okay stop"
Agent: [stops - contains valid words]
Log: [FILLER VALID] text='umm okay stop' (valid words: ['okay', 'stop'])
```

## 🚀 Production Checklist

Before deploying:

- [ ] All tests pass (`python test_filler_detection.py`)
- [ ] Tested with real users in dev mode
- [ ] Logs show expected behavior
- [ ] API keys are in environment variables (not hardcoded)
- [ ] Filler words list is appropriate for your use case
- [ ] Confidence threshold tuned for your STT provider
- [ ] Monitoring and logging set up

## 💡 Tips

1. **Start with defaults**: Default filler words cover most cases
2. **Tune confidence**: Adjust based on your environment noise level
3. **Check logs**: Enable INFO level to see all decisions
4. **Test thoroughly**: Try the scenarios in TESTING.md
5. **Iterate**: Add/remove filler words based on real usage

## 🎉 Success!

If you see these, you're all set:

- ✓ Tests pass
- ✓ Agent ignores "umm" during speech
- ✓ Agent stops on real interruptions
- ✓ Logs show correct behavior

**Ready for production? Run:** `python example_agent.py start`

## 📞 Need Help?

1. Check logs with `logging.basicConfig(level=logging.DEBUG)`
2. Run test suite: `python test_filler_detection.py`
3. Review TESTING.md for detailed test procedures
4. Check ARCHITECTURE.md for technical details

---

**Happy building! 🎤🤖**
