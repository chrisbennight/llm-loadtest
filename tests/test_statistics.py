"""Tests for statistics calculator."""

import pytest
import numpy as np
from llm_load_tester.statistics import StatisticsCalculator
from llm_load_tester.models import RequestMetrics


def test_calculate_percentiles():
    """Test percentile calculations."""
    values = [10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 100.0]
    
    p95, p99, p999 = StatisticsCalculator.calculate_percentiles(values)
    
    # Verify percentiles are in expected range
    assert p95 >= 90.0
    assert p99 >= 95.0
    assert p999 >= 99.0
    assert p95 <= p99 <= p999


def test_calculate_percentiles_empty_list():
    """Test that empty list raises ValueError."""
    with pytest.raises(ValueError, match="Cannot calculate percentiles from empty list"):
        StatisticsCalculator.calculate_percentiles([])


def test_calculate_rsd():
    """Test relative standard deviation calculation."""
    # Values with known mean and std dev
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    
    rsd = StatisticsCalculator.calculate_rsd(values)
    
    # RSD should be positive
    assert rsd > 0
    # For this dataset, RSD should be around 50%
    assert 40.0 < rsd < 60.0


def test_calculate_rsd_empty_list():
    """Test that empty list raises ValueError."""
    with pytest.raises(ValueError, match="Cannot calculate RSD from empty list"):
        StatisticsCalculator.calculate_rsd([])


def test_calculate_rsd_zero_mean():
    """Test that zero mean raises ValueError."""
    values = [0.0, 0.0, 0.0]
    
    with pytest.raises(ValueError, match="Cannot calculate RSD when mean is zero"):
        StatisticsCalculator.calculate_rsd(values)


def test_calculate_input_throughput():
    """Test input throughput calculation."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="test",
            start_time=0.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=1000,
            output_tokens=200,
            success=True,
        ),
        RequestMetrics(
            request_id="req-2",
            config_name="test",
            start_time=0.0,
            time_to_first_token=150.0,
            total_time=600.0,
            input_tokens=1500,
            output_tokens=300,
            success=True,
        ),
    ]
    
    total_duration = 10.0  # seconds
    throughput = StatisticsCalculator.calculate_input_throughput(metrics, total_duration)
    
    # Total input tokens = 1000 + 1500 = 2500
    # Throughput = 2500 / 10 = 250 tokens/sec
    assert throughput == 250.0


def test_calculate_output_throughput():
    """Test output throughput calculation."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="test",
            start_time=0.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=1000,
            output_tokens=200,
            success=True,
        ),
        RequestMetrics(
            request_id="req-2",
            config_name="test",
            start_time=0.0,
            time_to_first_token=150.0,
            total_time=600.0,
            input_tokens=1000,
            output_tokens=300,
            success=True,
        ),
    ]
    
    total_duration = 10.0  # seconds
    throughput = StatisticsCalculator.calculate_output_throughput(metrics, total_duration)
    
    # Total output tokens = 200 + 300 = 500
    # Throughput = 500 / 10 = 50 tokens/sec
    assert throughput == 50.0


def test_calculate_throughput_filters_failed_requests():
    """Test that failed requests are excluded from throughput calculation."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="test",
            start_time=0.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=1000,
            output_tokens=200,
            success=True,
        ),
        RequestMetrics(
            request_id="req-2",
            config_name="test",
            start_time=0.0,
            time_to_first_token=0.0,
            total_time=0.0,
            input_tokens=1000,
            output_tokens=0,
            success=False,
            error_message="Timeout",
        ),
    ]
    
    total_duration = 10.0
    input_throughput = StatisticsCalculator.calculate_input_throughput(metrics, total_duration)
    output_throughput = StatisticsCalculator.calculate_output_throughput(metrics, total_duration)
    
    # Only successful request counted: 1000 / 10 = 100 tokens/sec for input
    assert input_throughput == 100.0
    # Only successful request counted: 200 / 10 = 20 tokens/sec for output
    assert output_throughput == 20.0


def test_calculate_throughput_zero_duration():
    """Test that zero duration raises ValueError."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="test",
            start_time=0.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=1000,
            output_tokens=200,
            success=True,
        ),
    ]
    
    with pytest.raises(ValueError, match="Total duration must be positive"):
        StatisticsCalculator.calculate_input_throughput(metrics, 0.0)
    
    with pytest.raises(ValueError, match="Total duration must be positive"):
        StatisticsCalculator.calculate_output_throughput(metrics, 0.0)


