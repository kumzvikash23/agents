"""
Enhanced LiveKit Agent with Filler Word Detection

This module extends the LiveKit Agent class to add intelligent filler word
detection, preventing false interruptions while maintaining responsiveness.
"""

import logging
from typing import Optional, Callable, Any
from livekit.agents import Agent, stt, vad
from livekit.agents.voice.agent_activity import AgentActivity
from filler_detection import FillerDetector, FillerDetectionConfig

logger = logging.getLogger(__name__)


class EnhancedAgentActivity(AgentActivity):
    """
    Extended AgentActivity that integrates filler detection.
    
    This class overrides key methods to intercept transcription events
    and apply filler filtering logic before they trigger interruptions.
    """
    
    def __init__(self, agent: Agent, sess: Any):
        super().__init__(agent, sess)
        
        # Get filler config from agent if available
        if hasattr(agent, '_filler_config') and agent._filler_config:
            self._filler_detector = FillerDetector(agent._filler_config)
        else:
            self._filler_detector = FillerDetector()
        
        logger.info(
            f"EnhancedAgentActivity initialized with filler detection: "
            f"{self._filler_detector.get_statistics()}"
        )
    
    def _is_agent_speaking(self) -> bool:
        """
        Determine if the agent is currently speaking.
        
        Returns:
            True if agent is speaking, False otherwise
        """
        # Check if there's a current speech that hasn't been interrupted
        if self._current_speech is not None and not self._current_speech.interrupted:
            return True
        
        # Check if there are queued speeches
        if self._speech_q:
            return True
        
        # Check agent state
        if hasattr(self._session, 'agent_state'):
            return self._session.agent_state == "speaking"
        
        return False
    
    def on_interim_transcript(self, ev: stt.SpeechEvent, *, speaking: bool | None) -> None:
        """
        Override to filter filler words from interim transcripts.
        
        Args:
            ev: Speech event containing the transcript
            speaking: Whether user is currently speaking (from VAD)
        """
        transcript = ev.alternatives[0].text if ev.alternatives else ""
        confidence = ev.alternatives[0].confidence if ev.alternatives else None
        
        agent_speaking = self._is_agent_speaking()
        
        # Check if this is filler-only input during agent speech
        if self._filler_detector.should_ignore_transcript(
            transcript,
            confidence=confidence,
            agent_speaking=agent_speaking
        ):
            # Ignore this transcript - don't call parent method
            logger.debug(
                f"[FILLER] Ignored interim transcript: '{transcript}' "
                f"(confidence={confidence}, agent_speaking={agent_speaking})"
            )
            return
        
        # Valid transcript - proceed with normal handling
        super().on_interim_transcript(ev, speaking=speaking)
    
    def on_final_transcript(self, ev: stt.SpeechEvent) -> None:
        """
        Override to filter filler words from final transcripts.
        
        Args:
            ev: Speech event containing the final transcript
        """
        transcript = ev.alternatives[0].text if ev.alternatives else ""
        confidence = ev.alternatives[0].confidence if ev.alternatives else None
        
        agent_speaking = self._is_agent_speaking()
        
        # Check if this is filler-only input during agent speech
        if self._filler_detector.should_ignore_transcript(
            transcript,
            confidence=confidence,
            agent_speaking=agent_speaking
        ):
            # Ignore this transcript
            logger.debug(
                f"[FILLER] Ignored final transcript: '{transcript}' "
                f"(confidence={confidence}, agent_speaking={agent_speaking})"
            )
            return
        
        # Valid transcript - proceed with normal handling
        super().on_final_transcript(ev)
    
    def on_vad_inference_done(self, ev: vad.VADEvent) -> None:
        """
        Override VAD inference to add additional filtering logic.
        
        This prevents very short utterances (likely fillers) from interrupting
        even if VAD detects them.
        
        Args:
            ev: VAD event
        """
        # If speech duration is very short, it might be a filler
        # We can add additional checks here if needed
        
        # For now, pass through to parent
        super().on_vad_inference_done(ev)
    
    def update_filler_config(self, config: FillerDetectionConfig) -> None:
        """
        Update filler detection configuration at runtime.
        
        Args:
            config: New configuration to use
        """
        self._filler_detector.update_config(config)
        logger.info("Filler detection configuration updated")
    
    def get_filler_statistics(self) -> dict:
        """
        Get current filler detection statistics.
        
        Returns:
            Dictionary with statistics
        """
        return self._filler_detector.get_statistics()


