# Sample Output Formats

This document shows examples of the different output formats produced by the LLM Load Testing Tool.

## Console Output

### Test Execution

```
LLM Load Tester v0.1.0

Configuration:
  Endpoint: https://api.openai.com/v1/chat/completions
  Model: gpt-4
  Context sizes: [5000, 50000, 200000]
  Reasoning modes: [True, False]
  Concurrency: 50
  Requests per config: 100

⠋ Running configuration 1/6: 5000tokens-reasoning-on
⠙ Running configuration 2/6: 5000tokens-reasoning-off
⠹ Running configuration 3/6: 50000tokens-reasoning-on
⠸ Running configuration 4/6: 50000tokens-reasoning-off
⠼ Running configuration 5/6: 200000tokens-reasoning-on
⠴ Running configuration 6/6: 200000tokens-reasoning-off
✓ All tests completed
```

### Results Table

```
LLM Load Test Results

┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ Configuration              ┃ Context Size ┃ Reasoning ┃ Success Rate ┃ Input Throughput ┃ Output Throughput ┃ TTFT P95   ┃ TTFT P99   ┃ TTFT P99.9  ┃ TTFT RSD  ┃ Total P95  ┃ Total P99  ┃ Total P99.9 ┃ Total RSD  ┃
┃                            ┃              ┃           ┃              ┃       (tokens/s) ┃        (tokens/s) ┃ (ms)       ┃ (ms)       ┃ (ms)        ┃ (%)       ┃ (ms)       ┃ (ms)       ┃ (ms)        ┃ (%)        ┃
┡━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ 5000tokens-reasoning-on    │        5,000 │     ✓     │       98.0%  │          2450.00 │            245.32 │     125.45 │     156.78 │      189.23 │     23.84 │    2345.67 │    2678.90 │     3012.34 │      18.42 │
│ 5000tokens-reasoning-off   │        5,000 │     ✗     │       99.0%  │          3124.50 │            312.45 │      98.23 │     124.56 │      145.89 │     19.67 │    1876.54 │    2123.45 │     2456.78 │      15.23 │
│ 50000tokens-reasoning-on   │       50,000 │     ✓     │       97.0%  │          9938.00 │            198.76 │     234.56 │     289.12 │      345.67 │     28.45 │    4567.89 │    5234.56 │     6012.34 │      22.34 │
│ 50000tokens-reasoning-off  │       50,000 │     ✗     │       98.0%  │         12844.50 │            256.89 │     187.34 │     234.56 │      278.90 │     24.12 │    3678.90 │    4234.56 │     4890.12 │      19.45 │
│ 200000tokens-reasoning-on  │      200,000 │     ✓     │       95.0%  │         29046.00 │            145.23 │     456.78 │     567.89 │      678.90 │     32.56 │    8901.23 │   10234.56 │    11567.89 │      26.78 │
│ 200000tokens-reasoning-off │      200,000 │     ✗     │       96.0%  │         37868.00 │            189.34 │     345.67 │     456.78 │      567.89 │     29.34 │    7123.45 │    8234.56 │     9345.67 │      23.45 │
└────────────────────────────┴──────────────┴───────────┴──────────────┴──────────────────┴───────────────────┴────────────┴────────────┴─────────────┴───────────┴────────────┴────────────┴─────────────┴────────────┘

Summary Statistics:

5000tokens-reasoning-on:
  Total Requests: 100
  Successful: 98
  Duration: 45.67s
  TTFT Mean: 98.34ms (σ=23.45)
  Total Time Mean: 1876.54ms (σ=345.67)

5000tokens-reasoning-off:
  Total Requests: 100
  Successful: 99
  Duration: 42.34s
  TTFT Mean: 78.23ms (σ=15.39)
  Total Time Mean: 1523.45ms (σ=232.11)

50000tokens-reasoning-on:
  Total Requests: 100
  Successful: 97
  Duration: 52.89s
  TTFT Mean: 189.45ms (σ=53.87)
  Total Time Mean: 3678.90ms (σ=822.34)

50000tokens-reasoning-off:
  Total Requests: 100
  Successful: 98
  Duration: 48.23s
  TTFT Mean: 145.67ms (σ=35.12)
  Total Time Mean: 2987.65ms (σ=581.23)

200000tokens-reasoning-on:
  Total Requests: 100
  Successful: 95
  Duration: 67.45s
  TTFT Mean: 367.89ms (σ=119.78)
  Total Time Mean: 7234.56ms (σ=1937.89)

200000tokens-reasoning-off:
  Total Requests: 100
  Successful: 96
  Duration: 61.23s
  TTFT Mean: 278.90ms (σ=81.89)
  Total Time Mean: 5876.54ms (σ=1378.23)

Client Performance Monitoring

  Max CPU Usage: 45.2%
  Avg CPU Usage: 32.1%
  Max Memory Usage: 156.3 MB
  Avg Memory Usage: 142.7 MB
  CPU Warnings: 0

✓ Client performance was within acceptable limits

✓ Load test completed successfully
```