def test_compute_configuration_results():
    """Test complete configuration results computation."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="5000tokens-reasoning-on",
            start_time=0.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=5000,
            output_tokens=200,
            success=True,
        ),
        RequestMetrics(
            request_id="req-2",
            config_name="5000tokens-reasoning-on",
            start_time=0.0,
            time_to_first_token=150.0,
            total_time=600.0,
            input_tokens=5000,
            output_tokens=300,
            success=True,
        ),
        RequestMetrics(
            request_id="req-3",
            config_name="5000tokens-reasoning-on",
            start_time=0.0,
            time_to_first_token=120.0,
            total_time=550.0,
            input_tokens=5000,
            output_tokens=250,
            success=True,
        ),
    ]
    
    results = StatisticsCalculator.compute_configuration_results(
        config_name="5000tokens-reasoning-on",
        context_size=5000,
        reasoning_enabled=True,
        metrics=metrics,
        total_duration=10.0,
    )
    
    # Verify basic fields
    assert results.config_name == "5000tokens-reasoning-on"
    assert results.context_size == 5000
    assert results.reasoning_enabled is True
    assert results.total_requests == 3
    assert results.successful_requests == 3
    assert results.success_rate == 100.0
    assert results.total_duration_sec == 10.0
    
    # Verify input throughput: (5000 + 5000 + 5000) / 10 = 1500 tokens/sec
    assert results.input_throughput_tokens_per_sec == 1500.0
    # Verify output throughput: (200 + 300 + 250) / 10 = 75 tokens/sec
    assert results.output_throughput_tokens_per_sec == 75.0
    
    # Verify TTFT metrics exist and are reasonable
    assert results.ttft_metrics.mean > 0
    assert results.ttft_metrics.p95 > 0
    assert results.ttft_metrics.p99 > 0
    assert results.ttft_metrics.p999 > 0
    assert results.ttft_metrics.std_dev >= 0
    assert results.ttft_metrics.relative_std_dev >= 0
    
    # Verify total time metrics exist and are reasonable
    assert results.total_time_metrics.mean > 0
    assert results.total_time_metrics.p95 > 0
    assert results.total_time_metrics.p99 > 0
    assert results.total_time_metrics.p999 > 0
    assert results.total_time_metrics.std_dev >= 0
    assert results.total_time_metrics.relative_std_dev >= 0


def test_compute_configuration_results_filters_failed():
    """Test that failed requests are filtered from statistics."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="test",
            start_time=0.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=5000,
            output_tokens=200,
            success=True,
        ),
        RequestMetrics(
            request_id="req-2",
            config_name="test",
            start_time=0.0,
            time_to_first_token=0.0,
            total_time=0.0,
            input_tokens=5000,
            output_tokens=0,
            success=False,
            error_message="Timeout",
        ),
        RequestMetrics(
            request_id="req-3",
            config_name="test",
            start_time=0.0,
            time_to_first_token=150.0,
            total_time=600.0,
            input_tokens=5000,
            output_tokens=300,
            success=True,
        ),
    ]
    
    results = StatisticsCalculator.compute_configuration_results(
        config_name="test",
        context_size=5000,
        reasoning_enabled=False,
        metrics=metrics,
        total_duration=10.0,
    )
    
    # Verify counts
    assert results.total_requests == 3
    assert results.successful_requests == 2
    assert results.success_rate == pytest.approx(66.67, rel=0.01)
    
    # Verify input throughput only counts successful requests: (5000 + 5000) / 10 = 1000
    assert results.input_throughput_tokens_per_sec == 1000.0
    # Verify output throughput only counts successful requests: (200 + 300) / 10 = 50
    assert results.output_throughput_tokens_per_sec == 50.0
    
    # Verify statistics are computed only from successful requests
    # Mean TTFT should be (100 + 150) / 2 = 125
    assert results.ttft_metrics.mean == 125.0


def test_compute_configuration_results_no_successful_requests():
    """Test that no successful requests raises ValueError."""
    metrics = [
        RequestMetrics(
            request_id="req-1",
            config_name="test",
            start_time=0.0,
            time_to_first_token=0.0,
            total_time=0.0,
            input_tokens=5000,
            output_tokens=0,
            success=False,
            error_message="Timeout",
        ),
    ]
    
    with pytest.raises(ValueError, match="No successful requests"):
        StatisticsCalculator.compute_configuration_results(
            config_name="test",
            context_size=5000,
            reasoning_enabled=False,
            metrics=metrics,
            total_duration=10.0,
        )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
