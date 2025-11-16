"""Tests for ResultsReporter class."""

import json
import csv
from pathlib import Path
import tempfile
import pytest

from llm_load_tester.reporter import ResultsReporter
from llm_load_tester.models import (
    ConfigurationResults,
    StatisticalMetrics,
)


@pytest.fixture
def sample_results():
    """Create sample configuration results for testing."""
    ttft_metrics_1 = StatisticalMetrics(
        p95=150.5,
        p99=200.3,
        p999=250.7,
        mean=100.2,
        std_dev=25.5,
        relative_std_dev=25.45,
    )
    
    total_time_metrics_1 = StatisticalMetrics(
        p95=1500.5,
        p99=2000.3,
        p999=2500.7,
        mean=1000.2,
        std_dev=255.5,
        relative_std_dev=25.55,
    )
    
    config_1 = ConfigurationResults(
        config_name="5000tokens-reasoning-on",
        context_size=5000,
        reasoning_enabled=True,
        total_requests=100,
        successful_requests=98,
        success_rate=98.0,
        input_throughput_tokens_per_sec=5000.0,
        output_throughput_tokens_per_sec=125.5,
        ttft_metrics=ttft_metrics_1,
        total_time_metrics=total_time_metrics_1,
        total_duration_sec=60.5,
    )
    
    ttft_metrics_2 = StatisticalMetrics(
        p95=120.3,
        p99=180.5,
        p999=220.8,
        mean=90.1,
        std_dev=20.3,
        relative_std_dev=22.53,
    )
    
    total_time_metrics_2 = StatisticalMetrics(
        p95=1200.3,
        p99=1800.5,
        p999=2200.8,
        mean=900.1,
        std_dev=203.3,
        relative_std_dev=22.59,
    )
    
    config_2 = ConfigurationResults(
        config_name="5000tokens-reasoning-off",
        context_size=5000,
        reasoning_enabled=False,
        total_requests=100,
        successful_requests=100,
        success_rate=100.0,
        input_throughput_tokens_per_sec=50000.0,
        output_throughput_tokens_per_sec=150.2,
        ttft_metrics=ttft_metrics_2,
        total_time_metrics=total_time_metrics_2,
        total_duration_sec=55.3,
    )
    
    return {
        "5000tokens-reasoning-on": config_1,
        "5000tokens-reasoning-off": config_2,
    }


def test_print_summary(sample_results, capsys):
    """Test print_summary displays results correctly."""
    ResultsReporter.print_summary(sample_results)
    
    captured = capsys.readouterr()
    output = captured.out
    
    # Check that key information is present
    assert "LLM Load Test Results" in output
    assert "5000tokens-reasoning-on" in output
    assert "5000tokens-reasoning-off" in output
    assert "Summary Statistics:" in output
    assert "Total Requests: 100" in output
    assert "Successful: 98" in output
    assert "Successful: 100" in output
    assert "Duration: 60.50s" in output
    assert "Duration: 55.30s" in output


