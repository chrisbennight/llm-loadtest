# LLM Load Tester

A Python-based load testing tool for measuring performance metrics of OpenAI-compatible LLM endpoints. The tool evaluates throughput and latency characteristics across different context window sizes and reasoning modes to help you understand endpoint performance under various conditions.

## Features

- **Configurable Context Sizes**: Test with small (5K), medium (50K), and full (200K) token contexts
- **Reasoning Mode Testing**: Compare performance with reasoning enabled vs disabled
- **High Concurrency**: Asynchronous I/O supports 100+ concurrent requests
- **Comprehensive Metrics**: 
  - Separate Input and Output Throughput (tokens/second)
  - Time to First Token (TTFT) with percentiles (P95, P99, P99.9)
  - Total request time with percentiles
  - Relative Standard Deviation (RSD) for variability analysis
  - Success rate tracking
- **Multiple Output Formats**: Console tables, JSON, and CSV exports
- **Client Performance Monitoring**: Ensures measurements reflect server-side performance
- **Flexible Test Duration**: Run by request count or time duration
- **Graceful Error Handling**: Continues testing despite individual request failures

## Requirements

- Python 3.9 or higher
- OpenAI-compatible LLM endpoint (OpenAI, Azure OpenAI, or compatible services)
- API key for authentication

## Installation

### From Source

```bash
# Clone the repository
git clone <repository-url>
cd llm-load-tester

# Install in development mode
pip install -e .
```

### For Development

```bash
# Install with development dependencies
pip install -e ".[dev]"
```

## Quick Start

### Basic Usage with CLI Arguments

```bash
# Test an OpenAI endpoint
llm-load-tester \
  --endpoint https://api.openai.com/v1/chat/completions \
  --api-key YOUR_API_KEY \
  --model gpt-4 \
  --concurrency 50 \
  --requests-per-config 100
```

### Using a Configuration File

```bash
# Create a config file (see example_config.yaml)
llm-load-tester --config config.yaml
```

### Export Results

```bash
# Export to JSON and CSV
llm-load-tester \
  --config config.yaml \
  --output-json results.json \
  --output-csv results.csv
```

## Configuration

### Configuration File Format

The tool supports YAML configuration files with environment variable substitution. See `example_config.yaml` for a complete example.

```yaml
endpoint:
  url: "https://api.openai.com/v1/chat/completions"
  api_key: "${OPENAI_API_KEY}"  # Environment variable substitution
  model: "gpt-4"

test_parameters:
  context_sizes: [5000, 50000, 200000]  # Token counts for input prompts
  reasoning_modes: [true, false]         # Test with/without reasoning
  concurrency: 50                        # Concurrent requests
  requests_per_config: 100               # Total requests per configuration
  # duration_seconds: 300                # Alternative: run for fixed duration
  timeout: 300                           # Request timeout in seconds

output:
  console: true
  json_file: "results.json"
  csv_file: "results.csv"
```

### Environment Variables

Set your API key as an environment variable:

```bash
# Linux/Mac
export OPENAI_API_KEY="your-api-key-here"

# Windows (Command Prompt)
set OPENAI_API_KEY=your-api-key-here

# Windows (PowerShell)
$env:OPENAI_API_KEY="your-api-key-here"
```

## CLI Arguments

### Required Arguments (if not using config file)

- `--endpoint URL`: LLM endpoint URL
- `--api-key KEY`: API key for authentication

### Optional Arguments

- `--config PATH`: Path to YAML configuration file
- `--model NAME`: Model name (default: gpt-4)
- `--context-sizes SIZE [SIZE ...]`: Context window sizes in tokens (default: 5000 50000 200000)
- `--reasoning-modes BOOL [BOOL ...]`: Reasoning modes to test (default: true false)
- `--concurrency N`: Number of concurrent requests (default: 50)
- `--requests-per-config N`: Total requests per configuration (default: 100)
- `--duration N`: Test duration in seconds (alternative to --requests-per-config)
- `--timeout N`: Request timeout in seconds (default: 300)
- `--output-json PATH`: Export results to JSON file
- `--output-csv PATH`: Export results to CSV file
- `--no-console`: Disable console output (only export to files)
- `--verbose, -v`: Enable verbose logging

