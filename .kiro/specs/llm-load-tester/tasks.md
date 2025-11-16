# Implementation Plan

- [x] 1. Set up project structure and dependencies





  - Create Python package structure with `llm_load_tester` module
  - Set up `pyproject.toml` with all required dependencies (aiohttp, tiktoken, numpy, pydantic, rich)
  - Create `__init__.py` files for package initialization
  - Set up basic CLI entry point in `__main__.py`
  - _Requirements: 6.1, 6.2_

- [x] 2. Implement configuration management





  - Create `LoadTestConfig` dataclass with validation using pydantic
  - Implement `TestConfiguration` dataclass for individual test scenarios
  - Add `get_test_configurations()` method to generate all 6 test combinations
  - Implement `from_file()` class method to load YAML configuration with environment variable substitution
  - Implement `from_args()` class method to parse CLI arguments
  - Support both `requests_per_config` and `duration_seconds` parameters with validation
  - _Requirements: 1.1, 1.2, 2.1, 6.1, 6.2, 6.3, 6.4, 6.5, 6.6_

- [x] 3. Implement prompt generator with token counting






  - Create `PromptGenerator` class with tiktoken integration
  - Implement `count_tokens()` method using tiktoken encoder
  - Implement `generate_prompt()` method that creates text matching target token count within 5% tolerance
  - Use repeating text patterns for efficient prompt generation
  - Add seed parameter for deterministic generation
  - _Requirements: 1.3, 1.1_

- [x] 4. Implement core data models





  - Create `RequestMetrics` dataclass to store per-request measurements
  - Create `StatisticalMetrics` dataclass for percentile and RSD values
  - Create `ConfigurationResults` dataclass for aggregated test results
  - Add serialization methods for JSON export
  - _Requirements: 3.1, 3.2, 4.1, 4.2, 5.1, 5.2_


- [x] 5. Implement request executor with streaming support




  - Create `RequestExecutor` class with aiohttp session management
  - Implement `_build_request_payload()` to create OpenAI-compatible request body
  - Implement `execute_request()` async method with streaming response handling
  - Capture start time, time to first token (TTFT), and total time with millisecond precision
  - Extract input and output token counts from response
  - Handle streaming chunks to detect first token arrival
  - _Requirements: 1.4, 2.2, 2.3, 4.3, 4.4, 5.3, 5.4, 8.3_

- [x] 6. Implement error handling and retry logic










  - Create `ErrorHandler` class with retry logic
  - Implement `execute_with_retry()` with exponential backoff (max 3 retries)
  - Implement `is_retryable_error()` to distinguish retryable errors (429, 503)
  - Add error logging with context (timestamp, request ID, error message)
  - Ensure failed requests are marked but don't stop test execution
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 7. Implement statistics calculator





  - Create `StatisticsCalculator` class with numpy-based calculations
  - Implement `calculate_percentiles()` for 95th, 99th, 99.9th percentiles
  - Implement `calculate_rsd()` for relative standard deviation as percentage
  - Implement `calculate_throughput()` to compute tokens per second
  - Implement `compute_configuration_results()` to aggregate all metrics for a test configuration
  - Filter out failed requests from statistical calculations
  - _Requirements: 3.1, 3.2, 3.3, 4.1, 4.2, 5.1, 5.2, 9.2_

- [x] 8. Implement metrics collector





  - Create `MetricsCollector` class to aggregate request metrics
  - Implement `add_metric()` method for thread-safe metric storage
  - Implement `get_metrics_for_config()` to filter metrics by configuration
  - Implement `clear()` method to reset between test runs
  - _Requirements: 3.4, 4.1, 5.1_

- [x] 9. Implement test runner with concurrency control






  - Create `TestRunner` class to orchestrate test execution
  - Implement `run_all_tests()` to execute all 6 configurations sequentially
  - Implement `run_single_configuration()` with asyncio.Semaphore for concurrency limiting
  - Implement `_execute_request_batch()` to manage concurrent async requests
  - Support both request count and duration-based test termination
  - Stop generating new requests when either limit is reached
  - Generate prompts for each configuration using PromptGenerator
  - Collect metrics using MetricsCollector
  - Track total duration for throughput calculation
  - _Requirements: 1.3, 2.4, 3.4, 6.3, 6.4, 6.5, 6.6, 8.1, 8.2_

- [x] 10. Implement results reporter with multiple output formats





  - Create `ResultsReporter` class for output formatting
  - Implement `print_summary()` to display results in console using rich tables
  - Implement `_format_metrics_table()` to create ASCII table with all metrics
  - Implement `export_json()` to save results in JSON format
  - Implement `export_csv()` to save results in CSV format
  - Include all required metrics: throughput, percentiles, RSD, success rate
  - Group results by configuration (context size + reasoning mode)
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 9.4_

- [x] 11. Implement CLI interface





  - Create argument parser with all configuration options
  - Add arguments for endpoint URL, API key, model name
  - Add arguments for context sizes, reasoning modes, concurrency
  - Add mutually compatible arguments for request count and duration
  - Add arguments for output file paths (JSON, CSV)
  - Implement main() function to wire all components together
  - Add progress indicators using rich progress bars
  - Handle keyboard interrupts gracefully
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 7.3_

- [x] 12. Add client-side performance monitoring





  - Implement CPU usage monitoring during test execution
  - Log warnings if CPU usage exceeds 80%
  - Add memory usage tracking
  - Validate that client is not the bottleneck
  - _Requirements: 8.4_

- [x] 13. Create integration tests with mock endpoint





  - Set up mock OpenAI-compatible server using aioresponses
  - Write tests for streaming response handling
  - Test TTFT capture accuracy
  - Test concurrent request handling
  - Verify error handling with simulated failures
  - _Requirements: 9.1, 9.2, 9.3_

- [x] 14. Add example configuration files and documentation





  - Create example YAML configuration file
  - Add README with usage instructions and examples
  - Document CLI arguments and options
  - Include sample output formats
  - _Requirements: 7.3, 7.4_

- [ ] 15. Separate throughput metrics for input and output tokens
  - Update `StatisticsCalculator` to implement separate `calculate_input_throughput()` and `calculate_output_throughput()` methods
  - Modify `ConfigurationResults` dataclass to include both `input_throughput_tokens_per_sec` and `output_throughput_tokens_per_sec` fields
  - Update `compute_configuration_results()` to calculate and populate both throughput metrics
  - Update `ResultsReporter` to display both input and output throughput in console output and export formats
  - _Requirements: 3.1, 3.2, 3.4_
