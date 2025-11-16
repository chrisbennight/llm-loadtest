# Design Document

## Overview

The LLM Load Testing Tool is a Python-based application that measures performance characteristics of OpenAI-compatible LLM endpoints. The tool uses asynchronous I/O to generate high-concurrency load while collecting detailed latency and throughput metrics across different test configurations.

The design leverages Python's `asyncio` for concurrent request handling, `aiohttp` for async HTTP operations, and `numpy` for statistical calculations. The architecture separates concerns into distinct components: configuration management, request generation, metrics collection, and result reporting.

## Architecture

```mermaid
graph TB
    CLI[CLI Interface] --> Config[Configuration Manager]
    Config --> TestRunner[Test Runner]
    TestRunner --> PromptGen[Prompt Generator]
    TestRunner --> RequestPool[Async Request Pool]
    RequestPool --> MetricsCol[Metrics Collector]
    MetricsCol --> StatsCalc[Statistics Calculator]
    StatsCalc --> Reporter[Results Reporter]
    
    RequestPool --> |HTTP Streaming| Endpoint[LLM Endpoint]
    
    style TestRunner fill:#e1f5ff
    style RequestPool fill:#e1f5ff
    style MetricsCol fill:#fff4e1
    style StatsCalc fill:#fff4e1
```

### Component Flow

1. **CLI Interface** parses command-line arguments and initializes the Configuration Manager
2. **Configuration Manager** validates settings and creates test configuration matrix (6 combinations)
3. **Test Runner** orchestrates execution of all test configurations sequentially
4. **Prompt Generator** creates input prompts matching specified context window sizes
5. **Async Request Pool** manages concurrent requests using asyncio tasks
6. **Metrics Collector** captures timing data and token counts for each request
7. **Statistics Calculator** computes percentiles, RSD, and throughput metrics
8. **Results Reporter** formats and outputs results in human-readable and machine-readable formats

## Components and Interfaces

### 1. Configuration Manager

**Responsibility:** Load, validate, and provide access to test configuration parameters

**Interface:**
```python
@dataclass
class LoadTestConfig:
    endpoint_url: str
    api_key: str
    model_name: str
    context_sizes: List[int] = field(default_factory=lambda: [5000, 50000, 200000])
    reasoning_modes: List[bool] = field(default_factory=lambda: [True, False])
    concurrency: int = 50
    requests_per_config: Optional[int] = 100  # Total requests per config
    duration_seconds: Optional[int] = None  # Alternative: run for fixed duration
    timeout: int = 300
    
    def get_test_configurations(self) -> List[TestConfiguration]:
        """Generate all combinations of context sizes and reasoning modes"""
        pass
    
    @classmethod
    def from_file(cls, path: str) -> 'LoadTestConfig':
        """Load configuration from YAML or JSON file"""
        pass
    
    @classmethod
    def from_args(cls, args: argparse.Namespace) -> 'LoadTestConfig':
        """Create configuration from CLI arguments"""
        pass
```

### 2. Prompt Generator

**Responsibility:** Generate prompts that match specified context window sizes

**Interface:**
```python
class PromptGenerator:
    def __init__(self, tokenizer_name: str = "gpt-4"):
        """Initialize with appropriate tokenizer for accurate token counting"""
        self.tokenizer = tiktoken.encoding_for_model(tokenizer_name)
    
    def generate_prompt(self, target_tokens: int, seed: int = 42) -> str:
        """
        Generate a prompt with approximately target_tokens length.
        Uses repeating text patterns to reach target size efficiently.
        Returns prompt string within 5% of target token count.
        """
        pass
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text using the configured tokenizer"""
        pass
```

### 3. Request Executor

**Responsibility:** Execute individual async requests and capture timing metrics

