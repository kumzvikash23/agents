"""
Filler Word Detection and Filtering Module

This module provides intelligent filler word detection for LiveKit Agents,
preventing false interruptions during agent speech while maintaining
responsiveness to genuine user input.
"""

import logging
import os
import re
from dataclasses import dataclass, field
from typing import List, Optional, Set

logger = logging.getLogger(__name__)


@dataclass
class FillerDetectionConfig:
    """
    Configuration for filler word detection.
    
    Attributes:
        ignored_words: List of filler words/phrases to ignore (English)
        ignored_words_hindi: List of filler words/phrases in Hindi/Hinglish
        min_confidence: Minimum confidence threshold for transcriptions (0.0-1.0)
        enabled: Whether filler detection is enabled
        case_sensitive: Whether word matching is case-sensitive
        match_partial: Whether to match partial words (not recommended)
    """
    ignored_words: List[str] = field(default_factory=lambda: [
        'uh', 'um', 'umm', 'hmm', 'hm', 'err', 'er', 'ah', 'eh',
        'like', 'you know', 'basically', 'actually', 'literally',
        'haan', 'yeah', 'yep', 'okay', 'ok', 'mhm', 'uh huh'
    ])
    ignored_words_hindi: List[str] = field(default_factory=lambda: [
        'हाँ', 'हं', 'उम्म', 'आ', 'ए', 'अच्छा'
    ])
    min_confidence: float = 0.0  # 0.0 = no filtering, 1.0 = maximum filtering
    enabled: bool = True
    case_sensitive: bool = False
    match_partial: bool = False
    
    @classmethod
    def from_env(cls) -> "FillerDetectionConfig":
        """
        Load configuration from environment variables.
        
        Returns:
            FillerDetectionConfig instance with values from environment
        """
        ignored_words = os.getenv('IGNORED_WORDS', '').split(',')
        ignored_words = [w.strip() for w in ignored_words if w.strip()]
        
        ignored_words_hindi = os.getenv('IGNORED_WORDS_HINDI', '').split(',')
        ignored_words_hindi = [w.strip() for w in ignored_words_hindi if w.strip()]
        
        min_confidence = float(os.getenv('MIN_CONFIDENCE_THRESHOLD', '0.0'))
        enabled = os.getenv('FILLER_DETECTION_ENABLED', 'true').lower() == 'true'
        
        config = cls(
            ignored_words=ignored_words if ignored_words else cls().ignored_words,
            ignored_words_hindi=ignored_words_hindi if ignored_words_hindi else cls().ignored_words_hindi,
            min_confidence=min_confidence,
            enabled=enabled
        )
        
        logger.info(
            f"Filler detection config loaded from environment: "
            f"{len(config.ignored_words)} English words, "
            f"{len(config.ignored_words_hindi)} Hindi words, "
            f"min_confidence={config.min_confidence}, enabled={config.enabled}"
        )
        
        return config


