"""Tests for MetricsCollector class."""

import pytest
import threading
import time
from llm_load_tester.metrics_collector import MetricsCollector
from llm_load_tester.models import RequestMetrics


@pytest.fixture
def collector():
    """Create a fresh MetricsCollector instance for each test."""
    return MetricsCollector()


@pytest.fixture
def sample_metrics():
    """Create sample RequestMetrics for testing."""
    return [
        RequestMetrics(
            request_id="req-1",
            config_name="5000tokens-reasoning-on",
            start_time=1000.0,
            time_to_first_token=100.0,
            total_time=500.0,
            input_tokens=5000,
            output_tokens=150,
            success=True,
        ),
        RequestMetrics(
            request_id="req-2",
            config_name="5000tokens-reasoning-on",
            start_time=1001.0,
            time_to_first_token=120.0,
            total_time=550.0,
            input_tokens=5000,
            output_tokens=160,
            success=True,
        ),
        RequestMetrics(
            request_id="req-3",
            config_name="50000tokens-reasoning-off",
            start_time=1002.0,
            time_to_first_token=200.0,
            total_time=1000.0,
            input_tokens=50000,
            output_tokens=200,
            success=True,
        ),
        RequestMetrics(
            request_id="req-4",
            config_name="5000tokens-reasoning-on",
            start_time=1003.0,
            time_to_first_token=110.0,
            total_time=520.0,
            input_tokens=5000,
            output_tokens=155,
            success=False,
            error_message="Timeout",
        ),
    ]


def test_add_metric(collector, sample_metrics):
    """Test adding a single metric."""
    collector.add_metric(sample_metrics[0])
    
    assert collector.count() == 1
    all_metrics = collector.get_all_metrics()
    assert len(all_metrics) == 1
    assert all_metrics[0].request_id == "req-1"


def test_add_multiple_metrics(collector, sample_metrics):
    """Test adding multiple metrics."""
    for metric in sample_metrics:
        collector.add_metric(metric)
    
    assert collector.count() == 4
    all_metrics = collector.get_all_metrics()
    assert len(all_metrics) == 4


def test_get_metrics_for_config(collector, sample_metrics):
    """Test filtering metrics by configuration name."""
    for metric in sample_metrics:
        collector.add_metric(metric)
    
    # Get metrics for first config
    config1_metrics = collector.get_metrics_for_config("5000tokens-reasoning-on")
    assert len(config1_metrics) == 3
    assert all(m.config_name == "5000tokens-reasoning-on" for m in config1_metrics)
    
    # Get metrics for second config
    config2_metrics = collector.get_metrics_for_config("50000tokens-reasoning-off")
    assert len(config2_metrics) == 1
    assert config2_metrics[0].request_id == "req-3"


def test_get_metrics_for_nonexistent_config(collector, sample_metrics):
    """Test filtering with a config name that doesn't exist."""
    for metric in sample_metrics:
        collector.add_metric(metric)
    
    result = collector.get_metrics_for_config("nonexistent-config")
    assert result == []


def test_clear(collector, sample_metrics):
    """Test clearing all metrics."""
    for metric in sample_metrics:
        collector.add_metric(metric)
    
    assert collector.count() == 4
    
    collector.clear()
    
    assert collector.count() == 0
    assert collector.get_all_metrics() == []


def test_get_all_metrics_returns_copy(collector, sample_metrics):
    """Test that get_all_metrics returns a copy, not the original list."""
    collector.add_metric(sample_metrics[0])
    
    metrics1 = collector.get_all_metrics()
    metrics2 = collector.get_all_metrics()
    
    # Modifying one list shouldn't affect the other
    metrics1.append(sample_metrics[1])
    
    assert len(metrics1) == 2
    assert len(metrics2) == 1
    assert collector.count() == 1


def test_thread_safety_concurrent_adds(collector, sample_metrics):
    """Test thread-safe addition of metrics from multiple threads."""
    num_threads = 10
    metrics_per_thread = 100
    
    def add_metrics():
        for i in range(metrics_per_thread):
            metric = RequestMetrics(
                request_id=f"req-{threading.current_thread().name}-{i}",
                config_name="test-config",
                start_time=time.time(),
                time_to_first_token=100.0,
                total_time=500.0,
                input_tokens=5000,
                output_tokens=150,
                success=True,
            )
            collector.add_metric(metric)
    
    threads = []
    for i in range(num_threads):
        thread = threading.Thread(target=add_metrics, name=f"thread-{i}")
        threads.append(thread)
        thread.start()
    
    for thread in threads:
        thread.join()
    
    # All metrics should be collected
    assert collector.count() == num_threads * metrics_per_thread


def test_thread_safety_concurrent_reads_and_writes(collector, sample_metrics):
    """Test thread-safe concurrent reads and writes."""
    stop_flag = threading.Event()
    read_counts = []
    
    def writer():
        for i in range(50):
            metric = RequestMetrics(
                request_id=f"req-writer-{i}",
                config_name="test-config",
                start_time=time.time(),
                time_to_first_token=100.0,
                total_time=500.0,
                input_tokens=5000,
                output_tokens=150,
                success=True,
            )
            collector.add_metric(metric)
            time.sleep(0.001)
    
    def reader():
        while not stop_flag.is_set():
            count = collector.count()
            read_counts.append(count)
            time.sleep(0.001)
    
    # Start writer and reader threads
    writer_thread = threading.Thread(target=writer)
    reader_thread = threading.Thread(target=reader)
    
    writer_thread.start()
    reader_thread.start()
    
    writer_thread.join()
    stop_flag.set()
    reader_thread.join()
    
    # Final count should be 50
    assert collector.count() == 50
    # Read counts should be monotonically increasing (no race conditions)
    assert all(read_counts[i] <= read_counts[i+1] for i in range(len(read_counts)-1))


def test_empty_collector(collector):
    """Test operations on an empty collector."""
    assert collector.count() == 0
    assert collector.get_all_metrics() == []
    assert collector.get_metrics_for_config("any-config") == []
    
    # Clear on empty collector should not raise error
    collector.clear()
    assert collector.count() == 0


def test_filter_preserves_failed_requests(collector, sample_metrics):
    """Test that filtering includes both successful and failed requests."""
    for metric in sample_metrics:
        collector.add_metric(metric)
    
    config_metrics = collector.get_metrics_for_config("5000tokens-reasoning-on")
    
    # Should include both successful and failed requests
    assert len(config_metrics) == 3
    successful = [m for m in config_metrics if m.success]
    failed = [m for m in config_metrics if not m.success]
    
    assert len(successful) == 2
    assert len(failed) == 1
    assert failed[0].error_message == "Timeout"
