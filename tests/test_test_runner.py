"""Tests for TestRunner with mock components."""

import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from llm_load_tester import LoadTestConfig
from llm_load_tester.test_runner import LoadTestRunner
from llm_load_tester.models import RequestMetrics


async def test_run_single_configuration():
    """Test running a single configuration with mock executor."""
    print("Test 1: Run single configuration")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4",
        context_sizes=[1000],
        reasoning_modes=[False],
        concurrency=2,
        requests_per_config=5
    )
    
    runner = LoadTestRunner(config, enable_monitoring=False)
    
    # Mock the request executor to return successful metrics
    async def mock_execute_request(prompt, reasoning_enabled, request_id):
        await asyncio.sleep(0.05)  # Simulate network delay
        return RequestMetrics(
            request_id=request_id,
            config_name="1000tokens-reasoning-off",
            start_time=time.time(),
            time_to_first_token=50.0,
            total_time=100.0,
            input_tokens=250,
            output_tokens=50,
            success=True,
            error_message=None
        )
    
    # Patch the RequestExecutor
    with patch('llm_load_tester.test_runner.RequestExecutor') as MockExecutor:
        mock_executor_instance = MagicMock()
        mock_executor_instance.execute_request = mock_execute_request
        MockExecutor.return_value = mock_executor_instance
        
        # Run the configuration
        results = await runner.run_single_configuration(
            context_size=1000,
            reasoning_enabled=False
        )
    
    # Verify results
    assert results.config_name == "1000tokens-reasoning-off"
    assert results.context_size == 1000
    assert results.reasoning_enabled is False
    assert results.total_requests == 5
    assert results.successful_requests == 5
    assert results.success_rate == 100.0
    assert results.input_throughput_tokens_per_sec > 0
    assert results.output_throughput_tokens_per_sec > 0
    assert results.ttft_metrics.mean > 0
    assert results.total_time_metrics.mean > 0
    
    print(f"  Config: {results.config_name}")
    print(f"  Total requests: {results.total_requests}")
    print(f"  Successful: {results.successful_requests}")
    print(f"  Success rate: {results.success_rate:.1f}%")
    print(f"  Input Throughput: {results.input_throughput_tokens_per_sec:.2f} tokens/s")
    print(f"  Output Throughput: {results.output_throughput_tokens_per_sec:.2f} tokens/s")
    print(f"  TTFT mean: {results.ttft_metrics.mean:.2f}ms")
    print("  ✓ PASSED\n")


async def test_run_all_tests():
    """Test running all test configurations."""
    print("Test 2: Run all test configurations")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4",
        context_sizes=[1000, 2000],
        reasoning_modes=[True, False],
        concurrency=2,
        requests_per_config=3
    )
    
    runner = LoadTestRunner(config, enable_monitoring=False)
    
    # Mock the request executor
    async def mock_execute_request(prompt, reasoning_enabled, request_id):
        await asyncio.sleep(0.05)
        return RequestMetrics(
            request_id=request_id,
            config_name="test-config",
            start_time=time.time(),
            time_to_first_token=50.0,
            total_time=100.0,
            input_tokens=250,
            output_tokens=50,
            success=True,
            error_message=None
        )
    
    with patch('llm_load_tester.test_runner.RequestExecutor') as MockExecutor:
        mock_executor_instance = MagicMock()
        mock_executor_instance.execute_request = mock_execute_request
        MockExecutor.return_value = mock_executor_instance
        
        # Run all tests
        all_results = await runner.run_all_tests()
    
    # Verify we got results for all 4 configurations (2 sizes × 2 modes)
    assert len(all_results) == 4
    
    expected_configs = [
        "1000tokens-reasoning-on",
        "1000tokens-reasoning-off",
        "2000tokens-reasoning-on",
        "2000tokens-reasoning-off"
    ]
    
    for config_name in expected_configs:
        assert config_name in all_results
        result = all_results[config_name]
        assert result.total_requests == 3
        assert result.successful_requests == 3
    
    print(f"  Total configurations: {len(all_results)}")
    for config_name, result in all_results.items():
        print(f"    {config_name}: {result.successful_requests}/{result.total_requests} successful")
    print("  ✓ PASSED\n")


