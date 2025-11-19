# Architecture and Design Document

## Overview

This document explains the technical architecture of the LiveKit Voice Interruption Handling solution with intelligent filler word detection.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         User Input (Speech)                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                   LiveKit VAD (Silero)                          │
│  • Detects voice activity (START_OF_SPEECH, END_OF_SPEECH)      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                 Speech-to-Text (Deepgram)                       │
│  • Transcribes speech to text                                   │
│  • Provides confidence scores                                   │
│  • Fires INTERIM_TRANSCRIPT and FINAL_TRANSCRIPT events         │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│              EnhancedAgentActivity (Extension Layer)            │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  on_interim_transcript(event)                             │  │
│  │  ├─ Extract: text, confidence                             │  │
│  │  ├─ Check: is_agent_speaking()                            │  │
│  │  └─ Call: FillerDetector.should_ignore_transcript()       │  │
│  │      ├─ If True  → IGNORE (don't call parent method)      │  │
│  │      └─ If False → PROCESS (call parent, trigger action)  │  │
│  └───────────────────────────────────────────────────────────┘  │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  on_final_transcript(event)                               │  │
│  │  └─ Same logic as interim transcript                      │  │
│  └───────────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FillerDetector                              │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │  should_ignore_transcript(text, confidence, agent_speaking)│ │
│  │                                                            │  │
│  │  1. Check if agent is speaking                            │  │
│  │     └─ If NO → Return False (always register speech)      │  │
│  │                                                            │  │
│  │  2. Check confidence threshold                            │  │
│  │     └─ If confidence < threshold → Return True (ignore)   │  │
│  │                                                            │  │
│  │  3. Normalize text (lowercase, strip)                     │  │
│  │                                                            │  │
│  │  4. Check if entire text is a known filler phrase         │  │
│  │     └─ If YES → Return True (ignore)                      │  │
│  │                                                            │  │
│  │  5. Extract individual words                              │  │
│  │                                                            │  │
│  │  6. Check if ALL words are fillers                        │  │
│  │     ├─ If YES → Return True (ignore)                      │  │
│  │     └─ If NO  → Return False (contains valid words)       │  │
│  └───────────────────────────────────────────────────────────┘  │
└───────────────────────────┬─────────────────────────────────────┘
                            │
                ┌───────────┴──────────┐
                │                      │
                ▼                      ▼
        ┌──────────────┐       ┌──────────────┐
        │ IGNORE       │       │ PROCESS      │
        │ (Filler-only)│       │ (Valid speech)│
        └──────────────┘       └──────┬───────┘
                                      │
                                      ▼
                        ┌──────────────────────────┐
                        │ Interrupt Agent Speech   │
                        │ (if agent was speaking)  │
                        └──────────────────────────┘
```

## Core Components

### 1. FillerDetectionConfig
- **Purpose**: Configuration management
- **Responsibilities**:
  - Store lists of ignored words (English, Hindi, etc.)
  - Manage confidence threshold
  - Handle enable/disable state
  - Load configuration from environment variables
  
### 2. FillerDetector
- **Purpose**: Core detection logic
- **Responsibilities**:
  - Analyze transcribed text
  - Determine if text is filler-only
  - Apply confidence filtering
  - Handle multi-word phrases
  - Maintain word lookup sets for O(1) performance

### 3. EnhancedAgentActivity
- **Purpose**: Integration with LiveKit event system
- **Responsibilities**:
  - Override `on_interim_transcript()` and `on_final_transcript()`
  - Determine agent speaking state
  - Call FillerDetector at the right time
  - Decide whether to pass event to parent class
  - Maintain agent state awareness

### 4. EnhancedAgent
- **Purpose**: User-facing agent class
- **Responsibilities**:
  - Provide simple API for using filler detection
  - Store filler configuration
  - Create EnhancedAgentActivity instances
  - Support runtime configuration updates

## Key Design Decisions

### 1. Extension Layer Pattern
**Decision**: Implement as an extension layer, not by modifying LiveKit core code.

**Rationale**:
- Non-invasive: Works with any LiveKit version
- Maintainable: Easy to update when LiveKit updates
- Testable: Can be tested independently
- Optional: Can be disabled without affecting base functionality

**Implementation**: Override `on_interim_transcript()` and `on_final_transcript()` in a subclass.

### 2. Context-Aware Filtering
**Decision**: Only filter fillers when agent is speaking.

**Rationale**:
- Fillers are valid speech when agent is quiet
- User might be thinking or starting to speak
- Prevents loss of legitimate turn-taking signals

**Implementation**: Check `_is_agent_speaking()` before applying filters.

### 3. Confidence Thresholding
**Decision**: Support optional confidence-based filtering.

**Rationale**:
- Low-confidence transcriptions often indicate background noise
- Helps reduce false interruptions in noisy environments
- Configurable to allow flexibility

**Implementation**: Compare confidence score against configurable threshold.

### 4. Word-Based vs. Phrase-Based Detection
**Decision**: Support both individual words and multi-word phrases.

**Rationale**:
- Some fillers are phrases ("you know", "I mean")
- Flexible matching for different languages
- Efficient lookup with Set data structure

**Implementation**: Maintain separate sets for words and phrases.

### 5. Case-Insensitive Matching
**Decision**: Default to case-insensitive matching.

**Rationale**:
- STT output case varies by provider
- Users may whisper (affecting case detection)
- More robust in real-world scenarios

**Implementation**: Normalize to lowercase before comparison.

## Data Flow

### Scenario 1: Filler-only input during agent speech

```
User says "umm"
    ↓
VAD detects speech → START_OF_SPEECH event
    ↓
STT transcribes → "umm" (confidence: 0.95)
    ↓
on_interim_transcript() called
    ↓
EnhancedAgentActivity.on_interim_transcript()
    ├─ Check: agent_speaking = True
    ├─ Check: confidence = 0.95 (above threshold)
    ├─ Call: FillerDetector.should_ignore_transcript("umm", 0.95, True)
    │   ├─ Agent speaking? Yes
    │   ├─ Confidence OK? Yes
    │   └─ Is "umm" a filler? Yes → Return True
    └─ Result: True → IGNORE (don't call parent method)
    ↓
Agent continues speaking (no interruption)
```

### Scenario 2: Real interruption during agent speech

```
User says "wait stop"
    ↓
VAD detects speech → START_OF_SPEECH event
    ↓
STT transcribes → "wait stop" (confidence: 0.95)
    ↓
on_interim_transcript() called
    ↓
EnhancedAgentActivity.on_interim_transcript()
    ├─ Check: agent_speaking = True
    ├─ Check: confidence = 0.95 (above threshold)
    ├─ Call: FillerDetector.should_ignore_transcript("wait stop", 0.95, True)
    │   ├─ Agent speaking? Yes
    │   ├─ Confidence OK? Yes
    │   ├─ Extract words: ["wait", "stop"]
    │   └─ All fillers? No → Return False
    └─ Result: False → PROCESS (call parent method)
    ↓
Parent method triggers interruption
    ↓
Agent stops speaking
```

### Scenario 3: Filler when agent is quiet

```
User says "hmm"
    ↓
VAD detects speech → START_OF_SPEECH event
    ↓
STT transcribes → "hmm" (confidence: 0.95)
    ↓
on_interim_transcript() called
    ↓
EnhancedAgentActivity.on_interim_transcript()
    ├─ Check: agent_speaking = False
    ├─ Call: FillerDetector.should_ignore_transcript("hmm", 0.95, False)
    │   └─ Agent speaking? No → Return False (always register when quiet)
    └─ Result: False → PROCESS (call parent method)
    ↓
Speech registered as valid input
```

## Performance Considerations

### Time Complexity
- **Word lookup**: O(1) using Set data structure
- **Word extraction**: O(n) where n = number of characters in text
- **Overall**: O(n) per transcript event

### Space Complexity
- **Ignored words set**: O(m) where m = number of ignored words
- **Configuration**: O(1)
- **Overall**: O(m) one-time cost

### Latency
- **Added overhead**: < 1ms per transcript event
- **No network calls**: All processing is local
- **No blocking**: Runs synchronously in event handler

### Scalability
- **Concurrent users**: No shared state between sessions
- **Memory**: ~1-2 KB per agent instance
- **CPU**: Negligible impact on overall system

## Thread Safety

- **Event handlers**: Run in LiveKit's async event loop
- **Shared state**: None between different agent instances
- **Configuration updates**: Safe to update at runtime (no concurrent modification)

## Error Handling

### Missing Transcription
```python
if not ev.alternatives:
    return  # No text to process
```

### Missing Confidence Score
```python
confidence = ev.alternatives[0].confidence if ev.alternatives else None
if confidence is None:
    confidence = 1.0  # Assume high confidence if not provided
```

### Agent State Unknown
```python
def _is_agent_speaking(self) -> bool:
    # Multiple fallback checks
    if self._current_speech is not None:
        return True
    if self._speech_q:
        return True
    return self._session.agent_state == "speaking"
```

## Testing Strategy

### Unit Tests
- Test FillerDetector logic independently
- Verify all configuration options
- Test edge cases (empty strings, punctuation, etc.)

### Integration Tests
- Test with mock STT events
- Verify agent state detection
- Test runtime configuration updates

### End-to-End Tests
- Manual testing with real LiveKit server
- Automated tests using LiveKit's test framework
- Real-world scenario validation

## Future Enhancements

### Machine Learning Based Detection
- Train model on filler vs. non-filler speech patterns
- Adapt to user-specific filler patterns
- Improve accuracy for accented speech

### Phonetic Matching
- Handle accent variations ("um" vs. "ahm")
- Support transliteration
- Reduce false negatives

### Adaptive Learning
- Learn from user corrections
- Adjust thresholds based on environment
- Personalize filler detection per user

### Context-Aware Detection
- Consider conversation context
- Detect intentional vs. unintentional fillers
- Improve handling of conversational markers

## Dependencies

```
livekit-agents >= 1.0.0      # Core framework
livekit-plugins-silero       # VAD
livekit-plugins-deepgram     # STT
livekit-plugins-openai       # LLM
livekit-plugins-cartesia     # TTS
python-dotenv               # Configuration
```

## Configuration

### Environment Variables
```env
IGNORED_WORDS=uh,umm,hmm,haan
IGNORED_WORDS_HINDI=हाँ,हं,उम्म
MIN_CONFIDENCE_THRESHOLD=0.6
FILLER_DETECTION_ENABLED=true
```

### Runtime API
```python
agent.update_filler_config(
    ignored_words=['uh', 'umm'],
    min_confidence=0.7
)
```

## Monitoring and Logging

### Log Levels
- **INFO**: Configuration loaded, fillers ignored/processed
- **DEBUG**: Detailed decision-making process
- **WARNING**: Unexpected conditions
- **ERROR**: Critical failures

### Log Format
```
[FILLER IGNORED] text='umm', confidence=0.95, agent_speaking=True
[FILLER VALID] text='wait', confidence=0.92, agent_speaking=True
```

### Metrics (Future)
- Filler detection rate
- False positive/negative rates
- Performance metrics (latency)
- Configuration effectiveness

## Security Considerations

- No external API calls (all processing is local)
- No PII stored (transcripts processed in memory only)
- Configuration via environment variables (secrets not hardcoded)
- No file system access required

## Compliance

- **Privacy**: No transcript logging to external services
- **Data retention**: Transcripts not persisted
- **GDPR**: No personal data stored
- **Audit**: All decisions logged for debugging
