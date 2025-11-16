"""Prompt generation with fast approximate token counting for load testing."""

import random
from typing import Optional


class PromptGenerator:
    """
    Generates prompts with specified token counts for load testing.
    
    Uses character-based approximation for fast token counting (~4 chars per token).
    """

    # Approximate characters per token for English text
    CHARS_PER_TOKEN = 4.0

    def __init__(self, tokenizer_name: str = "gpt-4"):
        """
        Initialize the prompt generator.
        
        Args:
            tokenizer_name: Name of the model (kept for API compatibility, not used).
        """
        # Base text patterns for efficient generation
        self._base_patterns = [
            "The quick brown fox jumps over the lazy dog. ",
            "Lorem ipsum dolor sit amet, consectetur adipiscing elit. ",
            "In a world of artificial intelligence and machine learning, ",
            "Data science and analytics drive modern decision making. ",
            "Cloud computing enables scalable infrastructure solutions. ",
        ]
        
        # Cache token counts for base patterns
        self._pattern_token_counts = [
            self.count_tokens(pattern) for pattern in self._base_patterns
        ]

    def count_tokens(self, text: str) -> int:
        """
        Estimate the number of tokens in the given text.
        
        Uses a simple approximation of ~4 characters per token.
        
        Args:
            text: The text to count tokens for.
            
        Returns:
            The estimated number of tokens in the text.
        """
        return int(len(text) / self.CHARS_PER_TOKEN)

    def generate_prompt(self, target_tokens: int, seed: Optional[int] = 42) -> str:
        """
        Generate a prompt with approximately the target token count.
        
        The generated prompt will be within 5% of the target token count.
        Uses repeating text patterns for efficient generation.
        
        Args:
            target_tokens: The desired number of tokens in the prompt.
            seed: Random seed for deterministic generation. If None, generation
                 will be non-deterministic.
                 
        Returns:
            A string prompt with token count within 5% of target_tokens.
            
        Raises:
            ValueError: If target_tokens is less than 1.
        """
        if target_tokens < 1:
            raise ValueError("target_tokens must be at least 1")
        
        # Set random seed for deterministic generation
        if seed is not None:
            random.seed(seed)
        
        # Start with a base pattern (use seed to vary starting pattern)
        if seed is not None:
            pattern_idx = seed % len(self._base_patterns)
        else:
            pattern_idx = random.randint(0, len(self._base_patterns) - 1)
        
        # Use the selected pattern
        pattern = self._base_patterns[pattern_idx]
        
        # Use cached token count for the pattern
        pattern_tokens = self._pattern_token_counts[pattern_idx]
        
        # Calculate how many repetitions we need (rough estimate)
        # Aim slightly under target to avoid overshooting
        estimated_reps = int(target_tokens / pattern_tokens * 0.95)
        
        # Build the bulk of the prompt efficiently
        if estimated_reps > 0:
            prompt = pattern * estimated_reps
        else:
            prompt = pattern
        
        # Check current token count
        current_tokens = self.count_tokens(prompt)
        
        # Calculate tolerance (5% of target)
        tolerance = int(target_tokens * 0.05)
        min_tokens = target_tokens - tolerance
        max_tokens = target_tokens + tolerance
        
        # Add more text if needed
        while current_tokens < min_tokens:
            # Add another pattern
            prompt += pattern
            new_tokens = self.count_tokens(prompt)
            
            # If we overshot, try adding partial pattern instead
            if new_tokens > max_tokens:
                # Remove the last addition and add words incrementally
                prompt = prompt[:-len(pattern)]
                words = pattern.split()
                for word in words:
                    test_prompt = prompt + word + " "
                    test_tokens = self.count_tokens(test_prompt)
                    if test_tokens > max_tokens:
                        break
                    prompt = test_prompt
                    current_tokens = test_tokens
                    if current_tokens >= min_tokens:
                        break
                break
            
            current_tokens = new_tokens
        
        # Trim if we're over the max
        if current_tokens > max_tokens:
            words = prompt.split()
            while current_tokens > max_tokens and len(words) > 1:
                words.pop()
                prompt = " ".join(words)
                current_tokens = self.count_tokens(prompt)
        
        return prompt
