"""Results reporter for LLM Load Testing Tool with multiple output formats."""

import json
import csv
from typing import Dict
from pathlib import Path

from rich.console import Console
from rich.table import Table

from llm_load_tester.models import ConfigurationResults


class ResultsReporter:
    """Reporter for formatting and outputting load test results."""

    @staticmethod
    def print_summary(results: Dict[str, ConfigurationResults]) -> None:
        """
        Print human-readable summary to console using rich tables.
        
        Displays results grouped by configuration with all key metrics
        including throughput, percentiles, RSD, and success rate.
        
        Args:
            results: Dictionary mapping configuration names to their results.
        """
        console = Console()
        
        console.print("\n[bold cyan]LLM Load Test Results[/bold cyan]\n")
        
        # Create main results table
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Configuration", style="cyan", no_wrap=True)
        table.add_column("Context Size", justify="right")
        table.add_column("Reasoning", justify="center")
        table.add_column("Success Rate", justify="right")
        table.add_column("Input Throughput\n(tokens/s)", justify="right")
        table.add_column("Output Throughput\n(tokens/s)", justify="right")
        table.add_column("TTFT P95\n(ms)", justify="right")
        table.add_column("TTFT P99\n(ms)", justify="right")
        table.add_column("TTFT P99.9\n(ms)", justify="right")
        table.add_column("TTFT RSD\n(%)", justify="right")
        table.add_column("Total P95\n(ms)", justify="right")
        table.add_column("Total P99\n(ms)", justify="right")
        table.add_column("Total P99.9\n(ms)", justify="right")
        table.add_column("Total RSD\n(%)", justify="right")
        
        # Sort results by context size and reasoning mode for consistent display
        sorted_results = sorted(
            results.items(),
            key=lambda x: (x[1].context_size, not x[1].reasoning_enabled)
        )
        
        for config_name, result in sorted_results:
            reasoning_str = "✓" if result.reasoning_enabled else "✗"
            
            # Color code success rate based on value
            if result.success_rate == 100.0:
                success_rate_str = f"[green]{result.success_rate:.1f}%[/green]"
            elif result.success_rate >= 95.0:
                success_rate_str = f"[yellow]{result.success_rate:.1f}%[/yellow]"
            else:
                success_rate_str = f"[red]{result.success_rate:.1f}%[/red]"
            
            table.add_row(
                config_name,
                f"{result.context_size:,}",
                reasoning_str,
                success_rate_str,
                f"{result.input_throughput_tokens_per_sec:.2f}",
                f"{result.output_throughput_tokens_per_sec:.2f}",
                f"{result.ttft_metrics.p95:.2f}",
                f"{result.ttft_metrics.p99:.2f}",
                f"{result.ttft_metrics.p999:.2f}",
                f"{result.ttft_metrics.relative_std_dev:.2f}",
                f"{result.total_time_metrics.p95:.2f}",
                f"{result.total_time_metrics.p99:.2f}",
                f"{result.total_time_metrics.p999:.2f}",
                f"{result.total_time_metrics.relative_std_dev:.2f}",
            )
        
        console.print(table)
        
        # Print summary statistics
        console.print("\n[bold]Summary Statistics:[/bold]")
        for config_name, result in sorted_results:
            console.print(f"\n[cyan]{config_name}[/cyan]:")
            console.print(f"  Total Requests: {result.total_requests}")
            console.print(f"  Successful: {result.successful_requests}")
            
            # Highlight failures if any
            failed_requests = result.total_requests - result.successful_requests
            if failed_requests > 0:
                console.print(f"  [red]Failed: {failed_requests} ({100 - result.success_rate:.1f}%)[/red]")
            console.print(f"  Duration: {result.total_duration_sec:.2f}s")
            console.print(f"  TTFT Mean: {result.ttft_metrics.mean:.2f}ms (σ={result.ttft_metrics.std_dev:.2f})")
            console.print(f"  Total Time Mean: {result.total_time_metrics.mean:.2f}ms (σ={result.total_time_metrics.std_dev:.2f})")

    @staticmethod
    def export_json(results: Dict[str, ConfigurationResults], filepath: str) -> None:
        """
        Export results to JSON file.
        
        Creates a JSON file with complete results for all configurations,
        including all metrics and statistical measures.
        
        Args:
            results: Dictionary mapping configuration names to their results.
            filepath: Path where JSON file should be saved.
        """
        output_data = {
            "configurations": {
                config_name: result.to_dict()
                for config_name, result in results.items()
            }
        }
        
        output_path = Path(filepath)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2)
        
        print(f"Results exported to JSON: {filepath}")

    @staticmethod
    def export_raw_requests_csv(metrics_collector, filepath: str) -> None:
        """
        Export raw request data to CSV file.
        
        Creates a CSV file with one row per request, including all captured
        metrics for detailed analysis.
        
        Args:
            metrics_collector: MetricsCollector instance with all request metrics.
            filepath: Path where CSV file should be saved.
        """
        output_path = Path(filepath)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Define CSV columns for raw request data
        fieldnames = [
            'request_id',
            'config_name',
            'start_time',
            'end_time',
            'total_duration_ms',
            'time_to_first_token_ms',
            'http_status_code',
            'retry_count',
            'input_tokens',
            'output_tokens',
            'success',
            'error_message'
        ]
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            # Get all metrics from the collector
            all_metrics = metrics_collector.get_all_metrics()
            
            # Sort by start time
            all_metrics.sort(key=lambda m: m.start_time)
            
            for metric in all_metrics:
                row = {
                    'request_id': metric.request_id,
                    'config_name': metric.config_name,
                    'start_time': metric.start_time,
                    'end_time': metric.start_time + (metric.total_time / 1000.0),  # Convert ms to seconds
                    'total_duration_ms': metric.total_time,
                    'time_to_first_token_ms': metric.time_to_first_token,
                    'http_status_code': metric.http_status_code if metric.http_status_code else '',
                    'retry_count': metric.retry_count,
                    'input_tokens': metric.input_tokens,
                    'output_tokens': metric.output_tokens,
                    'success': metric.success,
                    'error_message': metric.error_message if metric.error_message else ''
                }
                writer.writerow(row)
        
        print(f"Raw request data exported to CSV: {filepath}")

    @staticmethod
    def export_csv(results: Dict[str, ConfigurationResults], filepath: str) -> None:
        """
        Export results to CSV file.
        
        Creates a CSV file with one row per configuration, including all
        key metrics in a flat structure suitable for spreadsheet analysis.
        
        Args:
            results: Dictionary mapping configuration names to their results.
            filepath: Path where CSV file should be saved.
        """
        output_path = Path(filepath)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Define CSV columns
        fieldnames = [
            'config_name',
            'context_size',
            'reasoning_enabled',
            'total_requests',
            'successful_requests',
            'success_rate',
            'input_throughput_tokens_per_sec',
            'output_throughput_tokens_per_sec',
            'total_duration_sec',
            'ttft_p95',
            'ttft_p99',
            'ttft_p999',
            'ttft_mean',
            'ttft_std_dev',
            'ttft_rsd',
            'total_time_p95',
            'total_time_p99',
            'total_time_p999',
            'total_time_mean',
            'total_time_std_dev',
            'total_time_rsd',
        ]
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            
            # Sort results by context size and reasoning mode
            sorted_results = sorted(
                results.items(),
                key=lambda x: (x[1].context_size, not x[1].reasoning_enabled)
            )
            
            for config_name, result in sorted_results:
                row = {
                    'config_name': result.config_name,
                    'context_size': result.context_size,
                    'reasoning_enabled': result.reasoning_enabled,
                    'total_requests': result.total_requests,
                    'successful_requests': result.successful_requests,
                    'success_rate': result.success_rate,
                    'input_throughput_tokens_per_sec': result.input_throughput_tokens_per_sec,
                    'output_throughput_tokens_per_sec': result.output_throughput_tokens_per_sec,
                    'total_duration_sec': result.total_duration_sec,
                    'ttft_p95': result.ttft_metrics.p95,
                    'ttft_p99': result.ttft_metrics.p99,
                    'ttft_p999': result.ttft_metrics.p999,
                    'ttft_mean': result.ttft_metrics.mean,
                    'ttft_std_dev': result.ttft_metrics.std_dev,
                    'ttft_rsd': result.ttft_metrics.relative_std_dev,
                    'total_time_p95': result.total_time_metrics.p95,
                    'total_time_p99': result.total_time_metrics.p99,
                    'total_time_p999': result.total_time_metrics.p999,
                    'total_time_mean': result.total_time_metrics.mean,
                    'total_time_std_dev': result.total_time_metrics.std_dev,
                    'total_time_rsd': result.total_time_metrics.relative_std_dev,
                }
                writer.writerow(row)
        
        print(f"Results exported to CSV: {filepath}")

    @staticmethod
    def _format_metrics_table(results: Dict[str, ConfigurationResults]) -> str:
        """
        Format results as ASCII table.
        
        Creates a plain text table representation of results suitable
        for logging or text-based output.
        
        Args:
            results: Dictionary mapping configuration names to their results.
            
        Returns:
            String containing formatted ASCII table.
        """
        # Sort results by context size and reasoning mode
        sorted_results = sorted(
            results.items(),
            key=lambda x: (x[1].context_size, not x[1].reasoning_enabled)
        )
        
        # Build table header
        lines = []
        lines.append("=" * 170)
        lines.append(f"{'Configuration':<30} {'Context':<10} {'Reasoning':<10} {'Success':<10} {'Input':<12} {'Output':<12} {'TTFT P95':<10} {'TTFT P99':<10} {'Total P95':<10} {'Total P99':<10}")
        lines.append(f"{'':30} {'Size':10} {'':10} {'Rate':10} {'Throughput':12} {'Throughput':12} {'(ms)':10} {'(ms)':10} {'(ms)':10} {'(ms)':10}")
        lines.append("-" * 170)
        
        # Add data rows
        for config_name, result in sorted_results:
            reasoning_str = "Yes" if result.reasoning_enabled else "No"
            lines.append(
                f"{config_name:<30} "
                f"{result.context_size:<10,} "
                f"{reasoning_str:<10} "
                f"{result.success_rate:>9.1f}% "
                f"{result.input_throughput_tokens_per_sec:>11.2f} "
                f"{result.output_throughput_tokens_per_sec:>11.2f} "
                f"{result.ttft_metrics.p95:>9.2f} "
                f"{result.ttft_metrics.p99:>9.2f} "
                f"{result.total_time_metrics.p95:>9.2f} "
                f"{result.total_time_metrics.p99:>9.2f}"
            )
        
        lines.append("=" * 170)
        
        return "\n".join(lines)
