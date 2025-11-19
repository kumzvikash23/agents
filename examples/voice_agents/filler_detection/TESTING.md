# Testing Guide for LiveKit Filler Detection

## Quick Test (No LiveKit Server Required)

Run the test suite to verify filler detection logic:

```bash
python test_filler_detection.py
```

This will run comprehensive tests including:
- ✓ Filler-only inputs during agent speech
- ✓ Real interruptions during agent speech
- ✓ Filler inputs when agent is quiet
- ✓ Mixed filler and command phrases
- ✓ Low confidence filtering
- ✓ Multi-language support
- ✓ Runtime configuration updates
- ✓ Edge cases

## Local Testing (Console Mode)

Test the agent locally without connecting to LiveKit server:

```bash
python example_agent.py console
```

This allows you to interact with the agent using your microphone and speakers.

### What to Test:
1. **While agent is speaking**, say "umm" or "hmm" → Agent should continue
2. **While agent is speaking**, say "wait stop" → Agent should stop immediately
3. **While agent is quiet**, say "umm" → Should be registered as speech
4. **While agent is speaking**, say "umm okay stop" → Agent should stop

## Development Testing (with LiveKit Server)

1. **Set up environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Run the agent**:
   ```bash
   python example_agent.py dev
   ```

3. **Connect via Agents Playground**:
   - Visit [agents-playground.livekit.io](https://agents-playground.livekit.io/)
   - Enter your LiveKit URL and API credentials
   - Connect to the room

4. **Test Scenarios**:

   | Test | Action | Expected Behavior | Status |
   |------|--------|-------------------|--------|
   | 1 | While agent speaking, say "umm" | Agent continues speaking | ⬜ |
   | 2 | While agent speaking, say "wait" | Agent stops immediately | ⬜ |
   | 3 | While agent quiet, say "hmm" | Recognized as speech | ⬜ |
   | 4 | While agent speaking, say "umm stop" | Agent stops (valid word) | ⬜ |
   | 5 | Whisper "hmm" (low confidence) | Agent ignores if below threshold | ⬜ |

## Debugging

### Enable Debug Logging

In `example_agent.py`, change:
```python
logging.basicConfig(level=logging.DEBUG)
```

### Check Logs for:

**Ignored fillers** (should see):
```
[FILLER IGNORED] text='umm', confidence=0.95, agent_speaking=True
```

**Valid interruptions** (should see):
```
[FILLER VALID] text='wait stop', confidence=0.95, agent_speaking=True
```

**Configuration** (should see):
```
Filler detection config loaded from environment: X English words, Y Hindi words
```

### Common Issues

**Issue**: Agent doesn't ignore fillers
- Check `.env` has `FILLER_DETECTION_ENABLED=true`
- Verify `IGNORED_WORDS` is set
- Check logs show filler detector is initialized
- Try lowering `MIN_CONFIDENCE_THRESHOLD`

**Issue**: Agent stops on all speech
- Check `IGNORED_WORDS` list isn't too broad
- Verify agent speaking state detection
- Review logs for false positives

**Issue**: Confidence filtering not working
- Ensure STT provider returns confidence scores
- Check `MIN_CONFIDENCE_THRESHOLD` value (0.0-1.0)
- Some STT providers may not provide confidence

## Performance Testing

Test real-time performance:

1. **Latency**: Filler detection should add < 1ms overhead
2. **Responsiveness**: Real interruptions should stop agent within 200-300ms
3. **Accuracy**: 95%+ accuracy in distinguishing fillers from real speech

## Automated Testing (Future)

To create automated tests:

```python
import pytest
from unittest.mock import Mock
from enhanced_agent import EnhancedAgent
from livekit.agents import stt

@pytest.mark.asyncio
async def test_filler_ignored_during_speech():
    agent = EnhancedAgent(instructions="Test")
    # Create mock STT event
    event = Mock(spec=stt.SpeechEvent)
    event.alternatives = [Mock(text="umm", confidence=0.95)]
    
    # Test should ignore this
    # ... implement test logic
```

## Load Testing

For production readiness, test with:
- Multiple concurrent users (10+)
- Rapid turn-taking (< 500ms between turns)
- Background noise scenarios
- Various accent and language combinations

## Test Checklist

Before deployment:

- [ ] All unit tests pass (`test_filler_detection.py`)
- [ ] Console mode works correctly
- [ ] Development mode with LiveKit server works
- [ ] Filler words are ignored during agent speech
- [ ] Real interruptions stop agent immediately
- [ ] Fillers are registered when agent is quiet
- [ ] Mixed inputs handled correctly
- [ ] Confidence thresholding works
- [ ] Runtime configuration updates work
- [ ] Multi-language fillers work (if applicable)
- [ ] Logs show correct behavior
- [ ] No performance degradation
- [ ] Edge cases handled (empty strings, punctuation, etc.)

## Reporting Issues

When reporting issues, include:
1. Test scenario that failed
2. Logs with DEBUG level enabled
3. Configuration (`.env` values minus secrets)
4. STT provider and model used
5. Expected vs actual behavior
