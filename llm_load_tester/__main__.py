"""CLI entry point for the LLM Load Testing Tool."""

import argparse
import asyncio
import logging
import signal
import sys
from typing import Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from llm_load_tester.config import LoadTestConfig
from llm_load_tester.test_runner import LoadTestRunner
from llm_load_tester.reporter import ResultsReporter


# Global flag for graceful shutdown
shutdown_requested = False


def signal_handler(signum, frame):
    """Handle keyboard interrupt gracefully."""
    global shutdown_requested
    shutdown_requested = True
    console = Console()
    console.print("\n[yellow]Shutdown requested. Finishing current requests...[/yellow]")


def setup_logging(verbose: bool = False) -> None:
    """Configure logging for the application.
    
    Args:
        verbose: If True, set log level to DEBUG, otherwise INFO.
    """
    log_level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def create_argument_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser.
    
    Returns:
        Configured ArgumentParser instance.
    """
    parser = argparse.ArgumentParser(
        description="Load testing tool for OpenAI-compatible LLM endpoints",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with config file
  python -m llm_load_tester --config config.yaml

  # Override specific parameters
  python -m llm_load_tester --config config.yaml --concurrency 100

  # Use CLI arguments only
  python -m llm_load_tester --endpoint https://api.openai.com/v1/chat/completions \\
      --api-key $API_KEY --model gpt-4 --requests-per-config 50

  # Duration-based test
  python -m llm_load_tester --config config.yaml --duration 300

  # Export results
  python -m llm_load_tester --config config.yaml \\
      --output-json results.json --output-csv results.csv
        """
    )

    # Configuration file
    parser.add_argument(
        "--config",
        type=str,
        help="Path to YAML configuration file",
    )

    # Endpoint configuration
    parser.add_argument(
        "--endpoint",
        type=str,
        help="LLM endpoint URL (e.g., https://api.openai.com/v1/chat/completions)",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        help="API key for authentication",
    )
    parser.add_argument(
        "--model",
        type=str,
        help="Model name to use (default: gpt-4)",
    )

    # Test parameters
    parser.add_argument(
        "--context-sizes",
        type=int,
        nargs="+",
        help="Context window sizes in tokens (default: 5000 50000 200000)",
    )
    parser.add_argument(
        "--reasoning-modes",
        type=lambda x: x.lower() in ('true', '1', 'yes'),
        nargs="+",
        help="Reasoning modes to test (true/false, default: true false)",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        help="Number of concurrent requests (default: 50)",
    )
    parser.add_argument(
        "--requests-per-config",
        type=int,
        help="Total number of requests per configuration (default: 100)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        help="Test duration in seconds (alternative to --requests-per-config)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        help="Request timeout in seconds (default: 300)",
    )

    # Output options
    parser.add_argument(
        "--output-json",
        type=str,
        help="Path to save JSON results",
    )
    parser.add_argument(
        "--output-csv",
        type=str,
        help="Path to save CSV summary results",
    )
    parser.add_argument(
        "--output-raw-csv",
        type=str,
        help="Path to save raw request data as CSV (includes all individual request metrics)",
    )
    parser.add_argument(
        "--no-console",
        action="store_true",
        help="Disable console output (only export to files)",
    )

    # Logging options
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--debug-requests",
        action="store_true",
        help="Print request and response details to console (useful for debugging)",
    )

    return parser