class EnhancedAgent(Agent):
    """
    Enhanced LiveKit Agent with integrated filler word detection.
    
    This agent automatically filters out filler words during speech,
    preventing false interruptions while maintaining responsiveness
    to genuine user input.
    
    Usage:
        agent = EnhancedAgent(
            instructions="You are a helpful assistant.",
            filler_config=FillerDetectionConfig(
                ignored_words=['uh', 'umm', 'hmm'],
                min_confidence=0.6
            )
        )
    """
    
    def __init__(
        self,
        *,
        filler_config: Optional[FillerDetectionConfig] = None,
        **kwargs
    ):
        """
        Initialize the enhanced agent.
        
        Args:
            filler_config: Configuration for filler detection (loads from env if None)
            **kwargs: All standard Agent parameters (instructions, llm, stt, tts, etc.)
        """
        super().__init__(**kwargs)
        
        # Store filler config so AgentActivity can access it
        self._filler_config = filler_config or FillerDetectionConfig.from_env()
        
        logger.info(
            f"EnhancedAgent initialized with filler detection enabled: "
            f"{self._filler_config.enabled}"
        )
    
    def _create_activity(self, sess: Any) -> AgentActivity:
        """
        Override to create our enhanced activity instead of standard one.
        
        Args:
            sess: Agent session
            
        Returns:
            EnhancedAgentActivity instance
        """
        return EnhancedAgentActivity(self, sess)
    
    def update_filler_config(
        self,
        ignored_words: Optional[list[str]] = None,
        ignored_words_hindi: Optional[list[str]] = None,
        min_confidence: Optional[float] = None,
        enabled: Optional[bool] = None
    ) -> None:
        """
        Update filler detection configuration at runtime.
        
        Args:
            ignored_words: New list of English filler words
            ignored_words_hindi: New list of Hindi filler words
            min_confidence: New minimum confidence threshold
            enabled: Enable or disable filler detection
        """
        if ignored_words is not None:
            self._filler_config.ignored_words = ignored_words
        if ignored_words_hindi is not None:
            self._filler_config.ignored_words_hindi = ignored_words_hindi
        if min_confidence is not None:
            self._filler_config.min_confidence = min_confidence
        if enabled is not None:
            self._filler_config.enabled = enabled
        
        # Update activity if it exists
        if hasattr(self, '_activity') and self._activity:
            self._activity.update_filler_config(self._filler_config)
        
        logger.info("EnhancedAgent filler configuration updated")
    
    def set_filler_detection_enabled(self, enabled: bool) -> None:
        """
        Enable or disable filler detection.
        
        Args:
            enabled: True to enable, False to disable
        """
        self.update_filler_config(enabled=enabled)
    
    def get_filler_config(self) -> FillerDetectionConfig:
        """
        Get current filler detection configuration.
        
        Returns:
            Current FillerDetectionConfig
        """
        return self._filler_config
    
    def add_filler_words(self, words: list[str], hindi: bool = False) -> None:
        """
        Add new filler words to the detection list.
        
        Args:
            words: List of words to add
            hindi: If True, adds to Hindi word list, else English
        """
        if hindi:
            self._filler_config.ignored_words_hindi.extend(words)
        else:
            self._filler_config.ignored_words.extend(words)
        
        # Update activity if it exists
        if hasattr(self, '_activity') and self._activity:
            self._activity.update_filler_config(self._filler_config)
        
        logger.info(f"Added {len(words)} new filler words ({'Hindi' if hindi else 'English'})")
    
    def remove_filler_words(self, words: list[str], hindi: bool = False) -> None:
        """
        Remove filler words from the detection list.
        
        Args:
            words: List of words to remove
            hindi: If True, removes from Hindi word list, else English
        """
        word_list = (
            self._filler_config.ignored_words_hindi if hindi
            else self._filler_config.ignored_words
        )
        
        for word in words:
            if word in word_list:
                word_list.remove(word)
        
        # Update activity if it exists
        if hasattr(self, '_activity') and self._activity:
            self._activity.update_filler_config(self._filler_config)
        
        logger.info(f"Removed {len(words)} filler words ({'Hindi' if hindi else 'English'})")


# Monkey-patch helper for existing Agent instances
def enable_filler_detection_on_agent(
    agent: Agent,
    config: Optional[FillerDetectionConfig] = None
) -> Agent:
    """
    Add filler detection capabilities to an existing Agent instance.
    
    This is a helper function for adding filler detection to agents that
    weren't created with EnhancedAgent.
    
    Args:
        agent: Existing Agent instance
        config: Filler detection configuration
        
    Returns:
        The same agent instance with filler detection enabled
    """
    # Store filler config on agent
    agent._filler_config = config or FillerDetectionConfig.from_env()
    
    # Replace the _create_activity method
    original_create_activity = agent._create_activity
    
    def enhanced_create_activity(sess: Any) -> AgentActivity:
        return EnhancedAgentActivity(agent, sess)
    
    agent._create_activity = enhanced_create_activity
    
    logger.info("Filler detection enabled on existing Agent instance")
    return agent


if __name__ == "__main__":
    # Demo code
    logging.basicConfig(level=logging.INFO)
    
    print("=== Enhanced Agent Demo ===\n")
    
    # Create an enhanced agent
    agent = EnhancedAgent(
        instructions="You are a helpful assistant.",
        filler_config=FillerDetectionConfig(
            ignored_words=['uh', 'umm', 'hmm', 'haan'],
            min_confidence=0.6,
            enabled=True
        )
    )
    
    print(f"Agent created with filler config: {agent.get_filler_config()}")
    print(f"\nFiller detection enabled: {agent.get_filler_config().enabled}")
    print(f"Ignored words: {agent.get_filler_config().ignored_words[:5]}... (showing first 5)")
    
    # Demonstrate runtime updates
    print("\n--- Runtime Configuration Updates ---")
    agent.add_filler_words(['basically', 'literally'])
    print("Added new filler words: 'basically', 'literally'")
    
    agent.set_filler_detection_enabled(False)
    print("Filler detection disabled")
    
    agent.set_filler_detection_enabled(True)
    print("Filler detection re-enabled")
    
    print("\n✓ Enhanced Agent module ready to use")
