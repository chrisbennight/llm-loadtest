"""Tests for data models."""

import json
from llm_load_tester.models import (
    RequestMetrics,
    StatisticalMetrics,
    ConfigurationResults,
)


def test_request_metrics_creation():
    """Test RequestMetrics dataclass creation and serialization."""
    metrics = RequestMetrics(
        request_id="req-001",
        config_name="5000tokens-reasoning-on",
        start_time=1234567890.123,
        time_to_first_token=150.5,
        total_time=2500.75,
        input_tokens=5000,
        output_tokens=500,
        success=True,
        error_message=None,
    )
    
    assert metrics.request_id == "req-001"
    assert metrics.success is True
    assert metrics.error_message is None
    
    # Test serialization
    metrics_dict = metrics.to_dict()
    assert isinstance(metrics_dict, dict)
    assert metrics_dict["request_id"] == "req-001"
    assert metrics_dict["time_to_first_token"] == 150.5


def test_request_metrics_with_error():
    """Test RequestMetrics with error."""
    metrics = RequestMetrics(
        request_id="req-002",
        config_name="5000tokens-reasoning-off",
        start_time=1234567890.123,
        time_to_first_token=0.0,
        total_time=0.0,
        input_tokens=5000,
        output_tokens=0,
        success=False,
        error_message="Connection timeout",
    )
    
    assert metrics.success is False
    assert metrics.error_message == "Connection timeout"


def test_statistical_metrics_creation():
    """Test StatisticalMetrics dataclass creation and serialization."""
    stats = StatisticalMetrics(
        p95=200.5,
        p99=350.2,
        p999=500.8,
        mean=150.3,
        std_dev=45.6,
        relative_std_dev=30.35,
    )
    
    assert stats.p95 == 200.5
    assert stats.p99 == 350.2
    assert stats.relative_std_dev == 30.35
    
    # Test serialization
    stats_dict = stats.to_dict()
    assert isinstance(stats_dict, dict)
    assert stats_dict["p95"] == 200.5
    assert stats_dict["mean"] == 150.3


def test_configuration_results_creation():
    """Test ConfigurationResults dataclass creation and serialization."""
    ttft_metrics = StatisticalMetrics(
        p95=200.5,
        p99=350.2,
        p999=500.8,
        mean=150.3,
        std_dev=45.6,
        relative_std_dev=30.35,
    )
    
    total_time_metrics = StatisticalMetrics(
        p95=2500.0,
        p99=3500.0,
        p999=5000.0,
        mean=2000.0,
        std_dev=500.0,
        relative_std_dev=25.0,
    )
    
    results = ConfigurationResults(
        config_name="5000tokens-reasoning-on",
        context_size=5000,
        reasoning_enabled=True,
        total_requests=100,
        successful_requests=98,
        success_rate=98.0,
        input_throughput_tokens_per_sec=5000.0,
        output_throughput_tokens_per_sec=1250.5,
        ttft_metrics=ttft_metrics,
        total_time_metrics=total_time_metrics,
        total_duration_sec=60.5,
    )
    
    assert results.config_name == "5000tokens-reasoning-on"
    assert results.context_size == 5000
    assert results.reasoning_enabled is True
    assert results.success_rate == 98.0
    assert results.input_throughput_tokens_per_sec == 5000.0
    assert results.output_throughput_tokens_per_sec == 1250.5
    
    # Test serialization to dict
    results_dict = results.to_dict()
    assert isinstance(results_dict, dict)
    assert results_dict["config_name"] == "5000tokens-reasoning-on"
    assert results_dict["total_requests"] == 100
    assert isinstance(results_dict["ttft_metrics"], dict)
    assert results_dict["ttft_metrics"]["p95"] == 200.5
    assert isinstance(results_dict["total_time_metrics"], dict)
    assert results_dict["total_time_metrics"]["mean"] == 2000.0
    
    # Test JSON serialization
    json_str = results.to_json()
    assert isinstance(json_str, str)
    
    # Verify JSON can be parsed back
    parsed = json.loads(json_str)
    assert parsed["config_name"] == "5000tokens-reasoning-on"
    assert parsed["ttft_metrics"]["p95"] == 200.5


def test_configuration_results_json_format():
    """Test that JSON output is properly formatted."""
    ttft_metrics = StatisticalMetrics(
        p95=200.5, p99=350.2, p999=500.8,
        mean=150.3, std_dev=45.6, relative_std_dev=30.35
    )
    
    total_time_metrics = StatisticalMetrics(
        p95=2500.0, p99=3500.0, p999=5000.0,
        mean=2000.0, std_dev=500.0, relative_std_dev=25.0
    )
    
    results = ConfigurationResults(
        config_name="50000tokens-reasoning-off",
        context_size=50000,
        reasoning_enabled=False,
        total_requests=50,
        successful_requests=50,
        success_rate=100.0,
        input_throughput_tokens_per_sec=3000.0,
        output_throughput_tokens_per_sec=850.25,
        ttft_metrics=ttft_metrics,
        total_time_metrics=total_time_metrics,
        total_duration_sec=120.0,
    )
    
    json_str = results.to_json(indent=4)
    
    # Verify it's valid JSON
    parsed = json.loads(json_str)
    assert parsed["context_size"] == 50000
    assert parsed["reasoning_enabled"] is False
    assert parsed["success_rate"] == 100.0
    
    # Verify nested structures
    assert "ttft_metrics" in parsed
    assert "total_time_metrics" in parsed
    assert parsed["ttft_metrics"]["p99"] == 350.2
    assert parsed["total_time_metrics"]["std_dev"] == 500.0


if __name__ == "__main__":
    test_request_metrics_creation()
    test_request_metrics_with_error()
    test_statistical_metrics_creation()
    test_configuration_results_creation()
    test_configuration_results_json_format()
    print("All tests passed!")