async def run_load_test(
    config: LoadTestConfig,
    output_json: Optional[str] = None,
    output_csv: Optional[str] = None,
    output_raw_csv: Optional[str] = None,
    show_console: bool = True
) -> int:
    """Execute the load test with progress indicators.
    
    Args:
        config: Load test configuration
        output_json: Path to save JSON results (optional)
        output_csv: Path to save CSV results (optional)
        show_console: Whether to show console output
        
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    console = Console()
    
    # Display configuration
    if show_console:
        console.print("\n[bold cyan]LLM Load Tester v0.1.0[/bold cyan]\n")
        console.print("[bold]Configuration:[/bold]")
        console.print(f"  Endpoint: {config.endpoint_url}")
        console.print(f"  Model: {config.model_name}")
        console.print(f"  Context sizes: {config.context_sizes}")
        console.print(f"  Reasoning modes: {config.reasoning_modes}")
        console.print(f"  Concurrency: {config.concurrency}")
        if config.requests_per_config:
            console.print(f"  Requests per config: {config.requests_per_config}")
        if config.duration_seconds:
            console.print(f"  Duration: {config.duration_seconds}s")
        console.print()
    
    # Get test configurations
    test_configs = config.get_test_configurations()
    
    # Create test runner
    test_runner = LoadTestRunner(config)
    
    # Run tests with progress indicator
    try:
        if show_console:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TaskProgressColumn(),
                console=console
            ) as progress:
                # Calculate total requests across all configurations
                total_requests = (
                    len(test_configs) * config.requests_per_config 
                    if config.requests_per_config else 0
                )
                
                # Add overall progress task
                if total_requests > 0:
                    overall_task = progress.add_task(
                        f"[cyan]Running {len(test_configs)} test configurations...",
                        total=total_requests
                    )
                else:
                    # Duration-based test, use config count
                    overall_task = progress.add_task(
                        f"[cyan]Running {len(test_configs)} test configurations...",
                        total=len(test_configs)
                    )
                
                # Run tests
                results = {}
                for i, test_config in enumerate(test_configs, 1):
                    if shutdown_requested:
                        console.print("\n[yellow]Shutdown requested. Stopping test execution.[/yellow]")
                        break
                    
                    progress.update(
                        overall_task,
                        description=f"[cyan]Running configuration {i}/{len(test_configs)}: {test_config.name}"
                    )
                    
                    try:
                        # Pass progress and task for real-time updates
                        config_results = await test_runner.run_single_configuration(
                            context_size=test_config.context_size,
                            reasoning_enabled=test_config.reasoning_enabled,
                            progress=progress if total_requests > 0 else None,
                            progress_task=overall_task if total_requests > 0 else None
                        )
                        results[test_config.name] = config_results
                        
                        # For duration-based tests, advance by 1 config
                        if total_requests == 0:
                            progress.advance(overall_task)
                    except Exception as e:
                        console.print(f"[red]Error in configuration {test_config.name}: {e}[/red]")
                        logging.error(f"Configuration {test_config.name} failed: {e}", exc_info=True)
                        continue
                
                progress.update(overall_task, description="[green]✓ All tests completed")
        else:
            # Run without progress indicator
            results = await test_runner.run_all_tests()
        
        # Check if we have any results
        if not results:
            console.print("[red]No test results to report. All configurations failed.[/red]")
            return 1
        
        # Display results
        if show_console:
            ResultsReporter.print_summary(results)
            
            # Display performance monitoring results
            if test_runner.performance_stats:
                perf_stats = test_runner.performance_stats.get("overall")
                if perf_stats:
                    console.print("\n[bold cyan]Client Performance Monitoring[/bold cyan]\n")
                    console.print(f"  Max CPU Usage: {perf_stats.max_cpu_percent:.1f}%")
                    console.print(f"  Avg CPU Usage: {perf_stats.avg_cpu_percent:.1f}%")
                    console.print(f"  Max Memory Usage: {perf_stats.max_memory_mb:.1f} MB")
                    console.print(f"  Avg Memory Usage: {perf_stats.avg_memory_mb:.1f} MB")
                    console.print(f"  CPU Warnings: {perf_stats.cpu_warnings}")
                    
                    if perf_stats.cpu_warnings > 0:
                        console.print(
                            f"\n[yellow]⚠ Warning: Client CPU exceeded 80% threshold "
                            f"{perf_stats.cpu_warnings} times.[/yellow]"
                        )
                        console.print(
                            "[yellow]  This may indicate the client is the bottleneck. "
                            "Consider reducing concurrency.[/yellow]"
                        )
                    else:
                        console.print("\n[green]✓ Client performance was within acceptable limits[/green]")
        
        # Export results
        if output_json:
            ResultsReporter.export_json(results, output_json)
        
        if output_csv:
            ResultsReporter.export_csv(results, output_csv)
        
        if output_raw_csv:
            ResultsReporter.export_raw_requests_csv(test_runner.metrics_collector, output_raw_csv)
        
        if show_console:
            console.print("\n[bold green]✓ Load test completed successfully[/bold green]\n")
        
        return 0
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Test interrupted by user[/yellow]")
        return 1
    except Exception as e:
        console.print(f"\n[red]Fatal error: {e}[/red]")
        logging.error("Fatal error during test execution", exc_info=True)
        return 1


def main() -> int:
    """Main entry point for the CLI application.
    
    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    # Set up signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    
    # Parse arguments
    parser = create_argument_parser()
    args = parser.parse_args()
    
    # Set up logging
    setup_logging(verbose=args.verbose)
    
    try:
        # Load configuration from file or CLI arguments
        config = LoadTestConfig.from_args(args)
        
        # Run the load test
        exit_code = asyncio.run(
            run_load_test(
                config=config,
                output_json=args.output_json,
                output_csv=args.output_csv,
                output_raw_csv=args.output_raw_csv,
                show_console=not args.no_console
            )
        )
        
        return exit_code
        
    except (ValueError, FileNotFoundError) as e:
        console = Console()
        console.print(f"[red]Configuration error: {e}[/red]", file=sys.stderr)
        return 1
    except Exception as e:
        console = Console()
        console.print(f"[red]Unexpected error: {e}[/red]", file=sys.stderr)
        logging.error("Unexpected error", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
