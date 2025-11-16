# LLM Load Tester - Usage Guide

This guide provides detailed instructions and examples for using the LLM Load Testing Tool effectively.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Configuration Options](#configuration-options)
3. [Running Tests](#running-tests)
4. [Understanding Results](#understanding-results)
5. [Best Practices](#best-practices)
6. [Common Scenarios](#common-scenarios)
7. [Troubleshooting](#troubleshooting)

## Getting Started

### Prerequisites

Before running tests, ensure you have:

1. Python 3.9 or higher installed
2. The tool installed (`pip install -e .`)
3. Access to an OpenAI-compatible LLM endpoint
4. A valid API key for authentication

### Your First Test

The simplest way to run a test:

```bash
# Set your API key
export OPENAI_API_KEY="your-api-key-here"

# Run a quick test
llm-load-tester --config example_quick_test.yaml
```

This will:
- Test a single context size (5,000 tokens)
- Run 20 requests with 10 concurrent connections
- Display results in your console
- Export results to JSON and CSV files

## Configuration Options

### Endpoint Configuration

#### OpenAI

```yaml
endpoint:
  url: "https://api.openai.com/v1/chat/completions"
  api_key: "${OPENAI_API_KEY}"
  model: "gpt-4"
```

#### Azure OpenAI

```yaml
endpoint:
  url: "https://YOUR_RESOURCE.openai.azure.com/openai/deployments/YOUR_DEPLOYMENT/chat/completions?api-version=2024-02-15-preview"
  api_key: "${AZURE_OPENAI_KEY}"
  model: "gpt-4"
```

#### Local Server (vLLM, text-generation-inference)

```yaml
endpoint:
  url: "http://localhost:8000/v1/chat/completions"
  api_key: "dummy-key"
  model: "local-model"
```

### Test Parameters

#### Context Sizes

Choose context sizes based on your testing goals:

```yaml
# Quick validation
context_sizes: [5000]

# Standard testing
context_sizes: [5000, 50000, 200000]

# Comprehensive testing
context_sizes: [1000, 5000, 10000, 50000, 100000, 200000]

# Large context focus
context_sizes: [100000, 150000, 200000]
```

#### Reasoning Modes

```yaml
# Test both modes (recommended)
reasoning_modes: [true, false]

# Only with reasoning
reasoning_modes: [true]

# Only without reasoning
reasoning_modes: [false]
```

#### Concurrency

Choose concurrency based on your goals and constraints:

```yaml
# Light load testing
concurrency: 10

# Standard load testing
concurrency: 50

# Heavy load testing
concurrency: 100

# Stress testing
concurrency: 200
```

**Important**: Monitor client CPU usage. If it exceeds 80%, reduce concurrency.

#### Test Duration

Choose between request count or time duration:

```yaml
# Request-based (run until N requests complete)
requests_per_config: 100

# Time-based (run for N seconds)
duration_seconds: 300

# Both (stop when either limit is reached)
requests_per_config: 1000
duration_seconds: 600
```

## Running Tests

### Using Configuration Files

```bash
# Basic usage
llm-load-tester --config config.yaml

# With verbose logging
llm-load-tester --config config.yaml --verbose

# Override specific parameters
llm-load-tester --config config.yaml --concurrency 100 --requests-per-config 200
```

### Using CLI Arguments Only

```bash
llm-load-tester \
  --endpoint https://api.openai.com/v1/chat/completions \
  --api-key $OPENAI_API_KEY \
  --model gpt-4 \
  --context-sizes 5000 50000 200000 \
  --concurrency 50 \
  --requests-per-config 100 \
  --output-json results.json \
  --output-csv results.csv
```

### Exporting Results

```bash
# Export to JSON only
llm-load-tester --config config.yaml --output-json results.json

# Export to CSV only
llm-load-tester --config config.yaml --output-csv results.csv

# Export to both formats
llm-load-tester --config config.yaml \
  --output-json results.json \
  --output-csv results.csv

# Export without console output
llm-load-tester --config config.yaml \
  --output-json results.json \
  --no-console
```

## Understanding Results

### Key Metrics Explained

#### Throughput (tokens/second)

**What it measures**: Total tokens processed per second across all concurrent requests.

**How to interpret**:
- Higher is better
- Indicates overall processing capacity
- Compare across configurations to see impact of context size and reasoning

**Example**:
```
5000tokens-reasoning-off:  312.45 tokens/s
5000tokens-reasoning-on:   245.32 tokens/s
```
Interpretation: Reasoning mode reduces throughput by ~21%

#### Time to First Token (TTFT)

**What it measures**: Time from request start until first response token arrives.

**How to interpret**:
- Lower is better
- Critical for interactive applications (chatbots, assistants)
- P95/P99/P99.9 show tail latencies (worst-case scenarios)

**Example**:
```
TTFT P95: 125.45ms
TTFT P99: 156.78ms
TTFT P99.9: 189.23ms
```
Interpretation: 95% of requests get first token within 125ms, but 0.1% take up to 189ms

#### Total Request Time

**What it measures**: Complete time from request start to final token.

**How to interpret**:
- Lower is better
- Important for batch processing
- Includes both TTFT and generation time

#### Relative Standard Deviation (RSD)

**What it measures**: Variability/consistency as a percentage.

**How to interpret**:
- Lower is better
- RSD < 20%: Excellent consistency
- RSD 20-50%: Moderate variability
- RSD > 50%: High variability (investigate)

**Example**:
```
TTFT RSD: 23.84%
Total RSD: 18.42%
```
Interpretation: Moderate variability in TTFT, good consistency in total time

#### Success Rate

**What it measures**: Percentage of requests that completed successfully.

**How to interpret**:
- Should be close to 100%
- Lower rates indicate problems:
  - Rate limiting
  - Endpoint instability
  - Network issues
  - Configuration problems

### Reading the Console Output

```
┏━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━━┓
┃ Configuration             ┃ Context Size┃ Reasoning┃ Success Rate┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━━┩
│ 5000tokens-reasoning-on   │       5,000 │    ✓     │      98.0%  │
│ 5000tokens-reasoning-off  │       5,000 │    ✗     │      99.0%  │
└───────────────────────────┴─────────────┴──────────┴─────────────┘
```

- Each row represents one test configuration
- ✓ = reasoning enabled, ✗ = reasoning disabled
- Results are sorted by context size, then reasoning mode

### Analyzing JSON Output

The JSON output provides complete results for programmatic analysis:

```python
import json

# Load results
with open('results.json', 'r') as f:
    results = json.load(f)

# Access specific configuration
config = results['configurations']['5000tokens-reasoning-on']

# Extract metrics
throughput = config['throughput_tokens_per_sec']
ttft_p99 = config['ttft_metrics']['p99']
success_rate = config['success_rate']

print(f"Throughput: {throughput:.2f} tokens/s")
print(f"TTFT P99: {ttft_p99:.2f}ms")
print(f"Success Rate: {success_rate:.1f}%")
```

### Analyzing CSV Output

The CSV output is ideal for spreadsheet analysis:

```python
import pandas as pd

# Load results
df = pd.read_csv('results.csv')

# Compare reasoning modes
reasoning_on = df[df['reasoning_enabled'] == True]
reasoning_off = df[df['reasoning_enabled'] == False]

# Calculate average throughput difference
avg_diff = reasoning_off['throughput_tokens_per_sec'].mean() - \
           reasoning_on['throughput_tokens_per_sec'].mean()

print(f"Average throughput increase without reasoning: {avg_diff:.2f} tokens/s")
```

## Best Practices

### 1. Start Small, Scale Up

```bash
# Step 1: Quick validation (1-2 minutes)
llm-load-tester --config example_quick_test.yaml

# Step 2: Standard test (5-10 minutes)
llm-load-tester --config example_config.yaml

# Step 3: Comprehensive test (30+ minutes)
llm-load-tester --config config.yaml --requests-per-config 500
```

### 2. Monitor Client Performance

Always check the client performance monitoring output:

```
Client Performance Monitoring
  Max CPU Usage: 45.2%
  Avg CPU Usage: 32.1%
  CPU Warnings: 0
✓ Client performance was within acceptable limits
```

If you see CPU warnings:
- Reduce `--concurrency`
- Close other applications
- Run on a more powerful machine

### 3. Handle Rate Limits

If you encounter rate limiting:

```yaml
# Reduce concurrency
concurrency: 10

# Use duration-based testing
duration_seconds: 600
# Remove or comment out requests_per_config

# Increase timeout
timeout: 600
```

### 4. Test Incrementally

Test one variable at a time:

```yaml
# Test 1: Vary context size, fixed reasoning
context_sizes: [5000, 50000, 200000]
reasoning_modes: [false]

# Test 2: Vary reasoning, fixed context
context_sizes: [50000]
reasoning_modes: [true, false]

# Test 3: Vary concurrency (run multiple times)
concurrency: 10  # then 50, then 100
```

### 5. Archive Results

```bash
# Create timestamped results
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
llm-load-tester --config config.yaml \
  --output-json "results_${TIMESTAMP}.json" \
  --output-csv "results_${TIMESTAMP}.csv"
```

## Common Scenarios

### Scenario 1: Comparing Models

```bash
# Test GPT-4
llm-load-tester --config config.yaml \
  --model gpt-4 \
  --output-json gpt4_results.json

# Test GPT-3.5
llm-load-tester --config config.yaml \
  --model gpt-3.5-turbo \
  --output-json gpt35_results.json

# Compare results
python compare_results.py gpt4_results.json gpt35_results.json
```

### Scenario 2: Finding Optimal Concurrency

```bash
# Test different concurrency levels
for CONC in 10 25 50 75 100; do
  llm-load-tester --config config.yaml \
    --concurrency $CONC \
    --output-json "results_conc${CONC}.json"
done

# Analyze to find optimal concurrency
python analyze_concurrency.py results_conc*.json
```

### Scenario 3: Long-Running Stability Test

```bash
# Run for 1 hour
llm-load-tester --config config.yaml \
  --duration 3600 \
  --output-json stability_test.json \
  --verbose
```

### Scenario 4: Quick Health Check

```bash
# Minimal test for endpoint validation
llm-load-tester \
  --endpoint $ENDPOINT_URL \
  --api-key $API_KEY \
  --context-sizes 5000 \
  --reasoning-modes false \
  --concurrency 5 \
  --requests-per-config 10
```

### Scenario 5: Stress Testing

```bash
# High concurrency, long duration
llm-load-tester --config config.yaml \
  --concurrency 200 \
  --duration 1800 \
  --output-json stress_test.json
```

## Troubleshooting

### Problem: High Error Rate

**Symptoms**: Success rate < 95%

**Possible Causes**:
1. Rate limiting
2. Invalid API key
3. Network issues
4. Endpoint instability

**Solutions**:
```bash
# Check API key
echo $OPENAI_API_KEY

# Reduce concurrency
llm-load-tester --config config.yaml --concurrency 10

# Increase timeout
llm-load-tester --config config.yaml --timeout 600

# Enable verbose logging
llm-load-tester --config config.yaml --verbose
```

### Problem: Client CPU Warnings

**Symptoms**: "Client CPU exceeded 80% threshold" warnings

**Possible Causes**:
1. Concurrency too high for client hardware
2. Other applications consuming CPU
3. Insufficient client resources

**Solutions**:
```bash
# Reduce concurrency
llm-load-tester --config config.yaml --concurrency 25

# Close other applications
# Run on more powerful machine
# Use duration-based testing instead of high request counts
```

### Problem: Timeout Errors

**Symptoms**: Many requests timing out

**Possible Causes**:
1. Timeout too short for large contexts
2. Endpoint slow or overloaded
3. Network latency

**Solutions**:
```yaml
# Increase timeout
timeout: 600

# Reduce context sizes
context_sizes: [5000, 50000]

# Reduce concurrency
concurrency: 20
```

### Problem: Memory Issues

**Symptoms**: Out of memory errors, system slowdown

**Possible Causes**:
1. Too many concurrent requests
2. Large context sizes
3. Long-running tests

**Solutions**:
```bash
# Reduce concurrency
llm-load-tester --config config.yaml --concurrency 25

# Use duration-based testing
llm-load-tester --config config.yaml --duration 300

# Disable console output
llm-load-tester --config config.yaml --no-console --output-json results.json
```

### Problem: Inconsistent Results

**Symptoms**: High RSD values, varying throughput

**Possible Causes**:
1. Endpoint variability
2. Network instability
3. Insufficient sample size

**Solutions**:
```bash
# Increase sample size
llm-load-tester --config config.yaml --requests-per-config 500

# Run multiple tests and average
for i in 1 2 3; do
  llm-load-tester --config config.yaml --output-json "results_run${i}.json"
done

# Use longer duration
llm-load-tester --config config.yaml --duration 1800
```

### Getting Help

If you encounter issues not covered here:

1. Enable verbose logging: `--verbose`
2. Check the log output for error messages
3. Verify your configuration file syntax
4. Test with `example_quick_test.yaml` to isolate issues
5. Check endpoint status and rate limits
6. Review the README.md for additional information

## Advanced Topics

### Custom Analysis Scripts

Create Python scripts to analyze results:

```python
import json
import pandas as pd
import matplotlib.pyplot as plt

# Load results
with open('results.json', 'r') as f:
    data = json.load(f)

# Extract throughput data
configs = []
throughputs = []

for name, config in data['configurations'].items():
    configs.append(name)
    throughputs.append(config['throughput_tokens_per_sec'])

# Plot
plt.figure(figsize=(12, 6))
plt.bar(configs, throughputs)
plt.xlabel('Configuration')
plt.ylabel('Throughput (tokens/s)')
plt.title('LLM Endpoint Throughput Comparison')
plt.xticks(rotation=45, ha='right')
plt.tight_layout()
plt.savefig('throughput_comparison.png')
```

### Automated Testing Pipeline

```bash
#!/bin/bash
# automated_test.sh

# Configuration
ENDPOINT="https://api.openai.com/v1/chat/completions"
API_KEY="${OPENAI_API_KEY}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
RESULTS_DIR="results_${TIMESTAMP}"

# Create results directory
mkdir -p "$RESULTS_DIR"

# Run tests
echo "Running load tests..."
llm-load-tester \
  --endpoint "$ENDPOINT" \
  --api-key "$API_KEY" \
  --config config.yaml \
  --output-json "${RESULTS_DIR}/results.json" \
  --output-csv "${RESULTS_DIR}/results.csv" \
  --verbose > "${RESULTS_DIR}/test.log" 2>&1

# Generate report
echo "Generating report..."
python generate_report.py "${RESULTS_DIR}/results.json" > "${RESULTS_DIR}/report.txt"

echo "Tests complete. Results in ${RESULTS_DIR}/"
```

### Continuous Monitoring

Set up periodic testing:

```bash
# crontab entry - run every 6 hours
0 */6 * * * /path/to/automated_test.sh
```

---

For more information, see the [README.md](README.md) file.
