"""Test runner with concurrency control for LLM Load Testing Tool."""

import asyncio
import time
import logging
from typing import Dict, List
import uuid

import aiohttp

from llm_load_tester.config import LoadTestConfig, TestConfiguration
from llm_load_tester.prompt_generator import PromptGenerator
from llm_load_tester.metrics_collector import MetricsCollector
from llm_load_tester.request_executor import RequestExecutor
from llm_load_tester.statistics import StatisticsCalculator
from llm_load_tester.models import ConfigurationResults, RequestMetrics
from llm_load_tester.performance_monitor import PerformanceMonitor, PerformanceStats


logger = logging.getLogger(__name__)


class LoadTestRunner:
    """Orchestrates concurrent request execution for load testing.
    
    This class manages the execution of all test configurations, controlling
    concurrency with asyncio.Semaphore and collecting metrics for analysis.
    
    Attributes:
        config: Load test configuration
        prompt_generator: Generator for creating prompts with target token counts
        metrics_collector: Collector for aggregating request metrics
    """
    
    def __init__(self, config: LoadTestConfig, enable_monitoring: bool = True):
        """Initialize the test runner.
        
        Args:
            config: LoadTestConfig with all test parameters
            enable_monitoring: Whether to enable performance monitoring (default: True)
        """
        self.config = config
        self.prompt_generator = PromptGenerator(tokenizer_name=config.model_name)
        self.metrics_collector = MetricsCollector()
        self.performance_monitor = PerformanceMonitor() if enable_monitoring else None
        self.performance_stats: Dict[str, PerformanceStats] = {}
    
    async def run_all_tests(self) -> Dict[str, ConfigurationResults]:
        """Execute all test configurations sequentially.
        
        Runs each combination of context size and reasoning mode as a separate
        test configuration. Configurations are executed one at a time to avoid
        interference between tests.
        
        Returns:
            Dictionary mapping configuration names to their results.
        """
        logger.info("Starting load test execution")
        
        # Start performance monitoring
        if self.performance_monitor:
            self.performance_monitor.start()
        
        # Get all test configurations
        test_configs = self.config.get_test_configurations()
        logger.info(f"Running {len(test_configs)} test configurations")
        
        results = {}
        
        try:
            # Execute each configuration sequentially
            for test_config in test_configs:
                logger.info(f"Starting configuration: {test_config.name}")
                
                try:
                    config_results = await self.run_single_configuration(
                        context_size=test_config.context_size,
                        reasoning_enabled=test_config.reasoning_enabled
                    )
                    results[test_config.name] = config_results
                    
                    logger.info(
                        f"Completed configuration: {test_config.name} "
                        f"({config_results.successful_requests}/{config_results.total_requests} successful)"
                    )
                except Exception as e:
                    logger.error(f"Failed to execute configuration {test_config.name}: {e}")
                    # Continue with remaining configurations
                    continue
            
            logger.info(f"Completed all test configurations ({len(results)}/{len(test_configs)} successful)")
        
        finally:
            # Stop performance monitoring and collect stats
            if self.performance_monitor:
                perf_stats = await self.performance_monitor.stop()
                self.performance_stats["overall"] = perf_stats
                
                # Log summary
                if perf_stats.cpu_warnings > 0:
                    logger.warning(
                        f"Client CPU exceeded {self.performance_monitor.cpu_threshold}% "
                        f"{perf_stats.cpu_warnings} times during testing. "
                        f"Results may be affected by client-side bottlenecks."
                    )
        
        return results
    
    async def run_single_configuration(
        self,
        context_size: int,
        reasoning_enabled: bool,
        progress=None,
        progress_task=None
    ) -> ConfigurationResults:
        """Execute one test configuration with specified concurrency.
        
        Uses asyncio.Semaphore to limit concurrent requests according to the
        configured concurrency level. Supports both request count and duration-based
        test termination.
        
        Args:
            context_size: Number of tokens in the input prompt
            reasoning_enabled: Whether to enable reasoning mode
            
        Returns:
            ConfigurationResults with aggregated metrics for this configuration.
            
        Raises:
            ValueError: If no successful requests to compute statistics from.
        """
        # Generate configuration name
        reasoning_str = "reasoning-on" if reasoning_enabled else "reasoning-off"
        config_name = f"{context_size}tokens-{reasoning_str}"
        
        logger.info(
            f"Configuration {config_name}: "
            f"concurrency={self.config.concurrency}, "
            f"requests_per_config={self.config.requests_per_config}, "
            f"duration_seconds={self.config.duration_seconds}"
        )
        
        # Generate prompt for this configuration
        prompt = self.prompt_generator.generate_prompt(
            target_tokens=context_size,
            seed=hash(config_name) % (2**31)  # Deterministic seed per config
        )
        
        actual_tokens = self.prompt_generator.count_tokens(prompt)
        logger.info(f"Generated prompt with {actual_tokens} tokens (target: {context_size})")
        
        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(self.config.concurrency)
        
        # Track test start time
        test_start_time = time.time()
        
        # Create aiohttp session for this configuration
        async with aiohttp.ClientSession() as session:
            request_executor = RequestExecutor(session, self.config)
            
            # Execute request batch
            await self._execute_request_batch(
                prompt=prompt,
                reasoning_enabled=reasoning_enabled,
                config_name=config_name,
                request_executor=request_executor,
                semaphore=semaphore,
                test_start_time=test_start_time,
                progress=progress,
                progress_task=progress_task
            )
        
        # Calculate total duration
        test_end_time = time.time()
        total_duration = test_end_time - test_start_time
        
        logger.info(f"Configuration {config_name} completed in {total_duration:.2f}s")
        
        # Get metrics for this configuration
        config_metrics = self.metrics_collector.get_metrics_for_config(config_name)
        
        # Compute and return results
        results = StatisticsCalculator.compute_configuration_results(
            config_name=config_name,
            context_size=context_size,
            reasoning_enabled=reasoning_enabled,
            metrics=config_metrics,
            total_duration=total_duration
        )
        
        # Log performance stats for this configuration
        if self.performance_monitor:
            current_stats = self.performance_monitor.get_current_stats()
            logger.info(
                f"Configuration {config_name} performance: "
                f"CPU {current_stats['avg_cpu_percent']:.1f}% avg, "
                f"{current_stats['max_cpu_percent']:.1f}% max, "
                f"Memory {current_stats['avg_memory_mb']:.1f}MB avg"
            )
        
        return results
    
    async def _execute_request_batch(
        self,
        prompt: str,
        reasoning_enabled: bool,
        config_name: str,
        request_executor: RequestExecutor,
        semaphore: asyncio.Semaphore,
        test_start_time: float,
        progress=None,
        progress_task=None
    ) -> None:
        """Execute a batch of requests with concurrency control.
        
        Manages concurrent async requests using a semaphore to limit concurrency.
        Supports both request count and duration-based termination:
        - If requests_per_config is set, stops after that many requests
        - If duration_seconds is set, stops generating new requests after duration
        - If both are set, stops when either limit is reached
        
        Args:
            prompt: The input prompt to send
            reasoning_enabled: Whether reasoning mode is enabled
            config_name: Name of the test configuration
            request_executor: RequestExecutor instance for making requests
            semaphore: asyncio.Semaphore for concurrency limiting
            test_start_time: Unix timestamp when the test started
        """
        tasks = []
        request_count = 0
        
        # Determine termination conditions
        max_requests = self.config.requests_per_config
        max_duration = self.config.duration_seconds
        
        async def execute_single_request(request_id: str) -> None:
            """Execute a single request with semaphore control."""
            async with semaphore:
                try:
                    metrics = await request_executor.execute_request(
                        prompt=prompt,
                        reasoning_enabled=reasoning_enabled,
                        request_id=request_id
                    )
                    # Update config_name to match our naming convention
                    metrics.config_name = config_name
                    self.metrics_collector.add_metric(metrics)
                    
                    # Update progress bar if provided
                    if progress and progress_task is not None:
                        progress.advance(progress_task)
                except Exception as e:
                    logger.error(f"Request {request_id} failed: {e}")
                    # Create failed metric
                    failed_metric = RequestMetrics(
                        request_id=request_id,
                        config_name=config_name,
                        start_time=time.time(),
                        time_to_first_token=0.0,
                        total_time=0.0,
                        input_tokens=0,
                        output_tokens=0,
                        success=False,
                        error_message=str(e),
                        http_status_code=None,
                        retry_count=0
                    )
                    self.metrics_collector.add_metric(failed_metric)
                    
                    # Update progress bar even on failure
                    if progress and progress_task is not None:
                        progress.advance(progress_task)
        
        # Generate and execute requests
        # For duration-based tests, we need to be more careful about task creation
        # to avoid creating too many tasks that will all wait on the semaphore
        while True:
            # Check request count limit
            if max_requests is not None and request_count >= max_requests:
                logger.info(f"Reached request limit: {max_requests}")
                break
            
            # Check duration limit before creating new task
            if max_duration is not None:
                elapsed = time.time() - test_start_time
                if elapsed >= max_duration:
                    logger.info(f"Reached duration limit: {max_duration}s")
                    break
            
            # Generate unique request ID
            request_id = str(uuid.uuid4())
            
            # Create and start task
            task = asyncio.create_task(execute_single_request(request_id))
            tasks.append(task)
            
            request_count += 1
            
            # For duration-based tests, limit how fast we create tasks
            # to avoid creating thousands of tasks that just wait
            if max_duration is not None:
                # Only keep a reasonable number of pending tasks
                # Wait if we have too many tasks queued up
                if len(tasks) >= self.config.concurrency * 2:
                    # Wait for some tasks to complete
                    done, pending = await asyncio.wait(
                        tasks,
                        return_when=asyncio.FIRST_COMPLETED
                    )
                    tasks = list(pending)
            else:
                # For request-count based, just yield occasionally
                if request_count % self.config.concurrency == 0:
                    await asyncio.sleep(0)
        
        # Wait for all tasks to complete
        logger.info(f"Waiting for {len(tasks)} requests to complete...")
        await asyncio.gather(*tasks, return_exceptions=True)
        logger.info(f"All {len(tasks)} requests completed")
