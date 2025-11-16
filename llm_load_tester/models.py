"""Data models for LLM Load Testing Tool metrics and results."""

from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any
import json


@dataclass
class RequestMetrics:
    """Metrics captured for a single request.
    
    Attributes:
        request_id: Unique identifier for the request
        config_name: Name of the test configuration
        start_time: Unix timestamp when request started
        time_to_first_token: Time in milliseconds until first token received
        total_time: Total time in milliseconds for complete response
        input_tokens: Number of tokens in the input prompt
        output_tokens: Number of tokens in the output response
        success: Whether the request completed successfully
        error_message: Error message if request failed, None otherwise
        http_status_code: HTTP status code from the response
        retry_count: Number of retries attempted for this request
    """
    
    request_id: str
    config_name: str
    start_time: float
    time_to_first_token: float
    total_time: float
    input_tokens: int
    output_tokens: int
    success: bool
    error_message: Optional[str] = None
    http_status_code: Optional[int] = None
    retry_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the metrics.
        """
        return asdict(self)


@dataclass
class StatisticalMetrics:
    """Statistical measures for a metric dimension.
    
    Attributes:
        p95: 95th percentile value
        p99: 99th percentile value
        p999: 99.9th percentile value
        mean: Mean (average) value
        std_dev: Standard deviation
        relative_std_dev: Relative standard deviation (RSD) as percentage
    """
    
    p95: float
    p99: float
    p999: float
    mean: float
    std_dev: float
    relative_std_dev: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the metrics.
        """
        return asdict(self)


@dataclass
class ConfigurationResults:
    """Aggregated results for a test configuration.
    
    Attributes:
        config_name: Name of the test configuration
        context_size: Context window size in tokens
        reasoning_enabled: Whether reasoning mode was enabled
        total_requests: Total number of requests attempted
        successful_requests: Number of requests that completed successfully
        success_rate: Percentage of successful requests (0-100)
        input_throughput_tokens_per_sec: Input throughput in tokens per second
        output_throughput_tokens_per_sec: Output throughput in tokens per second
        ttft_metrics: Statistical metrics for time to first token
        total_time_metrics: Statistical metrics for total request time
        total_duration_sec: Total duration of the test in seconds
    """
    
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
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization.
        
        Returns:
            Dictionary representation of the results with nested metrics.
        """
        result = asdict(self)
        # Ensure nested dataclasses are properly converted
        result['ttft_metrics'] = self.ttft_metrics.to_dict()
        result['total_time_metrics'] = self.total_time_metrics.to_dict()
        return result
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string.
        
        Args:
            indent: Number of spaces for JSON indentation.
            
        Returns:
            JSON string representation of the results.
        """
        return json.dumps(self.to_dict(), indent=indent)