## JSON Output

### Complete Structure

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
    },
    "5000tokens-reasoning-off": {
      "config_name": "5000tokens-reasoning-off",
      "context_size": 5000,
      "reasoning_enabled": false,
      "total_requests": 100,
      "successful_requests": 99,
      "success_rate": 99.0,
      "input_throughput_tokens_per_sec": 3124.50,
      "output_throughput_tokens_per_sec": 312.45,
      "total_duration_sec": 42.34,
      "ttft_metrics": {
        "p95": 98.23,
        "p99": 124.56,
        "p999": 145.89,
        "mean": 78.23,
        "std_dev": 15.39,
        "relative_std_dev": 19.67
      },
      "total_time_metrics": {
        "p95": 1876.54,
        "p99": 2123.45,
        "p999": 2456.78,
        "mean": 1523.45,
        "std_dev": 232.11,
        "relative_std_dev": 15.23
      }
    },
    "50000tokens-reasoning-on": {
      "config_name": "50000tokens-reasoning-on",
      "context_size": 50000,
      "reasoning_enabled": true,
      "total_requests": 100,
      "successful_requests": 97,
      "success_rate": 97.0,
      "input_throughput_tokens_per_sec": 9938.00,
      "output_throughput_tokens_per_sec": 198.76,
      "total_duration_sec": 52.89,
      "ttft_metrics": {
        "p95": 234.56,
        "p99": 289.12,
        "p999": 345.67,
        "mean": 189.45,
        "std_dev": 53.87,
        "relative_std_dev": 28.45
      },
      "total_time_metrics": {
        "p95": 4567.89,
        "p99": 5234.56,
        "p999": 6012.34,
        "mean": 3678.90,
        "std_dev": 822.34,
        "relative_std_dev": 22.34
      }
    },
    "50000tokens-reasoning-off": {
      "config_name": "50000tokens-reasoning-off",
      "context_size": 50000,
      "reasoning_enabled": false,
      "total_requests": 100,
      "successful_requests": 98,
      "success_rate": 98.0,
      "input_throughput_tokens_per_sec": 12844.50,
      "output_throughput_tokens_per_sec": 256.89,
      "total_duration_sec": 48.23,
      "ttft_metrics": {
        "p95": 187.34,
        "p99": 234.56,
        "p999": 278.90,
        "mean": 145.67,
        "std_dev": 35.12,
        "relative_std_dev": 24.12
      },
      "total_time_metrics": {
        "p95": 3678.90,
        "p99": 4234.56,
        "p999": 4890.12,
        "mean": 2987.65,
        "std_dev": 581.23,
        "relative_std_dev": 19.45
      }
    },
    "200000tokens-reasoning-on": {
      "config_name": "200000tokens-reasoning-on",
      "context_size": 200000,
      "reasoning_enabled": true,
      "total_requests": 100,
      "successful_requests": 95,
      "success_rate": 95.0,
      "input_throughput_tokens_per_sec": 29046.00,
      "output_throughput_tokens_per_sec": 145.23,
      "total_duration_sec": 67.45,
      "ttft_metrics": {
        "p95": 456.78,
        "p99": 567.89,
        "p999": 678.90,
        "mean": 367.89,
        "std_dev": 119.78,
        "relative_std_dev": 32.56
      },
      "total_time_metrics": {
        "p95": 8901.23,
        "p99": 10234.56,
        "p999": 11567.89,
        "mean": 7234.56,
        "std_dev": 1937.89,
        "relative_std_dev": 26.78
      }
    },
    "200000tokens-reasoning-off": {
      "config_name": "200000tokens-reasoning-off",
      "context_size": 200000,
      "reasoning_enabled": false,
      "total_requests": 100,
      "successful_requests": 96,
      "success_rate": 96.0,
      "input_throughput_tokens_per_sec": 37868.00,
      "output_throughput_tokens_per_sec": 189.34,
      "total_duration_sec": 61.23,
      "ttft_metrics": {
        "p95": 345.67,
        "p99": 456.78,
        "p999": 567.89,
        "mean": 278.90,
        "std_dev": 81.89,
        "relative_std_dev": 29.34
      },
      "total_time_metrics": {
        "p95": 7123.45,
        "p99": 8234.56,
        "p999": 9345.67,
        "mean": 5876.54,
        "std_dev": 1378.23,
        "relative_std_dev": 23.45
      }
    }
  }
}
```

### Using JSON Output in Python

```python
import json

