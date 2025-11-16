"""Statistics calculator for LLM Load Testing Tool metrics."""

from typing import List, Tuple
import numpy as np

from llm_load_tester.models import (
    RequestMetrics,
    StatisticalMetrics,
    ConfigurationResults,
)


class StatisticsCalculator:
    """Calculator for statistical metrics from load test results."""

    @staticmethod
    def calculate_percentiles(values: List[float]) -> Tuple[float, float, float]:
        """
        Calculate 95th, 99th, and 99.9th percentiles using numpy.

        Args:
            values: List of numeric values to calculate percentiles from.

        Returns:
            Tuple of (p95, p99, p999) percentile values.

        Raises:
            ValueError: If values list is empty.
        """
        if not values:
            raise ValueError("Cannot calculate percentiles from empty list")

        arr = np.array(values)
        p95 = float(np.percentile(arr, 95))
        p99 = float(np.percentile(arr, 99))
        p999 = float(np.percentile(arr, 99.9))

        return p95, p99, p999

    @staticmethod
    def calculate_rsd(values: List[float]) -> float:
        """
        Calculate relative standard deviation as percentage.

        RSD = (standard_deviation / mean) * 100

        Args:
            values: List of numeric values to calculate RSD from.

        Returns:
            Relative standard deviation as a percentage.

        Raises:
            ValueError: If values list is empty or mean is zero.
        """
        if not values:
            raise ValueError("Cannot calculate RSD from empty list")

        arr = np.array(values)
        mean = float(np.mean(arr))
        std_dev = float(np.std(arr, ddof=1))  # Sample standard deviation

        if mean == 0:
            raise ValueError("Cannot calculate RSD when mean is zero")

        rsd = (std_dev / mean) * 100
        return float(rsd)

    @staticmethod
    def calculate_input_throughput(
        metrics: List[RequestMetrics], total_duration: float
    ) -> float:
        """
        Calculate input tokens per second across all successful requests.

        Input Throughput = total_input_tokens / total_duration_seconds

        Args:
            metrics: List of request metrics (only successful requests counted).
            total_duration: Total duration of the test in seconds.

        Returns:
            Input throughput in tokens per second.

        Raises:
            ValueError: If total_duration is zero or negative.
        """
        if total_duration <= 0:
            raise ValueError("Total duration must be positive")

        # Sum input tokens from successful requests only
        total_input_tokens = sum(
            m.input_tokens for m in metrics if m.success
        )

        throughput = total_input_tokens / total_duration
        return float(throughput)

    @staticmethod
    def calculate_output_throughput(
        metrics: List[RequestMetrics], total_duration: float
    ) -> float:
        """
        Calculate output tokens per second across all successful requests.

        Output Throughput = total_output_tokens / total_duration_seconds

        Args:
            metrics: List of request metrics (only successful requests counted).
            total_duration: Total duration of the test in seconds.

        Returns:
            Output throughput in tokens per second.

        Raises:
            ValueError: If total_duration is zero or negative.
        """
        if total_duration <= 0:
            raise ValueError("Total duration must be positive")

        # Sum output tokens from successful requests only
        total_output_tokens = sum(
            m.output_tokens for m in metrics if m.success
        )

        throughput = total_output_tokens / total_duration
        return float(throughput)

    @staticmethod
    def compute_configuration_results(
        config_name: str,
        context_size: int,
        reasoning_enabled: bool,
        metrics: List[RequestMetrics],
        total_duration: float,
    ) -> ConfigurationResults:
        """
        Compute all statistical metrics for a test configuration.

        Filters out failed requests before computing statistics.

        Args:
            config_name: Name of the test configuration.
            context_size: Context window size in tokens.
            reasoning_enabled: Whether reasoning mode was enabled.
            metrics: List of all request metrics for this configuration.
            total_duration: Total duration of the test in seconds.

        Returns:
            ConfigurationResults with all aggregated metrics.

        Raises:
            ValueError: If no successful requests to compute statistics from.
        """
        total_requests = len(metrics)
        successful_metrics = [m for m in metrics if m.success]
        successful_requests = len(successful_metrics)

        if successful_requests == 0:
            raise ValueError(
                f"No successful requests for configuration {config_name}"
            )

        success_rate = (successful_requests / total_requests) * 100

        # Extract timing values from successful requests
        ttft_values = [m.time_to_first_token for m in successful_metrics]
        total_time_values = [m.total_time for m in successful_metrics]

        # Calculate TTFT statistics
        ttft_p95, ttft_p99, ttft_p999 = StatisticsCalculator.calculate_percentiles(
            ttft_values
        )
        ttft_mean = float(np.mean(ttft_values))
        ttft_std = float(np.std(ttft_values, ddof=1))
        ttft_rsd = StatisticsCalculator.calculate_rsd(ttft_values)

        ttft_metrics = StatisticalMetrics(
            p95=ttft_p95,
            p99=ttft_p99,
            p999=ttft_p999,
            mean=ttft_mean,
            std_dev=ttft_std,
            relative_std_dev=ttft_rsd,
        )

        # Calculate total time statistics
        (
            total_p95,
            total_p99,
            total_p999,
        ) = StatisticsCalculator.calculate_percentiles(total_time_values)
        total_mean = float(np.mean(total_time_values))
        total_std = float(np.std(total_time_values, ddof=1))
        total_rsd = StatisticsCalculator.calculate_rsd(total_time_values)

        total_time_metrics = StatisticalMetrics(
            p95=total_p95,
            p99=total_p99,
            p999=total_p999,
            mean=total_mean,
            std_dev=total_std,
            relative_std_dev=total_rsd,
        )

        # Calculate input and output throughput separately
        input_throughput = StatisticsCalculator.calculate_input_throughput(
            successful_metrics, total_duration
        )
        output_throughput = StatisticsCalculator.calculate_output_throughput(
            successful_metrics, total_duration
        )

        return ConfigurationResults(
            config_name=config_name,
            context_size=context_size,
            reasoning_enabled=reasoning_enabled,
            total_requests=total_requests,
            successful_requests=successful_requests,
            success_rate=success_rate,
            input_throughput_tokens_per_sec=input_throughput,
            output_throughput_tokens_per_sec=output_throughput,
            ttft_metrics=ttft_metrics,
            total_time_metrics=total_time_metrics,
            total_duration_sec=total_duration,
        )