### CLI Examples

```bash
# Basic test with defaults
llm-load-tester --endpoint https://api.openai.com/v1/chat/completions --api-key $OPENAI_API_KEY

# Custom context sizes and concurrency
llm-load-tester \
  --config config.yaml \
  --context-sizes 10000 100000 \
  --concurrency 100

# Duration-based test (run for 5 minutes)
llm-load-tester \
  --config config.yaml \
  --duration 300

# Export results without console output
llm-load-tester \
  --config config.yaml \
  --output-json results.json \
  --output-csv results.csv \
  --no-console

# Verbose logging for debugging
llm-load-tester --config config.yaml --verbose
```

## Understanding the Results

### Console Output

The tool displays results in a rich table format with the following metrics:

- **Configuration**: Test scenario name (e.g., "5000tokens-reasoning-on")
- **Context Size**: Number of tokens in input prompt
- **Reasoning**: Whether reasoning mode was enabled (✓/✗)
- **Success Rate**: Percentage of successful requests
- **Input Throughput**: Input tokens processed per second
- **Output Throughput**: Output tokens generated per second
- **TTFT P95/P99/P99.9**: Time to First Token percentiles in milliseconds
- **TTFT RSD**: Relative Standard Deviation for TTFT (variability measure)
- **Total P95/P99/P99.9**: Total request time percentiles in milliseconds
- **Total RSD**: Relative Standard Deviation for total time

### Example Console Output

```
LLM Load Test Results

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┓
┃ Configuration             ┃ Context Size┃ Reasoning┃ Success Rate┃ Input Throughput ┃ Output Throughput ┃
┃                           ┃             ┃          ┃             ┃       (tokens/s) ┃        (tokens/s) ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━┩
│ 5000tokens-reasoning-on   │       5,000 │    ✓     │      98.0%  │          2450.00 │            245.32 │
│ 5000tokens-reasoning-off  │       5,000 │    ✗     │      99.0%  │          3124.50 │            312.45 │
│ 50000tokens-reasoning-on  │      50,000 │    ✓     │      97.0%  │          9938.00 │            198.76 │
│ 50000tokens-reasoning-off │      50,000 │    ✗     │      98.0%  │         12844.50 │            256.89 │
│ 200000tokens-reasoning-on │     200,000 │    ✓     │      95.0%  │         29046.00 │            145.23 │
│ 200000tokens-reasoning-off│     200,000 │    ✗     │      96.0%  │         37868.00 │            189.34 │
└───────────────────────────┴─────────────┴──────────┴─────────────┴──────────────────┴───────────────────┘
```

### JSON Output Format

```json
{
  "configurations": {
    "5000tokens-reasoning-on": {
      "config_name": "5000tokens-reasoning-on",
      "context_size": 5000,
      "reasoning_enabled": true,
      "total_requests": 100,
      "successful_requests": 98,
      "success_rate": 98.0,
      "input_throughput_tokens_per_sec": 2450.00,
      "output_throughput_tokens_per_sec": 245.32,
      "total_duration_sec": 45.67,
      "ttft_metrics": {
        "p95": 125.45,
        "p99": 156.78,
        "p999": 189.23,
        "mean": 98.34,
        "std_dev": 23.45,
        "relative_std_dev": 23.84
      },
      "total_time_metrics": {
        "p95": 2345.67,
        "p99": 2678.90,
        "p999": 3012.34,
        "mean": 1876.54,
        "std_dev": 345.67,
        "relative_std_dev": 18.42
      }
    }
  }
}
```

### CSV Output Format

The CSV file contains one row per configuration with all metrics in a flat structure:

```csv
config_name,context_size,reasoning_enabled,total_requests,successful_requests,success_rate,input_throughput_tokens_per_sec,output_throughput_tokens_per_sec,total_duration_sec,ttft_p95,ttft_p99,ttft_p999,ttft_mean,ttft_std_dev,ttft_rsd,total_time_p95,total_time_p99,total_time_p999,total_time_mean,total_time_std_dev,total_time_rsd
5000tokens-reasoning-on,5000,True,100,98,98.0,2450.00,245.32,45.67,125.45,156.78,189.23,98.34,23.45,23.84,2345.67,2678.90,3012.34,1876.54,345.67,18.42
```