# Load results
with open('results.json', 'r') as f:
    results = json.load(f)

# Access specific configuration
config = results['configurations']['5000tokens-reasoning-on']

# Extract metrics
print(f"Configuration: {config['config_name']}")
print(f"Context Size: {config['context_size']:,} tokens")
print(f"Reasoning: {'Enabled' if config['reasoning_enabled'] else 'Disabled'}")
print(f"Success Rate: {config['success_rate']:.1f}%")
print(f"Input Throughput: {config['input_throughput_tokens_per_sec']:.2f} tokens/s")
print(f"Output Throughput: {config['output_throughput_tokens_per_sec']:.2f} tokens/s")
print(f"\nTTFT Metrics:")
print(f"  P95: {config['ttft_metrics']['p95']:.2f}ms")
print(f"  P99: {config['ttft_metrics']['p99']:.2f}ms")
print(f"  Mean: {config['ttft_metrics']['mean']:.2f}ms")
print(f"  RSD: {config['ttft_metrics']['relative_std_dev']:.2f}%")

# Compare configurations
configs = results['configurations']
for name, data in configs.items():
    print(f"{name}:")
    print(f"  Input: {data['input_throughput_tokens_per_sec']:.2f} tokens/s")
    print(f"  Output: {data['output_throughput_tokens_per_sec']:.2f} tokens/s")
