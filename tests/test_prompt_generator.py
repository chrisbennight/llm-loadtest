"""Test script for PromptGenerator functionality."""

from llm_load_tester import PromptGenerator


def test_basic_generation():
    """Test basic prompt generation."""
    print("Test 1: Basic prompt generation")
    pg = PromptGenerator()
    
    target = 100
    prompt = pg.generate_prompt(target)
    actual = pg.count_tokens(prompt)
    
    tolerance = target * 0.05
    min_tokens = target - tolerance
    max_tokens = target + tolerance
    
    print(f"  Target: {target} tokens")
    print(f"  Actual: {actual} tokens")
    print(f"  Tolerance range: {min_tokens:.0f}-{max_tokens:.0f}")
    print(f"  Within tolerance: {min_tokens <= actual <= max_tokens}")
    assert min_tokens <= actual <= max_tokens, f"Token count {actual} not within 5% of {target}"
    print("  ✓ PASSED\n")


def test_different_sizes():
    """Test generation with different context sizes."""
    print("Test 2: Different context sizes")
    pg = PromptGenerator()
    
    sizes = [50, 500, 5000, 50000]
    
    for target in sizes:
        prompt = pg.generate_prompt(target)
        actual = pg.count_tokens(prompt)
        
        tolerance = target * 0.05
        min_tokens = target - tolerance
        max_tokens = target + tolerance
        
        within_tolerance = min_tokens <= actual <= max_tokens
        print(f"  Target: {target:6d} → Actual: {actual:6d} → Within 5%: {within_tolerance}")
        assert within_tolerance, f"Token count {actual} not within 5% of {target}"
    
    print("  ✓ PASSED\n")


def test_deterministic_generation():
    """Test that same seed produces same prompt."""
    print("Test 3: Deterministic generation with seed")
    pg = PromptGenerator()
    
    target = 1000
    seed = 42
    
    prompt1 = pg.generate_prompt(target, seed=seed)
    prompt2 = pg.generate_prompt(target, seed=seed)
    
    print(f"  Generated two prompts with seed={seed}")
    print(f"  Prompt 1 tokens: {pg.count_tokens(prompt1)}")
    print(f"  Prompt 2 tokens: {pg.count_tokens(prompt2)}")
    print(f"  Prompts identical: {prompt1 == prompt2}")
    
    assert prompt1 == prompt2, "Same seed should produce identical prompts"
    print("  ✓ PASSED\n")


def test_different_seeds():
    """Test that different seeds produce different prompts."""
    print("Test 4: Different seeds produce different prompts")
    pg = PromptGenerator()
    
    target = 1000
    
    prompt1 = pg.generate_prompt(target, seed=42)
    prompt2 = pg.generate_prompt(target, seed=123)
    
    print(f"  Generated two prompts with different seeds")
    print(f"  Prompt 1 tokens: {pg.count_tokens(prompt1)}")
    print(f"  Prompt 2 tokens: {pg.count_tokens(prompt2)}")
    print(f"  Prompts different: {prompt1 != prompt2}")
    
    assert prompt1 != prompt2, "Different seeds should produce different prompts"
    print("  ✓ PASSED\n")


def test_count_tokens():
    """Test token counting method."""
    print("Test 5: Token counting accuracy")
    pg = PromptGenerator()
    
    test_cases = [
        ("Hello world", "short text"),
        ("The quick brown fox jumps over the lazy dog.", "sentence"),
        ("This is a longer text with multiple sentences. " * 10, "repeated text"),
    ]
    
    for text, description in test_cases:
        count = pg.count_tokens(text)
        print(f"  {description}: {count} tokens")
        assert count > 0, "Token count should be positive"
    
    print("  ✓ PASSED\n")


def test_large_context():
    """Test generation with large context sizes."""
    print("Test 6: Large context sizes (200k tokens)")
    pg = PromptGenerator()
    
    target = 200000
    print(f"  Generating prompt with {target} tokens...")
    
    prompt = pg.generate_prompt(target)
    actual = pg.count_tokens(prompt)
    
    tolerance = target * 0.05
    min_tokens = target - tolerance
    max_tokens = target + tolerance
    
    within_tolerance = min_tokens <= actual <= max_tokens
    print(f"  Target: {target} → Actual: {actual} → Within 5%: {within_tolerance}")
    
    assert within_tolerance, f"Token count {actual} not within 5% of {target}"
    print("  ✓ PASSED\n")


def test_edge_cases():
    """Test edge cases."""
    print("Test 7: Edge cases")
    pg = PromptGenerator()
    
    # Very small prompt
    target = 5
    prompt = pg.generate_prompt(target)
    actual = pg.count_tokens(prompt)
    print(f"  Very small (target={target}): actual={actual}")
    
    # Verify error handling for invalid input
    try:
        pg.generate_prompt(0)
        print("  ✗ FAILED: Should raise ValueError for target_tokens=0")
        assert False
    except ValueError as e:
        print(f"  Correctly raised ValueError for target_tokens=0: {e}")
    
    print("  ✓ PASSED\n")


if __name__ == "__main__":
    print("=" * 60)
    print("PromptGenerator Test Suite")
    print("=" * 60 + "\n")
    
    try:
        test_basic_generation()
        test_different_sizes()
        test_deterministic_generation()
        test_different_seeds()
        test_count_tokens()
        test_large_context()
        test_edge_cases()
        
        print("=" * 60)
        print("All tests PASSED! ✓")
        print("=" * 60)
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        exit(1)
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