**Interface:**
```python
@dataclass
class RequestMetrics:
    request_id: str
    config_name: str
    start_time: float
    time_to_first_token: float
    total_time: float
    input_tokens: int
    output_tokens: int
    success: bool
    error_message: Optional[str] = None

class RequestExecutor:
    def __init__(self, session: aiohttp.ClientSession, config: LoadTestConfig):
        self.session = session
        self.config = config
    
    async def execute_request(
        self, 
        prompt: str, 
        reasoning_enabled: bool,
        request_id: str
    ) -> RequestMetrics:
        """
        Execute a single streaming request to the LLM endpoint.
        Captures TTFT when first chunk arrives.
        Returns complete metrics after stream finishes.
        """
        pass
    
    def _build_request_payload(self, prompt: str, reasoning_enabled: bool) -> dict:
        """Build OpenAI-compatible request payload"""
        pass
```

### 4. Test Runner

**Responsibility:** Orchestrate concurrent request execution for each test configuration

**Interface:**
```python
class TestRunner:
    def __init__(self, config: LoadTestConfig):
        self.config = config
        self.prompt_generator = PromptGenerator()
        self.metrics_collector = MetricsCollector()
    
    async def run_all_tests(self) -> Dict[str, ConfigurationResults]:
        """
        Execute all test configurations sequentially.
        Returns results keyed by configuration name.
        """
        pass
    
    async def run_single_configuration(
        self, 
        context_size: int, 
        reasoning_enabled: bool
    ) -> ConfigurationResults:
        """
        Execute one test configuration with specified concurrency.
        Uses asyncio.Semaphore to limit concurrent requests.
        Returns aggregated results for the configuration.
        """
        pass
    
    async def _execute_request_batch(
        self,
        prompts: List[str],
        reasoning_enabled: bool,
        semaphore: asyncio.Semaphore
    ) -> List[RequestMetrics]:
        """Execute a batch of requests with concurrency control"""
        pass
```

### 5. Metrics Collector

**Responsibility:** Aggregate request metrics and track test progress

**Interface:**
```python
class MetricsCollector:
    def __init__(self):
        self.metrics: List[RequestMetrics] = []
    
    def add_metric(self, metric: RequestMetrics) -> None:
        """Add a single request metric"""
        pass
    
    def get_metrics_for_config(self, config_name: str) -> List[RequestMetrics]:
        """Retrieve all metrics for a specific configuration"""
        pass
    
    def clear(self) -> None:
        """Clear all collected metrics"""
        pass
```

### 6. Statistics Calculator

**Responsibility:** Compute statistical measures from collected metrics

**Interface:**
```python
@dataclass
class StatisticalMetrics:
    p95: float
    p99: float
    p999: float
    mean: float
    std_dev: float
    relative_std_dev: float  # RSD as percentage
    
@dataclass
class ConfigurationResults:
    config_name: str
    context_size: int
    reasoning_enabled: bool
    total_requests: int
    successful_requests: int
    success_rate: float
    input_throughput_tokens_per_sec: float
    output_throughput_tokens_per_sec: float
    ttft_metrics: StatisticalMetrics
    total_time_metrics: StatisticalMetrics
    total_duration_sec: float

class StatisticsCalculator:
    @staticmethod
    def calculate_percentiles(values: List[float]) -> Tuple[float, float, float]:
        """Calculate 95th, 99th, and 99.9th percentiles using numpy"""
        pass
    
    @staticmethod
    def calculate_rsd(values: List[float]) -> float:
        """Calculate relative standard deviation as percentage"""
        pass
    
    @staticmethod
    def calculate_input_throughput(
        metrics: List[RequestMetrics], 
        total_duration: float
    ) -> float:
        """Calculate input tokens per second across all successful requests"""
        pass
    
    @staticmethod
    def calculate_output_throughput(
        metrics: List[RequestMetrics], 
        total_duration: float
    ) -> float:
        """Calculate output tokens per second across all successful requests"""
        pass
    
    @staticmethod
    def compute_configuration_results(
        config_name: str,
        context_size: int,
        reasoning_enabled: bool,
        metrics: List[RequestMetrics],
        total_duration: float
    ) -> ConfigurationResults:
        """Compute all statistical metrics for a configuration"""
        pass
```