```

## CSV Output

### File Structure

```csv
config_name,context_size,reasoning_enabled,total_requests,successful_requests,success_rate,input_throughput_tokens_per_sec,output_throughput_tokens_per_sec,total_duration_sec,ttft_p95,ttft_p99,ttft_p999,ttft_mean,ttft_std_dev,ttft_rsd,total_time_p95,total_time_p99,total_time_p999,total_time_mean,total_time_std_dev,total_time_rsd
5000tokens-reasoning-on,5000,True,100,98,98.0,2450.00,245.32,45.67,125.45,156.78,189.23,98.34,23.45,23.84,2345.67,2678.9,3012.34,1876.54,345.67,18.42
5000tokens-reasoning-off,5000,False,100,99,99.0,3124.50,312.45,42.34,98.23,124.56,145.89,78.23,15.39,19.67,1876.54,2123.45,2456.78,1523.45,232.11,15.23
50000tokens-reasoning-on,50000,True,100,97,97.0,9938.00,198.76,52.89,234.56,289.12,345.67,189.45,53.87,28.45,4567.89,5234.56,6012.34,3678.9,822.34,22.34
50000tokens-reasoning-off,50000,False,100,98,98.0,12844.50,256.89,48.23,187.34,234.56,278.9,145.67,35.12,24.12,3678.9,4234.56,4890.12,2987.65,581.23,19.45
200000tokens-reasoning-on,200000,True,100,95,95.0,29046.00,145.23,67.45,456.78,567.89,678.9,367.89,119.78,32.56,8901.23,10234.56,11567.89,7234.56,1937.89,26.78
200000tokens-reasoning-off,200000,False,100,96,96.0,37868.00,189.34,61.23,345.67,456.78,567.89,278.9,81.89,29.34,7123.45,8234.56,9345.67,5876.54,1378.23,23.45
```

### Column Descriptions

| Column | Description | Unit |
|--------|-------------|------|
| config_name | Test configuration identifier | - |
| context_size | Input prompt size | tokens |
| reasoning_enabled | Whether reasoning was enabled | boolean |
| total_requests | Total requests attempted | count |
| successful_requests | Requests that completed successfully | count |
| success_rate | Percentage of successful requests | % |
| input_throughput_tokens_per_sec | Input tokens processed per second | tokens/s |
| output_throughput_tokens_per_sec | Output tokens generated per second | tokens/s |
| total_duration_sec | Total test duration | seconds |
| ttft_p95 | 95th percentile time to first token | ms |
| ttft_p99 | 99th percentile time to first token | ms |
| ttft_p999 | 99.9th percentile time to first token | ms |
| ttft_mean | Mean time to first token | ms |
| ttft_std_dev | Standard deviation of TTFT | ms |
| ttft_rsd | Relative standard deviation of TTFT | % |
| total_time_p95 | 95th percentile total request time | ms |
| total_time_p99 | 99th percentile total request time | ms |
| total_time_p999 | 99.9th percentile total request time | ms |
| total_time_mean | Mean total request time | ms |
| total_time_std_dev | Standard deviation of total time | ms |
| total_time_rsd | Relative standard deviation of total time | % |

### Using CSV Output in Excel/Spreadsheets

1. Open the CSV file in Excel or Google Sheets
2. Create pivot tables to analyze:
   - Average throughput by context size
   - TTFT comparison between reasoning modes
   - Success rate trends
3. Create charts:
   - Bar chart: Throughput by configuration
   - Line chart: Latency percentiles
   - Scatter plot: Context size vs. throughput

### Using CSV Output in Python/Pandas

```python
import pandas as pd
import matplotlib.pyplot as plt

# Load CSV
df = pd.read_csv('results.csv')

# Basic statistics
print(df.describe())

# Compare reasoning modes
reasoning_comparison = df.groupby('reasoning_enabled').agg({
    'input_throughput_tokens_per_sec': 'mean',
    'output_throughput_tokens_per_sec': 'mean',
    'ttft_mean': 'mean',
    'success_rate': 'mean'
})
print("\nReasoning Mode Comparison:")
print(reasoning_comparison)

# Plot output throughput by context size
plt.figure(figsize=(10, 6))
for reasoning in [True, False]:
    data = df[df['reasoning_enabled'] == reasoning]
    label = 'Reasoning On' if reasoning else 'Reasoning Off'
    plt.plot(data['context_size'], data['output_throughput_tokens_per_sec'], 
             marker='o', label=label)

plt.xlabel('Context Size (tokens)')
plt.ylabel('Output Throughput (tokens/s)')
plt.title('Output Throughput vs Context Size')
plt.legend()
plt.grid(True)
plt.xscale('log')
plt.savefig('throughput_analysis.png')

