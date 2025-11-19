"""
Test Suite for Filler Detection

This script tests the filler detection logic without requiring LiveKit setup.
Run this to verify that filler detection is working correctly.
"""

import logging
from filler_detection import FillerDetector, FillerDetectionConfig

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_test_suite():
    """Run comprehensive test suite for filler detection."""
    
    print("\n" + "=" * 80)
    print("FILLER DETECTION TEST SUITE")
    print("=" * 80 + "\n")
    
    # Create detector with test configuration
    config = FillerDetectionConfig(
        ignored_words=['uh', 'um', 'umm', 'hmm', 'hm', 'er', 'ah', 
                      'like', 'you know', 'haan', 'yeah', 'okay'],
        ignored_words_hindi=['हाँ', 'हं', 'उम्म'],
        min_confidence=0.6,
        enabled=True
    )
    detector = FillerDetector(config)
    
    print(f"Configuration: {detector.get_statistics()}\n")
    
    # Test cases: (text, agent_speaking, confidence, expected_result, description)
    test_cases = [
        # Scenario 1: Filler while agent speaks
        ("uh", True, 0.95, True, "Filler while agent speaks"),
        ("umm", True, 0.95, True, "Filler while agent speaks"),
        ("hmm", True, 0.95, True, "Filler while agent speaks"),
        ("haan", True, 0.95, True, "Filler while agent speaks"),
        
        # Scenario 2: Real interruption while agent speaks
        ("wait one second", True, 0.95, False, "Real interruption"),
        ("no not that one", True, 0.95, False, "Real interruption"),
        ("stop", True, 0.95, False, "Real interruption"),
        ("hold on", True, 0.95, False, "Real interruption"),
        
        # Scenario 3: Filler while agent quiet
        ("umm", False, 0.95, False, "Filler while agent quiet (should register)"),
        ("hmm", False, 0.95, False, "Filler while agent quiet (should register)"),
        
        # Scenario 4: Mixed filler and command
        ("umm okay stop", True, 0.95, False, "Mixed filler and command"),
        ("uh wait", True, 0.95, False, "Mixed filler and command"),
        ("hmm no", True, 0.95, False, "Mixed filler and command"),
        
        # Scenario 5: Low confidence (background murmur)
        ("hmm yeah", True, 0.4, True, "Low confidence - should ignore"),
        ("okay", True, 0.5, True, "Low confidence - should ignore"),
        
        # Scenario 6: Multiple fillers
        ("uh umm hmm", True, 0.95, True, "Multiple fillers only"),
        ("umm yeah okay", True, 0.95, True, "All words are fillers"),
        
        # Scenario 7: Real speech
        ("hello there", True, 0.95, False, "Real speech"),
        ("how are you", True, 0.95, False, "Real speech"),
        ("what's the weather", True, 0.95, False, "Real speech"),
        
        # Scenario 8: Multi-word fillers
        ("you know", True, 0.95, True, "Multi-word filler"),
        ("like you know", True, 0.95, True, "Multiple multi-word fillers"),
        
        # Scenario 9: Edge cases
        ("", True, 0.95, True, "Empty string"),
        ("   ", True, 0.95, True, "Whitespace only"),
        
        # Scenario 10: Hindi fillers
        ("हाँ", True, 0.95, True, "Hindi filler"),
        ("हं उम्म", True, 0.95, True, "Multiple Hindi fillers"),
    ]
    
    print("Test Results:")
    print("-" * 80)
    
    passed = 0
    failed = 0
    
    for text, agent_speaking, confidence, expected_ignored, description in test_cases:
        result = detector.should_ignore_transcript(
            text=text,
            confidence=confidence,
            agent_speaking=agent_speaking
        )
        
        # Check if result matches expectation
        if result == expected_ignored:
            status = "✓ PASS"
            passed += 1
        else:
            status = "✗ FAIL"
            failed += 1
        
        expected_str = "IGNORE" if expected_ignored else "PROCESS"
        actual_str = "IGNORE" if result else "PROCESS"
        
        print(
            f"{status:7} | "
            f"'{text:20}' | "
            f"Speaking:{str(agent_speaking):5} | "
            f"Conf:{confidence:4.2f} | "
            f"Expected:{expected_str:7} | "
            f"Got:{actual_str:7} | "
            f"{description}"
        )
    
    print("-" * 80)
    print(f"\nResults: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    
    if failed == 0:
        print("✓ All tests passed!")
    else:
        print(f"✗ {failed} test(s) failed")
    
    print("\n" + "=" * 80 + "\n")
    
    return failed == 0


def test_runtime_updates():
    """Test runtime configuration updates."""
    
    print("\n" + "=" * 80)
    print("RUNTIME CONFIGURATION UPDATE TESTS")
    print("=" * 80 + "\n")
    
    detector = FillerDetector()
    
    # Test 1: Add new words
    print("Test 1: Adding new filler words")
    initial_count = len(detector.config.ignored_words)
    detector.config.ignored_words.extend(['basically', 'literally'])
    detector._update_ignored_words_set()
    new_count = len(detector.config.ignored_words)
    
    assert new_count == initial_count + 2, "Failed to add new words"
    assert detector.is_filler_only("basically", agent_speaking=True), "New word not detected"
    print("✓ PASS: Successfully added new filler words\n")
    
    # Test 2: Update confidence threshold
    print("Test 2: Updating confidence threshold")
    new_config = FillerDetectionConfig(
        ignored_words=['uh'],
        min_confidence=0.8
    )
    detector.update_config(new_config)
    
    # Low confidence should be ignored
    result1 = detector.should_ignore_transcript("hello", 0.7, True)
    # High confidence should not be ignored
    result2 = detector.should_ignore_transcript("hello", 0.9, True)
    
    assert result1 == True, "Low confidence not filtered"
    assert result2 == False, "High confidence incorrectly filtered"
    print("✓ PASS: Confidence threshold working correctly\n")
    
    # Test 3: Enable/disable detection
    print("Test 3: Enable/disable detection")
    detector.config.enabled = False
    result = detector.should_ignore_transcript("uh", True, 0.95)
    assert result == False, "Detection not disabled"
    
    detector.config.enabled = True
    result = detector.should_ignore_transcript("uh", True, 0.95)
    assert result == True, "Detection not re-enabled"
    print("✓ PASS: Enable/disable working correctly\n")
    
    print("✓ All runtime update tests passed!")
    print("=" * 80 + "\n")


def test_edge_cases():
    """Test edge cases and boundary conditions."""
    
    print("\n" + "=" * 80)
    print("EDGE CASE TESTS")
    print("=" * 80 + "\n")
    
    detector = FillerDetector()
    
    test_cases = [
        ("UMM", True, 0.95, True, "Uppercase filler"),
        ("Umm", True, 0.95, True, "Mixed case filler"),
        ("umm.", True, 0.95, True, "Filler with punctuation"),
        ("umm?", True, 0.95, True, "Filler with question mark"),
        ("uh, umm, hmm", True, 0.95, True, "Fillers with commas"),
        ("umm... yeah", True, 0.95, True, "Fillers with ellipsis"),
        ("a", True, 0.95, False, "Single letter (not filler)"),
        ("I", True, 0.95, False, "Single letter pronoun"),
    ]
    
    passed = 0
    failed = 0
    
    for text, agent_speaking, confidence, expected, description in test_cases:
        result = detector.should_ignore_transcript(text, confidence, agent_speaking)
        
        if result == expected:
            print(f"✓ PASS: {description} - '{text}'")
            passed += 1
        else:
            print(f"✗ FAIL: {description} - '{text}' (expected {expected}, got {result})")
            failed += 1
    
    print(f"\nEdge case results: {passed} passed, {failed} failed")
    print("=" * 80 + "\n")
    
    return failed == 0


def main():
    """Run all tests."""
    
    print("\n🧪 Running Filler Detection Tests...\n")
    
    # Run test suites
    suite1_passed = run_test_suite()
    test_runtime_updates()
    suite3_passed = test_edge_cases()
    
    # Summary
    print("\n" + "=" * 80)
    print("FINAL SUMMARY")
    print("=" * 80)
    
    if suite1_passed and suite3_passed:
        print("✓ ALL TEST SUITES PASSED")
        print("\nThe filler detection module is working correctly!")
        print("You can now use it with the LiveKit agent.")
    else:
        print("✗ SOME TESTS FAILED")
        print("\nPlease review the failures above.")
    
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