def test_export_json(sample_results):
    """Test export_json creates valid JSON file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = Path(tmpdir) / "results.json"
        
        ResultsReporter.export_json(sample_results, str(filepath))
        
        # Verify file was created
        assert filepath.exists()
        
        # Verify JSON content
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert "configurations" in data
        assert "5000tokens-reasoning-on" in data["configurations"]
        assert "5000tokens-reasoning-off" in data["configurations"]
        
        config_1 = data["configurations"]["5000tokens-reasoning-on"]
        assert config_1["context_size"] == 5000
        assert config_1["reasoning_enabled"] is True
        assert config_1["success_rate"] == 98.0
        assert config_1["input_throughput_tokens_per_sec"] == 5000.0
        assert config_1["output_throughput_tokens_per_sec"] == 125.5
        assert config_1["ttft_metrics"]["p95"] == 150.5
        assert config_1["total_time_metrics"]["p99"] == 2000.3


def test_export_csv(sample_results):
    """Test export_csv creates valid CSV file."""
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = Path(tmpdir) / "results.csv"
        
        ResultsReporter.export_csv(sample_results, str(filepath))
        
        # Verify file was created
        assert filepath.exists()
        
        # Verify CSV content
        with open(filepath, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        assert len(rows) == 2
        
        # Check first row (sorted by context size and reasoning)
        row_1 = rows[0]
        assert row_1["config_name"] == "5000tokens-reasoning-on"
        assert row_1["context_size"] == "5000"
        assert row_1["reasoning_enabled"] == "True"
        assert row_1["success_rate"] == "98.0"
        assert row_1["input_throughput_tokens_per_sec"] == "5000.0"
        assert row_1["output_throughput_tokens_per_sec"] == "125.5"
        assert row_1["ttft_p95"] == "150.5"
        assert row_1["total_time_p99"] == "2000.3"
        
        # Check second row
        row_2 = rows[1]
        assert row_2["config_name"] == "5000tokens-reasoning-off"
        assert row_2["reasoning_enabled"] == "False"


def test_format_metrics_table(sample_results):
    """Test _format_metrics_table creates ASCII table."""
    table = ResultsReporter._format_metrics_table(sample_results)
    
    # Check table structure
    assert "Configuration" in table
    assert "Context" in table
    assert "Reasoning" in table
    assert "Success" in table
    assert "Throughput" in table
    assert "TTFT P95" in table
    assert "Total P95" in table
    
    # Check data is present
    assert "5000tokens-reasoning-on" in table
    assert "5000tokens-reasoning-off" in table
    assert "5,000" in table  # formatted context size
    assert "125.5" in table  # throughput
    assert "98.0%" in table  # success rate


def test_export_json_creates_directory(sample_results):
    """Test export_json creates parent directories if needed."""
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = Path(tmpdir) / "subdir" / "results.json"
        
        ResultsReporter.export_json(sample_results, str(filepath))
        
        assert filepath.exists()


def test_export_csv_creates_directory(sample_results):
    """Test export_csv creates parent directories if needed."""
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = Path(tmpdir) / "subdir" / "results.csv"
        
        ResultsReporter.export_csv(sample_results, str(filepath))
        
        assert filepath.exists()


def test_results_sorted_by_context_and_reasoning():
    """Test that results are sorted consistently."""
    ttft_metrics = StatisticalMetrics(
        p95=100.0, p99=150.0, p999=200.0,
        mean=80.0, std_dev=20.0, relative_std_dev=25.0
    )
    total_metrics = StatisticalMetrics(
        p95=1000.0, p99=1500.0, p999=2000.0,
        mean=800.0, std_dev=200.0, relative_std_dev=25.0
    )
    
    results = {
        "50000tokens-reasoning-off": ConfigurationResults(
            config_name="50000tokens-reasoning-off",
            context_size=50000,
            reasoning_enabled=False,
            total_requests=100,
            successful_requests=100,
            success_rate=100.0,
            input_throughput_tokens_per_sec=50000.0,
            output_throughput_tokens_per_sec=100.0,
            ttft_metrics=ttft_metrics,
            total_time_metrics=total_metrics,
            total_duration_sec=60.0,
        ),
        "5000tokens-reasoning-on": ConfigurationResults(
            config_name="5000tokens-reasoning-on",
            context_size=5000,
            reasoning_enabled=True,
            total_requests=100,
            successful_requests=100,
            success_rate=100.0,
            input_throughput_tokens_per_sec=5000.0,
            output_throughput_tokens_per_sec=100.0,
            ttft_metrics=ttft_metrics,
            total_time_metrics=total_metrics,
            total_duration_sec=60.0,
        ),
        "5000tokens-reasoning-off": ConfigurationResults(
            config_name="5000tokens-reasoning-off",
            context_size=5000,
            reasoning_enabled=False,
            total_requests=100,
            successful_requests=100,
            success_rate=100.0,
            input_throughput_tokens_per_sec=5000.0,
            output_throughput_tokens_per_sec=100.0,
            ttft_metrics=ttft_metrics,
            total_time_metrics=total_metrics,
            total_duration_sec=60.0,
        ),
    }
    
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = Path(tmpdir) / "results.csv"
        ResultsReporter.export_csv(results, str(filepath))
        
        with open(filepath, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        
        # Should be sorted: 5000-on, 5000-off, 50000-off
        assert rows[0]["config_name"] == "5000tokens-reasoning-on"
        assert rows[1]["config_name"] == "5000tokens-reasoning-off"
        assert rows[2]["config_name"] == "50000tokens-reasoning-off"