class FillerDetector:
    """
    Core filler word detection and filtering logic.
    
    This class handles the intelligent detection of filler words and phrases,
    distinguishing between filler-only inputs and inputs containing valid speech.
    """
    
    def __init__(self, config: Optional[FillerDetectionConfig] = None):
        """
        Initialize the filler detector.
        
        Args:
            config: Configuration for filler detection. If None, loads from environment.
        """
        self.config = config or FillerDetectionConfig.from_env()
        self._update_ignored_words_set()
        
    def _update_ignored_words_set(self) -> None:
        """Update the internal set of ignored words for efficient lookup."""
        all_words = self.config.ignored_words + self.config.ignored_words_hindi
        
        if not self.config.case_sensitive:
            all_words = [w.lower() for w in all_words]
        
        self._ignored_words_set: Set[str] = set(all_words)
        
        # Also create phrase set for multi-word fillers
        self._ignored_phrases_set: Set[str] = {
            w for w in all_words if ' ' in w
        }
        
        logger.debug(
            f"Updated ignored words set: {len(self._ignored_words_set)} total words, "
            f"{len(self._ignored_phrases_set)} multi-word phrases"
        )
    
    def update_config(self, config: FillerDetectionConfig) -> None:
        """
        Update the configuration at runtime.
        
        Args:
            config: New configuration to use
        """
        self.config = config
        self._update_ignored_words_set()
        logger.info(f"Filler detector configuration updated: enabled={config.enabled}")
    
    def is_filler_only(
        self,
        text: str,
        confidence: Optional[float] = None,
        agent_speaking: bool = True
    ) -> bool:
        """
        Determine if the input text contains only filler words.
        
        This is the main method used to decide whether to ignore an interruption.
        
        Args:
            text: Transcribed text to analyze
            confidence: Confidence score from STT (0.0-1.0)
            agent_speaking: Whether the agent is currently speaking
            
        Returns:
            True if the text should be ignored (filler-only during agent speech),
            False otherwise
        """
        if not self.config.enabled:
            return False
        
        # Always register speech when agent is not speaking
        if not agent_speaking:
            logger.debug(f"[FILLER] Agent not speaking, registering input: '{text}'")
            return False
        
        # Check confidence threshold
        if confidence is not None and confidence < self.config.min_confidence:
            logger.info(
                f"[FILLER] Low confidence ({confidence:.2f}) input ignored: '{text}' "
                f"(threshold: {self.config.min_confidence})"
            )
            return True
        
        # Normalize text
        normalized_text = text.strip()
        if not normalized_text:
            return True  # Empty text is considered filler
        
        if not self.config.case_sensitive:
            normalized_text = normalized_text.lower()
        
        # Check if entire text is a known filler phrase
        if normalized_text in self._ignored_words_set:
            logger.info(f"[FILLER] Filler-only input ignored: '{text}' (agent speaking)")
            return True
        
        # Extract words and check if all are fillers
        words = self._extract_words(normalized_text)
        if not words:
            return True  # No valid words means filler-only
        
        # Check if all words are in the ignored set
        valid_words = []
        for word in words:
            if word not in self._ignored_words_set:
                valid_words.append(word)
        
        if not valid_words:
            # All words are fillers
            logger.info(
                f"[FILLER] Filler-only input ignored: '{text}' "
                f"(all words: {words}) (agent speaking)"
            )
            return True
        
        # Contains valid words - this is a real interruption
        logger.info(
            f"[FILLER] Valid interruption detected: '{text}' "
            f"(valid words: {valid_words}) (agent speaking)"
        )
        return False
    
    def _extract_words(self, text: str) -> List[str]:
        """
        Extract individual words from text, handling multi-word phrases.
        
        Args:
            text: Input text
            
        Returns:
            List of words
        """
        # First check for multi-word phrases
        remaining_text = text
        extracted_phrases = []
        
        for phrase in self._ignored_phrases_set:
            if phrase in remaining_text:
                remaining_text = remaining_text.replace(phrase, ' ')
                extracted_phrases.append(phrase)
        
        # Then extract individual words
        words = re.findall(r'\b\w+\b', remaining_text)
        
        # Combine phrases and words
        return extracted_phrases + words
    
    def should_ignore_transcript(
        self,
        text: str,
        confidence: Optional[float] = None,
        agent_speaking: bool = True,
        language: Optional[str] = None
    ) -> bool:
        """
        High-level method to determine if a transcript should be ignored.
        
        This method can be used as a drop-in filter in STT event handlers.
        
        Args:
            text: Transcribed text
            confidence: STT confidence score
            agent_speaking: Whether agent is currently speaking
            language: Detected language (optional, for future enhancements)
            
        Returns:
            True if the transcript should be ignored, False otherwise
        """
        result = self.is_filler_only(text, confidence, agent_speaking)
        
        if result:
            self._log_ignored_transcript(text, confidence, agent_speaking, language)
        else:
            self._log_valid_transcript(text, confidence, agent_speaking, language)
        
        return result
    
    def _log_ignored_transcript(
        self,
        text: str,
        confidence: Optional[float],
        agent_speaking: bool,
        language: Optional[str]
    ) -> None:
        """Log details about an ignored transcript."""
        extra_info = {
            'text': text,
            'confidence': confidence,
            'agent_speaking': agent_speaking,
            'language': language,
            'action': 'ignored'
        }
        conf_str = f"{confidence:.2f}" if confidence is not None else "N/A"
        logger.info(
            f"[FILLER IGNORED] text='{text}', "
            f"confidence={conf_str}, "
            f"agent_speaking={agent_speaking}",
            extra=extra_info
        )
    
    def _log_valid_transcript(
        self,
        text: str,
        confidence: Optional[float],
        agent_speaking: bool,
        language: Optional[str]
    ) -> None:
        """Log details about a valid transcript."""
        extra_info = {
            'text': text,
            'confidence': confidence,
            'agent_speaking': agent_speaking,
            'language': language,
            'action': 'processed'
        }
        conf_str = f"{confidence:.2f}" if confidence is not None else "N/A"
        logger.debug(
            f"[FILLER VALID] text='{text}', "
            f"confidence={conf_str}, "
            f"agent_speaking={agent_speaking}",
            extra=extra_info
        )
    
    def get_statistics(self) -> dict:
        """
        Get statistics about the filler detector configuration.
        
        Returns:
            Dictionary with detector statistics
        """
        return {
            'enabled': self.config.enabled,
            'total_ignored_words': len(self._ignored_words_set),
            'total_ignored_phrases': len(self._ignored_phrases_set),
            'min_confidence': self.config.min_confidence,
            'case_sensitive': self.config.case_sensitive,
            'english_words': len(self.config.ignored_words),
            'hindi_words': len(self.config.ignored_words_hindi),
        }


# Convenience function for quick checks
def is_filler_input(
    text: str,
    agent_speaking: bool = True,
    confidence: Optional[float] = None,
    config: Optional[FillerDetectionConfig] = None
) -> bool:
    """
    Quick helper function to check if input is filler-only.
    
    Args:
        text: Input text to check
        agent_speaking: Whether agent is currently speaking
        confidence: Optional confidence score
        config: Optional configuration (loads from env if not provided)
        
    Returns:
        True if input should be ignored (filler-only)
    """
    detector = FillerDetector(config)
    return detector.is_filler_only(text, confidence, agent_speaking)


if __name__ == "__main__":
    # Demo/testing code
    logging.basicConfig(level=logging.INFO)
    
    print("=== Filler Detection Demo ===\n")
    
    # Create detector with default config
    detector = FillerDetector()
    
    print(f"Configuration: {detector.get_statistics()}\n")
    
    # Test cases
    test_cases = [
        ("umm", True, 0.95, "Should be ignored - filler only during speech"),
        ("wait stop", True, 0.95, "Should NOT be ignored - valid interruption"),
        ("umm", False, 0.95, "Should NOT be ignored - agent not speaking"),
        ("umm okay stop", True, 0.95, "Should NOT be ignored - contains valid words"),
        ("hmm yeah", True, 0.4, "Should be ignored - low confidence"),
        ("hello there", True, 0.95, "Should NOT be ignored - valid speech"),
    ]
    
    print("Test Results:")
    print("-" * 80)
    for text, speaking, conf, description in test_cases:
        result = detector.should_ignore_transcript(text, conf, speaking)
        status = "✓ PASS" if (
            ("ignored" in description.lower() and result) or
            ("NOT be ignored" in description and not result)
        ) else "✗ FAIL"
        print(f"{status} | '{text}' | {description}")
    
    print("\n" + "=" * 80)