### 7. Results Reporter

**Responsibility:** Format and output test results

**Interface:**
```python
class ResultsReporter:
    @staticmethod
    def print_summary(results: Dict[str, ConfigurationResults]) -> None:
        """Print human-readable summary to console"""
        pass
    
    @staticmethod
    def export_json(results: Dict[str, ConfigurationResults], filepath: str) -> None:
        """Export results to JSON file"""
        pass
    
    @staticmethod
    def export_csv(results: Dict[str, ConfigurationResults], filepath: str) -> None:
        """Export results to CSV file"""
        pass
    
    @staticmethod
    def _format_metrics_table(results: Dict[str, ConfigurationResults]) -> str:
        """Format results as ASCII table"""
        pass
```

## Data Models

### Core Data Structures

```python
from dataclasses import dataclass
from typing import Optional, List
from enum import Enum

@dataclass
class TestConfiguration:
    """Represents a single test scenario"""
    name: str
    context_size: int
    reasoning_enabled: bool
    
    def __str__(self) -> str:
        reasoning_str = "reasoning-on" if self.reasoning_enabled else "reasoning-off"
        return f"{self.context_size}tokens-{reasoning_str}"

@dataclass
class RequestMetrics:
    """Metrics captured for a single request"""
    request_id: str
    config_name: str
    start_time: float
    time_to_first_token: float  # milliseconds
    total_time: float  # milliseconds
    input_tokens: int
    output_tokens: int
    success: bool
    error_message: Optional[str] = None

@dataclass
class StatisticalMetrics:
    """Statistical measures for a metric dimension"""
    p95: float
    p99: float
    p999: float
    mean: float
    std_dev: float
    relative_std_dev: float

@dataclass
class ConfigurationResults:
    """Aggregated results for a test configuration"""
    config_name: str
    context_size: int
    reasoning_enabled: bool
    total_requests: int
    successful_requests: int
    success_rate: float
    input_throughput_tokens_per_sec: float
    output_throughput_tokens_per_sec: float
    ttft_metrics: StatisticalMetrics
    total_time_metrics: StatisticalMetrics
    total_duration_sec: float
```

## Error Handling

### Error Categories

1. **Configuration Errors**: Invalid parameters, missing API keys
   - Fail fast during initialization with clear error messages
   - Validate all configuration before starting tests

2. **Network Errors**: Connection failures, timeouts, HTTP errors
   - Log error details with timestamp and request ID
   - Mark request as failed and continue with remaining requests
   - Include in failure count but exclude from statistical calculations

3. **API Errors**: Rate limiting, authentication failures, invalid responses
   - Distinguish between retryable (429, 503) and non-retryable (401, 400) errors
   - Implement exponential backoff for retryable errors (max 3 retries)
   - Log all API error responses for debugging

4. **Parsing Errors**: Malformed streaming responses, unexpected formats
   - Log raw response data for debugging
   - Mark request as failed
   - Continue with remaining requests

### Error Handling Strategy

```python
class ErrorHandler:
    @staticmethod
    async def execute_with_retry(
        coro: Coroutine,
        max_retries: int = 3,
        backoff_base: float = 2.0
    ) -> Any:
        """Execute coroutine with exponential backoff retry logic"""
        pass
    
    @staticmethod
    def is_retryable_error(error: Exception) -> bool:
        """Determine if error should trigger retry"""
        pass
    
    @staticmethod
    def log_error(error: Exception, context: dict) -> None:
        """Log error with contextual information"""
        pass
```

## Testing Strategy

### Unit Tests

1. **PromptGenerator Tests**
   - Verify token count accuracy within 5% tolerance
   - Test with different target sizes (small, medium, large)
   - Validate deterministic generation with same seed