## Interpreting Metrics

### Throughput (tokens/second)

The tool tracks throughput separately for input and output tokens:

**Input Throughput**
- Measures how fast the endpoint processes input tokens
- Higher is better
- Typically much higher than output throughput
- Useful for understanding prompt processing capacity

**Output Throughput**
- Measures how fast the endpoint generates output tokens
- Higher is better
- Usually the bottleneck in LLM inference
- Critical for understanding generation speed

**Throughput Ratio**
- The ratio between input and output throughput reveals processing characteristics
- Example: If input throughput is 2450 tokens/s and output is 245 tokens/s, the ratio is 10x
- This indicates the endpoint processes input 10x faster than it generates output

### Time to First Token (TTFT)

- Lower is better
- Measures responsiveness - how quickly the model starts generating output
- Critical for user experience in interactive applications
- P95/P99/P99.9 show tail latencies (worst-case scenarios)

### Total Request Time

- Lower is better
- Measures end-to-end latency for complete responses
- Includes both TTFT and generation time
- Important for batch processing scenarios

### Relative Standard Deviation (RSD)

- Lower is better
- Measures consistency/variability as a percentage
- RSD < 20%: Good consistency
- RSD 20-50%: Moderate variability
- RSD > 50%: High variability (investigate further)

### Success Rate

- Should be close to 100%
- Lower rates may indicate:
  - Rate limiting issues
  - Endpoint instability
  - Network problems
  - Configuration issues

## Client Performance Monitoring

The tool monitors client-side CPU and memory usage to ensure measurements reflect server-side performance:

```
Client Performance Monitoring

  Max CPU Usage: 45.2%
  Avg CPU Usage: 32.1%
  Max Memory Usage: 156.3 MB
  Avg Memory Usage: 142.7 MB
  CPU Warnings: 0

✓ Client performance was within acceptable limits
```

If CPU exceeds 80%, you'll see a warning suggesting to reduce concurrency.

## Troubleshooting

### High Error Rates

- Check API key validity
- Verify endpoint URL is correct
- Check rate limits on your account
- Reduce concurrency if hitting rate limits

### Client CPU Warnings

- Reduce `--concurrency` value
- Run on a more powerful machine
- Close other applications

### Timeout Errors

- Increase `--timeout` value
- Check network connectivity
- Verify endpoint is responsive

### Memory Issues

- Reduce `--requests-per-config`
- Use `--duration` instead for long-running tests
- Export results to files and use `--no-console`

## Advanced Usage

### Testing Custom Endpoints

The tool works with any OpenAI-compatible endpoint:

```bash
# Azure OpenAI
llm-load-tester \
  --endpoint https://YOUR_RESOURCE.openai.azure.com/openai/deployments/YOUR_DEPLOYMENT/chat/completions?api-version=2024-02-15-preview \
  --api-key YOUR_AZURE_KEY

# Local LLM server (e.g., vLLM, text-generation-inference)
llm-load-tester \
  --endpoint http://localhost:8000/v1/chat/completions \
  --api-key dummy-key
```

### Comparing Different Models

Run tests sequentially for different models and compare results:

```bash
# Test GPT-4
llm-load-tester --config config.yaml --model gpt-4 --output-json gpt4-results.json

# Test GPT-3.5
llm-load-tester --config config.yaml --model gpt-3.5-turbo --output-json gpt35-results.json
```

### Long-Running Tests

For extended testing periods:

```bash
# Run for 1 hour
llm-load-tester \
  --config config.yaml \
  --duration 3600 \
  --output-json long-test-results.json
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=llm_load_tester --cov-report=html

# Run specific test file
pytest test_prompt_generator.py
```

### Code Formatting

```bash
# Format code with black
black llm_load_tester/

# Type checking with mypy
mypy llm_load_tester/
```

## License

[Add your license information here]

## Contributing

[Add contribution guidelines here]

## Support

For issues, questions, or contributions, please [add contact/repository information]
