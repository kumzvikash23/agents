"""
Simple Demo Script to Test Filler Detection

This script demonstrates the filler detection logic without requiring
a full LiveKit setup. Perfect for quick testing and validation.
"""

import logging
from filler_detection import FillerDetector, FillerDetectionConfig

logging.basicConfig(level=logging.INFO)


def demo_basic_detection():
    """Demonstrate basic filler detection."""
    print("\n" + "="*60)
    print("DEMO 1: Basic Filler Detection")
    print("="*60 + "\n")
    
    detector = FillerDetector()
    
    # Test cases
    inputs = [
        ("umm", True),
        ("wait", True),
        ("umm", False),
    ]
    
    print("Testing different scenarios:\n")
    for text, agent_speaking in inputs:
        result = detector.is_filler_only(text, agent_speaking=agent_speaking)
        action = "IGNORE" if result else "PROCESS"
        print(f"  Input: '{text:15}' | Agent Speaking: {str(agent_speaking):5} | Action: {action}")


def demo_confidence_filtering():
    """Demonstrate confidence-based filtering."""
    print("\n" + "="*60)
    print("DEMO 2: Confidence-Based Filtering")
    print("="*60 + "\n")
    
    config = FillerDetectionConfig(
        ignored_words=['uh', 'umm'],
        min_confidence=0.7  # Require 70% confidence
    )
    detector = FillerDetector(config)
    
    inputs = [
        ("hello", 0.5),   # Low confidence
        ("hello", 0.8),   # High confidence
        ("umm", 0.5),     # Low confidence filler
        ("umm", 0.8),     # High confidence filler
    ]
    
    print("Testing with 0.7 confidence threshold:\n")
    for text, confidence in inputs:
        result = detector.is_filler_only(text, confidence=confidence, agent_speaking=True)
        action = "IGNORE" if result else "PROCESS"
        print(f"  Input: '{text:15}' | Confidence: {confidence:3.1f} | Action: {action}")


def demo_mixed_inputs():
    """Demonstrate handling of mixed filler and valid words."""
    print("\n" + "="*60)
    print("DEMO 3: Mixed Filler and Valid Words")
    print("="*60 + "\n")
    
    detector = FillerDetector()
    
    inputs = [
        "umm okay stop",
        "uh wait",
        "hmm hmm hmm",
        "hello umm there",
    ]
    
    print("Testing mixed inputs (agent speaking):\n")
    for text in inputs:
        result = detector.is_filler_only(text, agent_speaking=True)
        action = "IGNORE" if result else "PROCESS"
        print(f"  Input: '{text:20}' | Action: {action}")


def demo_multi_language():
    """Demonstrate multi-language support."""
    print("\n" + "="*60)
    print("DEMO 4: Multi-Language Support")
    print("="*60 + "\n")
    
    config = FillerDetectionConfig(
        ignored_words=['uh', 'umm', 'haan'],
        ignored_words_hindi=['हाँ', 'उम्म']
    )
    detector = FillerDetector(config)
    
    inputs = [
        "umm",      # English filler
        "haan",     # Hinglish filler
        "हाँ",      # Hindi filler
        "hello",    # Valid English
    ]
    
    print("Testing multi-language fillers (agent speaking):\n")
    for text in inputs:
        result = detector.is_filler_only(text, agent_speaking=True)
        action = "IGNORE" if result else "PROCESS"
        print(f"  Input: '{text:15}' | Action: {action}")


def demo_runtime_updates():
    """Demonstrate runtime configuration updates."""
    print("\n" + "="*60)
    print("DEMO 5: Runtime Configuration Updates")
    print("="*60 + "\n")
    
    detector = FillerDetector()
    
    print("Initial configuration:")
    print(f"  Ignored words: {len(detector.config.ignored_words)} words")
    print(f"  Enabled: {detector.config.enabled}\n")
    
    # Test with current config
    result1 = detector.is_filler_only("basically", agent_speaking=True)
    print(f"  'basically' with initial config: {'IGNORE' if result1 else 'PROCESS'}")
    
    # Add new word
    new_config = detector.config
    new_config.ignored_words.append('basically')
    detector.update_config(new_config)
    
    print("\nAfter adding 'basically' to ignored words:")
    result2 = detector.is_filler_only("basically", agent_speaking=True)
    print(f"  'basically' with updated config: {'IGNORE' if result2 else 'PROCESS'}")
    
    # Disable detection
    new_config.enabled = False
    detector.update_config(new_config)
    
    print("\nAfter disabling filler detection:")
    result3 = detector.is_filler_only("umm", agent_speaking=True)
    print(f"  'umm' with detection disabled: {'IGNORE' if result3 else 'PROCESS'}")


def demo_statistics():
    """Show detector statistics."""
    print("\n" + "="*60)
    print("DEMO 6: Detector Statistics")
    print("="*60 + "\n")
    
    detector = FillerDetector()
    stats = detector.get_statistics()
    
    print("Current configuration:")
    for key, value in stats.items():
        print(f"  {key}: {value}")


def interactive_demo():
    """Interactive demo where user can test their own inputs."""
    print("\n" + "="*60)
    print("INTERACTIVE DEMO")
    print("="*60 + "\n")
    
    detector = FillerDetector()
    
    print("Test your own inputs! (type 'quit' to exit)")
    print("Format: <text> [agent_speaking=true/false] [confidence=0.0-1.0]\n")
    
    while True:
        try:
            user_input = input("\n> ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            
            if not user_input:
                continue
            
            # Parse input
            parts = user_input.split()
            text = parts[0]
            agent_speaking = True
            confidence = 0.95
            
            for part in parts[1:]:
                if 'speaking=' in part.lower():
                    agent_speaking = 'true' in part.lower()
                elif 'confidence=' in part.lower():
                    confidence = float(part.split('=')[1])
            
            # Test
            result = detector.is_filler_only(
                text,
                confidence=confidence,
                agent_speaking=agent_speaking
            )
            
            action = "IGNORE (filler-only)" if result else "PROCESS (valid speech)"
            print(f"\nResult: {action}")
            print(f"  Text: {text}")
            print(f"  Agent speaking: {agent_speaking}")
            print(f"  Confidence: {confidence}")
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error: {e}")
    
    print("\nDemo ended.")


def main():
    """Run all demos."""
    print("\n" + "🎤 FILLER DETECTION DEMO SUITE 🎤")
    
    demo_basic_detection()
    demo_confidence_filtering()
    demo_mixed_inputs()
    demo_multi_language()
    demo_runtime_updates()
    demo_statistics()
    
    print("\n" + "="*60)
    print("All demos completed!")
    print("="*60 + "\n")
    
    # Offer interactive demo
    response = input("Would you like to try the interactive demo? (y/n): ")
    if response.lower() in ['y', 'yes']:
        interactive_demo()
    
    print("\n✓ Demo suite finished.\n")


if __name__ == "__main__":
    main()