async def test_duration_based_termination():
    """Test that duration-based termination works correctly."""
    print("Test 3: Duration-based termination")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4",
        context_sizes=[1000],
        reasoning_modes=[False],
        concurrency=2,  # Low concurrency for faster test
        requests_per_config=None,  # No request limit
        duration_seconds=1  # Run for 1 second
    )
    
    runner = LoadTestRunner(config, enable_monitoring=False)
    
    # Mock requests with moderate speed
    async def mock_execute_request(prompt, reasoning_enabled, request_id):
        await asyncio.sleep(0.1)  # 100ms per request
        return RequestMetrics(
            request_id=request_id,
            config_name="1000tokens-reasoning-off",
            start_time=time.time(),
            time_to_first_token=50.0,
            total_time=100.0,
            input_tokens=250,
            output_tokens=50,
            success=True,
            error_message=None
        )
    
    with patch('llm_load_tester.test_runner.RequestExecutor') as MockExecutor:
        mock_executor_instance = MagicMock()
        mock_executor_instance.execute_request = mock_execute_request
        MockExecutor.return_value = mock_executor_instance
        
        start_time = time.time()
        results = await runner.run_single_configuration(
            context_size=1000,
            reasoning_enabled=False
        )
        elapsed = time.time() - start_time
    
    # Verify duration constraint was respected (allow some overhead)
    assert elapsed >= 1.0
    assert elapsed < 1.5  # Should stop soon after 1 second
    
    # Should have made multiple requests in 1 second (at least 10 with concurrency 2)
    assert results.total_requests >= 10
    
    print(f"  Duration: {elapsed:.2f}s (target: 1s)")
    print(f"  Requests completed: {results.total_requests}")
    print("  ✓ PASSED\n")


async def test_request_count_termination():
    """Test that request count termination works correctly."""
    print("Test 4: Request count termination")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4",
        context_sizes=[1000],
        reasoning_modes=[False],
        concurrency=3,
        requests_per_config=10,
        duration_seconds=None
    )
    
    runner = LoadTestRunner(config, enable_monitoring=False)
    
    # Mock requests
    async def mock_execute_request(prompt, reasoning_enabled, request_id):
        await asyncio.sleep(0.05)
        return RequestMetrics(
            request_id=request_id,
            config_name="1000tokens-reasoning-off",
            start_time=time.time(),
            time_to_first_token=25.0,
            total_time=50.0,
            input_tokens=250,
            output_tokens=50,
            success=True,
            error_message=None
        )
    
    with patch('llm_load_tester.test_runner.RequestExecutor') as MockExecutor:
        mock_executor_instance = MagicMock()
        mock_executor_instance.execute_request = mock_execute_request
        MockExecutor.return_value = mock_executor_instance
        
        results = await runner.run_single_configuration(
            context_size=1000,
            reasoning_enabled=False
        )
    
    # Verify exactly 10 requests were made
    assert results.total_requests == 10
    assert results.successful_requests == 10
    
    print(f"  Requests completed: {results.total_requests} (target: 10)")
    print("  ✓ PASSED\n")


async def test_concurrency_control():
    """Test that concurrency is properly limited."""
    print("Test 5: Concurrency control")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4",
        context_sizes=[1000],
        reasoning_modes=[False],
        concurrency=2,  # Limit to 2 concurrent requests
        requests_per_config=6
    )
    
    runner = LoadTestRunner(config, enable_monitoring=False)
    
    # Track concurrent requests
    concurrent_count = 0
    max_concurrent = 0
    lock = asyncio.Lock()
    
    async def mock_execute_request(prompt, reasoning_enabled, request_id):
        nonlocal concurrent_count, max_concurrent
        
        async with lock:
            concurrent_count += 1
            max_concurrent = max(max_concurrent, concurrent_count)
        
        await asyncio.sleep(0.1)  # Simulate work
        
        async with lock:
            concurrent_count -= 1
        
        return RequestMetrics(
            request_id=request_id,
            config_name="1000tokens-reasoning-off",
            start_time=time.time(),
            time_to_first_token=25.0,
            total_time=100.0,
            input_tokens=250,
            output_tokens=50,
            success=True,
            error_message=None
        )
    
    with patch('llm_load_tester.test_runner.RequestExecutor') as MockExecutor:
        mock_executor_instance = MagicMock()
        mock_executor_instance.execute_request = mock_execute_request
        MockExecutor.return_value = mock_executor_instance
        
        results = await runner.run_single_configuration(
            context_size=1000,
            reasoning_enabled=False
        )
    
    # Verify concurrency was limited
    assert max_concurrent <= 2
    assert results.total_requests == 6
    
    print(f"  Max concurrent requests: {max_concurrent} (limit: 2)")
    print(f"  Total requests: {results.total_requests}")
    print("  ✓ PASSED\n")


def run_async_test(coro):
    """Helper to run async tests."""
    return asyncio.run(coro)


if __name__ == "__main__":
    print("=" * 60)
    print("TestRunner Test Suite")
    print("=" * 60 + "\n")
    
    try:
        run_async_test(test_run_single_configuration())
        run_async_test(test_run_all_tests())
        run_async_test(test_duration_based_termination())
        run_async_test(test_request_count_termination())
        run_async_test(test_concurrency_control())
        
        print("=" * 60)
        print("All tests PASSED! ✓")
        print("=" * 60)
    except AssertionError as e:
        print(f"\n✗ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
    except Exception as e:
        print(f"\n✗ UNEXPECTED ERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
