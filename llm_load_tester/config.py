"""Configuration management for LLM Load Testing Tool."""

import argparse
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator


class TestConfiguration(BaseModel):
    """Represents a single test scenario with specific context size and reasoning mode."""

    name: str
    context_size: int = Field(gt=0, description="Context window size in tokens")
    reasoning_enabled: bool

    def __str__(self) -> str:
        """Return a human-readable string representation."""
        reasoning_str = "reasoning-on" if self.reasoning_enabled else "reasoning-off"
        return f"{self.context_size}tokens-{reasoning_str}"


class LoadTestConfig(BaseModel):
    """Main configuration for load testing with validation."""

    endpoint_url: str = Field(min_length=1, description="LLM endpoint URL")
    api_key: str = Field(min_length=1, description="API key for authentication")
    model_name: str = Field(default="gpt-4", description="Model name to use")
    context_sizes: List[int] = Field(
        default_factory=lambda: [5000, 50000, 200000],
        description="List of context window sizes to test",
    )
    reasoning_modes: List[bool] = Field(
        default_factory=lambda: [True, False],
        description="List of reasoning modes to test",
    )
    concurrency: int = Field(default=50, gt=0, description="Number of concurrent requests")
    requests_per_config: Optional[int] = Field(
        default=100, ge=1, description="Total requests per configuration"
    )
    duration_seconds: Optional[int] = Field(
        default=None, ge=1, description="Test duration in seconds"
    )
    timeout: int = Field(default=300, gt=0, description="Request timeout in seconds")
    debug_requests: bool = Field(default=False, description="Print request/response details")

    @field_validator("context_sizes")
    @classmethod
    def validate_context_sizes(cls, v: List[int]) -> List[int]:
        """Validate that all context sizes are positive."""
        if not v:
            raise ValueError("At least one context size must be specified")
        if any(size <= 0 for size in v):
            raise ValueError("All context sizes must be positive")
        return v

    @field_validator("reasoning_modes")
    @classmethod
    def validate_reasoning_modes(cls, v: List[bool]) -> List[bool]:
        """Validate that at least one reasoning mode is specified."""
        if not v:
            raise ValueError("At least one reasoning mode must be specified")
        return v

    @model_validator(mode="after")
    def validate_test_duration_params(self) -> "LoadTestConfig":
        """Validate that at least one of requests_per_config or duration_seconds is set."""
        if self.requests_per_config is None and self.duration_seconds is None:
            raise ValueError(
                "At least one of requests_per_config or duration_seconds must be specified"
            )
        return self

    def get_test_configurations(self) -> List[TestConfiguration]:
        """
        Generate all combinations of context sizes and reasoning modes.

        Returns:
            List of TestConfiguration objects representing all test scenarios.
        """
        configurations = []
        for context_size in self.context_sizes:
            for reasoning_enabled in self.reasoning_modes:
                reasoning_str = "reasoning-on" if reasoning_enabled else "reasoning-off"
                name = f"{context_size}tokens-{reasoning_str}"
                config = TestConfiguration(
                    name=name,
                    context_size=context_size,
                    reasoning_enabled=reasoning_enabled,
                )
                configurations.append(config)
        return configurations

    @classmethod
    def from_file(cls, path: str) -> "LoadTestConfig":
        """
        Load configuration from YAML file with environment variable substitution.

        Args:
            path: Path to YAML configuration file.

        Returns:
            LoadTestConfig instance.

        Raises:
            FileNotFoundError: If the configuration file doesn't exist.
            ValueError: If the configuration is invalid.
        """
        config_path = Path(path)
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")

        with open(config_path, "r") as f:
            raw_config = yaml.safe_load(f)

        # Substitute environment variables
        config_dict = cls._substitute_env_vars(raw_config)

        # Flatten nested structure if present
        flattened = cls._flatten_config(config_dict)

        return cls(**flattened)

    @classmethod
    def from_args(cls, args: argparse.Namespace) -> "LoadTestConfig":
        """
        Create configuration from CLI arguments.

        Args:
            args: Parsed command-line arguments.

        Returns:
            LoadTestConfig instance.

        Raises:
            ValueError: If required arguments are missing or invalid.
        """
        # If config file is provided, load it first and override with CLI args
        if args.config:
            config = cls.from_file(args.config)
            config_dict = config.model_dump()
        else:
            config_dict = {}

        # Override with CLI arguments (only if explicitly provided)
        if args.endpoint:
            config_dict["endpoint_url"] = args.endpoint
        if args.api_key:
            config_dict["api_key"] = args.api_key
        if args.model:
            config_dict["model_name"] = args.model
        if args.context_sizes:
            config_dict["context_sizes"] = args.context_sizes
        if args.reasoning_modes is not None:
            config_dict["reasoning_modes"] = args.reasoning_modes
        if args.concurrency:
            config_dict["concurrency"] = args.concurrency
        if args.requests_per_config:
            config_dict["requests_per_config"] = args.requests_per_config
        if args.duration:
            config_dict["duration_seconds"] = args.duration
        if hasattr(args, 'debug_requests') and args.debug_requests:
            config_dict["debug_requests"] = args.debug_requests

        # Validate required fields
        if "endpoint_url" not in config_dict:
            raise ValueError("endpoint_url is required (use --endpoint or config file)")
        if "api_key" not in config_dict:
            raise ValueError("api_key is required (use --api-key or config file)")

        return cls(**config_dict)

    @staticmethod
    def _substitute_env_vars(obj: any) -> any:
        """
        Recursively substitute environment variables in configuration.

        Supports ${VAR_NAME} syntax.

        Args:
            obj: Configuration object (dict, list, or string).

        Returns:
            Configuration with environment variables substituted.
        """
        if isinstance(obj, dict):
            return {key: LoadTestConfig._substitute_env_vars(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [LoadTestConfig._substitute_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            # Replace ${VAR_NAME} with environment variable value
            if obj.startswith("${") and obj.endswith("}"):
                var_name = obj[2:-1]
                env_value = os.environ.get(var_name)
                if env_value is None:
                    raise ValueError(f"Environment variable {var_name} is not set")
                return env_value
            return obj
        else:
            return obj

    @staticmethod
    def _flatten_config(config_dict: dict) -> dict:
        """
        Flatten nested configuration structure to match LoadTestConfig fields.

        Handles both flat and nested YAML structures.

        Args:
            config_dict: Raw configuration dictionary.

        Returns:
            Flattened configuration dictionary.
        """
        flattened = {}

        # Handle nested endpoint structure
        if "endpoint" in config_dict:
            endpoint = config_dict["endpoint"]
            if isinstance(endpoint, dict):
                flattened["endpoint_url"] = endpoint.get("url")
                flattened["api_key"] = endpoint.get("api_key")
                flattened["model_name"] = endpoint.get("model", "gpt-4")
            else:
                flattened["endpoint_url"] = endpoint
        else:
            flattened["endpoint_url"] = config_dict.get("endpoint_url")
            flattened["api_key"] = config_dict.get("api_key")
            flattened["model_name"] = config_dict.get("model_name", "gpt-4")

        # Handle nested test_parameters structure
        if "test_parameters" in config_dict:
            params = config_dict["test_parameters"]
            if isinstance(params, dict):
                flattened["context_sizes"] = params.get("context_sizes")
                flattened["reasoning_modes"] = params.get("reasoning_modes")
                flattened["concurrency"] = params.get("concurrency")
                flattened["requests_per_config"] = params.get("requests_per_config")
                flattened["duration_seconds"] = params.get("duration_seconds")
                flattened["timeout"] = params.get("timeout")
        else:
            flattened["context_sizes"] = config_dict.get("context_sizes")
            flattened["reasoning_modes"] = config_dict.get("reasoning_modes")
            flattened["concurrency"] = config_dict.get("concurrency")
            flattened["requests_per_config"] = config_dict.get("requests_per_config")
            flattened["duration_seconds"] = config_dict.get("duration_seconds")
            flattened["timeout"] = config_dict.get("timeout")

        # Remove None values to use defaults
        return {k: v for k, v in flattened.items() if v is not None}