# Calculate performance impact of reasoning
df['reasoning_impact'] = df.groupby('context_size')['output_throughput_tokens_per_sec'].transform(
    lambda x: (x.max() - x.min()) / x.max() * 100
)
print("\nReasoning Performance Impact by Context Size:")
print(df[['context_size', 'reasoning_enabled', 'input_throughput_tokens_per_sec', 'output_throughput_tokens_per_sec', 'reasoning_impact']])
```

## Error Output Examples

### Rate Limiting

```
⚠ Warning: Request failed with status 429 (Too Many Requests)
  Request ID: req_abc123
  Retrying in 2.0 seconds... (attempt 1/3)

⚠ Warning: Request failed with status 429 (Too Many Requests)
  Request ID: req_abc123
  Retrying in 4.0 seconds... (attempt 2/3)

✓ Request succeeded after 2 retries
```

### Timeout

```
✗ Error: Request timeout after 300 seconds
  Request ID: req_xyz789
  Configuration: 200000tokens-reasoning-on
  Marking request as failed and continuing...
```

### Client Performance Warning

```
Client Performance Monitoring

  Max CPU Usage: 87.3%
  Avg CPU Usage: 76.5%
  Max Memory Usage: 234.7 MB
  Avg Memory Usage: 198.3 MB
  CPU Warnings: 15

⚠ Warning: Client CPU exceeded 80% threshold 15 times.
  This may indicate the client is the bottleneck.
  Consider reducing concurrency.
```

### Network Error

```
✗ Error: Connection failed
  Request ID: req_def456
  Error: Cannot connect to host api.openai.com:443
  Configuration: 5000tokens-reasoning-off
  Marking request as failed and continuing...
```

## Verbose Logging Output

When running with `--verbose` flag:

```
2024-11-16 10:30:15 - llm_load_tester.config - INFO - Loading configuration from config.yaml
2024-11-16 10:30:15 - llm_load_tester.config - INFO - Substituting environment variable: OPENAI_API_KEY
2024-11-16 10:30:15 - llm_load_tester.config - INFO - Configuration loaded successfully
2024-11-16 10:30:15 - llm_load_tester.test_runner - INFO - Starting test runner with 6 configurations
2024-11-16 10:30:15 - llm_load_tester.test_runner - INFO - Running configuration: 5000tokens-reasoning-on
2024-11-16 10:30:15 - llm_load_tester.prompt_generator - DEBUG - Generating prompt with target 5000 tokens
2024-11-16 10:30:15 - llm_load_tester.prompt_generator - DEBUG - Generated prompt with 4987 tokens (99.7% of target)
2024-11-16 10:30:15 - llm_load_tester.request_executor - DEBUG - Executing request req_001
2024-11-16 10:30:15 - llm_load_tester.request_executor - DEBUG - Request payload size: 5234 bytes
2024-11-16 10:30:16 - llm_load_tester.request_executor - DEBUG - First token received for req_001 (TTFT: 98.45ms)
2024-11-16 10:30:18 - llm_load_tester.request_executor - DEBUG - Request req_001 completed (Total: 1876.23ms)
2024-11-16 10:30:18 - llm_load_tester.metrics_collector - DEBUG - Collected metrics for req_001
...
2024-11-16 10:30:45 - llm_load_tester.statistics - INFO - Calculating statistics for 5000tokens-reasoning-on
2024-11-16 10:30:45 - llm_load_tester.statistics - INFO - Successful requests: 98/100 (98.0%)
2024-11-16 10:30:45 - llm_load_tester.statistics - INFO - Throughput: 245.32 tokens/s
2024-11-16 10:30:45 - llm_load_tester.test_runner - INFO - Configuration 5000tokens-reasoning-on completed
...
2024-11-16 10:35:23 - llm_load_tester.reporter - INFO - Exporting results to JSON: results.json
2024-11-16 10:35:23 - llm_load_tester.reporter - INFO - Exporting results to CSV: results.csv
2024-11-16 10:35:23 - llm_load_tester - INFO - Load test completed successfully
```

---

For more information on interpreting these outputs, see the [USAGE_GUIDE.md](USAGE_GUIDE.md) file.