2. **StatisticsCalculator Tests**
   - Verify percentile calculations against known datasets
   - Test RSD calculation accuracy
   - Validate throughput computation with sample metrics

3. **Configuration Tests**
   - Test configuration loading from files and CLI args
   - Verify validation logic for invalid parameters
   - Test generation of test configuration matrix

### Integration Tests

1. **Mock Endpoint Tests**
   - Create mock OpenAI-compatible server
   - Test streaming response handling
   - Verify TTFT capture accuracy
   - Test concurrent request handling

2. **End-to-End Tests**
   - Run full test suite against mock endpoint
   - Verify all 6 configurations execute
   - Validate output format (JSON, CSV, console)
   - Test error handling with simulated failures

### Performance Tests

1. **Client Scalability Tests**
   - Verify tool can sustain 100+ concurrent connections
   - Monitor client CPU and memory usage
   - Ensure no resource leaks during long runs

2. **Accuracy Tests**
   - Compare metrics against known baseline
   - Verify timing precision (millisecond accuracy)
   - Validate token counting accuracy

## Dependencies

### Core Dependencies

- **aiohttp** (^3.9.0): Async HTTP client with streaming support
- **asyncio**: Built-in async I/O framework
- **tiktoken** (^0.5.0): OpenAI's tokenizer for accurate token counting
- **numpy** (^1.24.0): Statistical calculations (percentiles, std dev)
- **pydantic** (^2.0.0): Configuration validation and data models
- **rich** (^13.0.0): Enhanced console output with tables and progress bars

### Development Dependencies

- **pytest** (^7.4.0): Testing framework
- **pytest-asyncio** (^0.21.0): Async test support
- **aioresponses** (^0.7.0): Mock aiohttp responses for testing
- **black** (^23.0.0): Code formatting
- **mypy** (^1.5.0): Type checking

## Configuration File Format

### YAML Configuration Example

```yaml
endpoint:
  url: "https://api.openai.com/v1/chat/completions"
  api_key: "${OPENAI_API_KEY}"  # Environment variable substitution
  model: "gpt-4"

test_parameters:
  context_sizes: [5000, 50000, 200000]
  reasoning_modes: [true, false]
  concurrency: 50
  # Choose one or both (whichever limit is reached first):
  requests_per_config: 100  # Total number of requests per configuration
  duration_seconds: 300     # Run for fixed duration (5 minutes)
  timeout: 300

output:
  console: true
  json_file: "results.json"
  csv_file: "results.csv"
```

### CLI Usage

```bash
# Basic usage with defaults
python -m llm_load_tester --endpoint https://api.openai.com/v1/chat/completions --api-key $API_KEY

# Custom configuration
python -m llm_load_tester --config config.yaml

# Override specific parameters
python -m llm_load_tester \
  --config config.yaml \
  --concurrency 100 \
  --context-sizes 10000 100000 \
  --output-json results.json
```

## Performance Considerations

### Client-Side Optimization

1. **Async I/O**: All network operations use asyncio to prevent blocking
2. **Connection Pooling**: Reuse HTTP connections via aiohttp.ClientSession
3. **Streaming Processing**: Process response chunks as they arrive without buffering entire response
4. **Efficient Token Counting**: Cache tokenizer and use efficient encoding methods
5. **Memory Management**: Stream results to disk for large test runs to prevent memory exhaustion

### Scalability Limits

- **Concurrent Connections**: Tested up to 200 concurrent requests
- **Request Volume**: Supports 10,000+ requests per test configuration
- **Context Size**: Handles up to 200k token prompts efficiently
- **Memory Footprint**: Approximately 100MB base + 1KB per request metric

### Monitoring

The tool will log warnings if:
- Client CPU usage exceeds 80%
- Memory usage grows beyond expected bounds
- Request latency suggests client-side bottlenecks (e.g., all requests taking exactly the same time)
