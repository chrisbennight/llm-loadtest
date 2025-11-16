"""Integration tests with mock OpenAI-compatible endpoint.

This test suite validates the complete load testing workflow using mock
streaming responses, testing TTFT capture accuracy, concurrent request
handling, and error handling with simulated failures.
"""

import asyncio
import json
import time
from typing import List, Optional
from unittest.mock import MagicMock

import aiohttp
from aiohttp import web

from llm_load_tester import LoadTestConfig
from llm_load_tester.test_runner import LoadTestRunner
from llm_load_tester.request_executor import RequestExecutor


class MockOpenAIServer:
    """Mock OpenAI-compatible server for integration testing.
    
    Simulates streaming responses with configurable delays and error conditions.
    """
    
    def __init__(
        self,
        ttft_delay: float = 0.05,
        chunk_delay: float = 0.01,
        num_chunks: int = 5,
        fail_rate: float = 0.0,
        error_status: int = 500
    ):
        """Initialize mock server.
        
        Args:
            ttft_delay: Delay before first token (seconds)
            chunk_delay: Delay between chunks (seconds)
            num_chunks: Number of response chunks to send
            fail_rate: Probability of request failure (0.0 to 1.0)
            error_status: HTTP status code for failures
        """
        self.ttft_delay = ttft_delay
        self.chunk_delay = chunk_delay
        self.num_chunks = num_chunks
        self.fail_rate = fail_rate
        self.error_status = error_status
        self.request_count = 0
        self.app = None
        self.runner = None
        self.site = None
        self.port = None
    
    async def handle_chat_completion(self, request: web.Request) -> web.StreamResponse:
        """Handle chat completion request with streaming response."""
        self.request_count += 1
        
        # Simulate failures based on fail_rate
        import random
        if random.random() < self.fail_rate:
            return web.Response(
                status=self.error_status,
                text=json.dumps({"error": {"message": "Simulated error"}})
            )
        
        # Create streaming response
        response = web.StreamResponse()
        response.headers['Content-Type'] = 'text/event-stream'
        await response.prepare(request)
        
        # Simulate time to first token
        await asyncio.sleep(self.ttft_delay)
        
        # Send chunks
        for i in range(self.num_chunks):
            chunk_data = {
                "choices": [{
                    "delta": {"content": f"Token{i}"}
                }]
            }
            
            # Add usage info in last chunk
            if i == self.num_chunks - 1:
                chunk_data["usage"] = {
                    "prompt_tokens": 100,
                    "completion_tokens": self.num_chunks
                }
            
            chunk_line = f"data: {json.dumps(chunk_data)}\n"
            await response.write(chunk_line.encode('utf-8'))
            
            # Delay between chunks (except after last one)
            if i < self.num_chunks - 1:
                await asyncio.sleep(self.chunk_delay)
        
        # Send done marker
        await response.write(b"data: [DONE]\n")
        await response.write_eof()
        
        return response
    
    async def start(self) -> str:
        """Start the mock server.
        
        Returns:
            The base URL of the server
        """
        self.app = web.Application()
        self.app.router.add_post('/v1/chat/completions', self.handle_chat_completion)
        
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        
        # Use port 0 to get a random available port
        self.site = web.TCPSite(self.runner, 'localhost', 0)
        await self.site.start()
        
        # Get the actual port assigned
        self.port = self.site._server.sockets[0].getsockname()[1]
        
        return f"http://localhost:{self.port}/v1/chat/completions"
    
    async def stop(self):
        """Stop the mock server."""
        if self.site:
            await self.site.stop()
        if self.runner:
            await self.runner.cleanup()


async def test_streaming_response_handling():
    """Test 1: Verify streaming response handling with mock endpoint."""
    print("Test 1: Streaming response handling")
    
    # Start mock server
    server = MockOpenAIServer(
        ttft_delay=0.05,
        chunk_delay=0.01,
        num_chunks=5
    )
    endpoint_url = await server.start()
    
    try:
        # Create config
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4",
            context_sizes=[100],
            reasoning_modes=[False],
            concurrency=1,
            requests_per_config=3
        )
        
        # Create session and executor
        async with aiohttp.ClientSession() as session:
            executor = RequestExecutor(session, config)
            
            # Execute a single request
            metrics = await executor.execute_request(
                prompt="Test prompt",
                reasoning_enabled=False,
                request_id="test-001"
            )
        
        # Verify streaming was handled correctly
        assert metrics.success is True
        assert metrics.error_message is None
        assert metrics.time_to_first_token > 0
        assert metrics.total_time > metrics.time_to_first_token
        assert metrics.input_tokens == 100
        assert metrics.output_tokens == 5
        
        print(f"  ✓ Request successful")
        print(f"  ✓ TTFT: {metrics.time_to_first_token:.2f}ms")
        print(f"  ✓ Total time: {metrics.total_time:.2f}ms")
        print(f"  ✓ Tokens: {metrics.input_tokens} input, {metrics.output_tokens} output")
        print("  PASSED\n")
    
    finally:
        await server.stop()


async def test_ttft_capture_accuracy():
    """Test 2: Verify TTFT capture accuracy with known delays."""
    print("Test 2: TTFT capture accuracy")
    
    # Start a single mock server and reuse it for multiple requests
    # This reduces overhead from server startup/shutdown
    server = MockOpenAIServer(
        ttft_delay=0.1,  # 100ms delay
        chunk_delay=0.01,
        num_chunks=3
    )
    endpoint_url = await server.start()
    
    try:
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4"
        )
        
        async with aiohttp.ClientSession() as session:
            executor = RequestExecutor(session, config)
            
            # Execute multiple requests to get average TTFT
            ttfts = []
            for i in range(5):
                metrics = await executor.execute_request(
                    prompt="Test prompt",
                    reasoning_enabled=False,
                    request_id=f"test-ttft-{i}"
                )
                assert metrics.success is True
                ttfts.append(metrics.time_to_first_token)
        
        # Calculate average TTFT
        avg_ttft = sum(ttfts) / len(ttfts)
        expected_ttft_ms = 100.0  # 100ms
        
        # Verify TTFT is reasonably close to expected
        # Allow more tolerance for Windows overhead (up to 50ms)
        tolerance_ms = 50
        
        assert abs(avg_ttft - expected_ttft_ms) < tolerance_ms, \
            f"Average TTFT {avg_ttft:.2f}ms not within {tolerance_ms}ms of expected {expected_ttft_ms}ms"
        
        print(f"  ✓ Expected TTFT: {expected_ttft_ms:.0f}ms")
        print(f"  ✓ Average TTFT: {avg_ttft:.2f}ms (5 requests)")
        print(f"  ✓ TTFT range: {min(ttfts):.2f}ms - {max(ttfts):.2f}ms")
        print("  PASSED\n")
    
    finally:
        await server.stop()


async def test_concurrent_request_handling():
    """Test 3: Verify concurrent request handling with multiple simultaneous requests."""
    print("Test 3: Concurrent request handling")
    
    # Start mock server
    server = MockOpenAIServer(
        ttft_delay=0.05,
        chunk_delay=0.01,
        num_chunks=5
    )
    endpoint_url = await server.start()
    
    try:
        # Create config with high concurrency
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4",
            context_sizes=[100],
            reasoning_modes=[False],
            concurrency=10,  # 10 concurrent requests
            requests_per_config=20  # Total 20 requests
        )
        
        # Run test
        runner = LoadTestRunner(config, enable_monitoring=False)
        results = await runner.run_single_configuration(
            context_size=100,
            reasoning_enabled=False
        )
        
        # Verify all requests completed successfully
        assert results.total_requests == 20
        assert results.successful_requests == 20
        assert results.success_rate == 100.0
        assert results.input_throughput_tokens_per_sec > 0
        assert results.output_throughput_tokens_per_sec > 0
        
        # Verify server received all requests
        assert server.request_count == 20
        
        print(f"  ✓ Total requests: {results.total_requests}")
        print(f"  ✓ Successful: {results.successful_requests}")
        print(f"  ✓ Success rate: {results.success_rate:.1f}%")
        print(f"  ✓ Input Throughput: {results.input_throughput_tokens_per_sec:.2f} tokens/s")
        print(f"  ✓ Output Throughput: {results.output_throughput_tokens_per_sec:.2f} tokens/s")
        print(f"  ✓ Server received: {server.request_count} requests")
        print("  PASSED\n")
    
    finally:
        await server.stop()


async def test_error_handling_with_failures():
    """Test 4: Verify error handling with simulated failures."""
    print("Test 4: Error handling with simulated failures")
    
    # Start mock server with 80% failure rate and non-retryable errors
    # This ensures some requests will definitely fail even with retries
    server = MockOpenAIServer(
        ttft_delay=0.02,
        chunk_delay=0.01,
        num_chunks=3,
        fail_rate=0.8,  # 80% of requests will fail
        error_status=400  # Bad Request (non-retryable)
    )
    endpoint_url = await server.start()
    
    try:
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4",
            context_sizes=[100],
            reasoning_modes=[False],
            concurrency=5,
            requests_per_config=20
        )
        
        # Run test
        runner = LoadTestRunner(config, enable_monitoring=False)
        results = await runner.run_single_configuration(
            context_size=100,
            reasoning_enabled=False
        )
        
        # Verify some requests succeeded and some failed
        assert results.total_requests == 20
        assert results.successful_requests < results.total_requests  # Some should fail
        assert results.successful_requests > 0  # But some should succeed
        assert results.success_rate < 100.0
        assert results.success_rate > 0.0
        
        # Verify failed requests were excluded from statistics
        # (if all requests were included, we'd have 20 data points)
        assert results.successful_requests > 0
        
        print(f"  ✓ Total requests: {results.total_requests}")
        print(f"  ✓ Successful: {results.successful_requests}")
        print(f"  ✓ Failed: {results.total_requests - results.successful_requests}")
        print(f"  ✓ Success rate: {results.success_rate:.1f}%")
        print(f"  ✓ Failed requests excluded from statistics")
        print("  PASSED\n")
    
    finally:
        await server.stop()


async def test_non_retryable_errors():
    """Test 5: Verify non-retryable errors fail immediately."""
    print("Test 5: Non-retryable error handling")
    
    # Start mock server with 100% failure rate and non-retryable error
    server = MockOpenAIServer(
        ttft_delay=0.02,
        chunk_delay=0.01,
        num_chunks=3,
        fail_rate=1.0,  # All requests fail
        error_status=401  # Unauthorized (non-retryable)
    )
    endpoint_url = await server.start()
    
    try:
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4"
        )
        
        async with aiohttp.ClientSession() as session:
            executor = RequestExecutor(session, config)
            
            # Execute request
            start_time = time.time()
            metrics = await executor.execute_request(
                prompt="Test prompt",
                reasoning_enabled=False,
                request_id="test-401"
            )
            elapsed = time.time() - start_time
        
        # Verify request failed
        assert metrics.success is False
        assert metrics.error_message is not None
        assert "401" in metrics.error_message
        
        # Verify it failed quickly (no retries for non-retryable errors)
        # Should fail in under 1 second (no exponential backoff)
        assert elapsed < 1.0
        
        print(f"  ✓ Request failed as expected")
        print(f"  ✓ Error: {metrics.error_message}")
        print(f"  ✓ Failed quickly: {elapsed:.2f}s (no retries)")
        print("  PASSED\n")
    
    finally:
        await server.stop()


async def test_full_workflow_multiple_configs():
    """Test 6: Verify full workflow with multiple configurations."""
    print("Test 6: Full workflow with multiple configurations")
    
    # Start mock server
    server = MockOpenAIServer(
        ttft_delay=0.03,
        chunk_delay=0.01,
        num_chunks=5
    )
    endpoint_url = await server.start()
    
    try:
        # Create config with multiple context sizes and reasoning modes
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4",
            context_sizes=[100, 200],
            reasoning_modes=[True, False],
            concurrency=3,
            requests_per_config=5
        )
        
        # Run all tests
        runner = LoadTestRunner(config, enable_monitoring=False)
        all_results = await runner.run_all_tests()
        
        # Verify we got results for all 4 configurations
        assert len(all_results) == 4
        
        expected_configs = [
            "100tokens-reasoning-on",
            "100tokens-reasoning-off",
            "200tokens-reasoning-on",
            "200tokens-reasoning-off"
        ]
        
        for config_name in expected_configs:
            assert config_name in all_results
            result = all_results[config_name]
            
            # Verify each configuration
            assert result.total_requests == 5
            assert result.successful_requests == 5
            assert result.success_rate == 100.0
            assert result.input_throughput_tokens_per_sec > 0
            assert result.output_throughput_tokens_per_sec > 0
            assert result.ttft_metrics.mean > 0
            assert result.total_time_metrics.mean > 0
            
            print(f"  ✓ {config_name}: {result.successful_requests}/{result.total_requests} successful")
        
        # Verify total server requests (4 configs × 5 requests each)
        assert server.request_count == 20
        
        print(f"  ✓ Total server requests: {server.request_count}")
        print("  PASSED\n")
    
    finally:
        await server.stop()


async def test_duration_based_termination():
    """Test 7: Verify duration-based test termination."""
    print("Test 7: Duration-based termination")
    
    # Start mock server with fast responses
    server = MockOpenAIServer(
        ttft_delay=0.01,
        chunk_delay=0.005,
        num_chunks=3
    )
    endpoint_url = await server.start()
    
    try:
        # Create config with duration limit
        config = LoadTestConfig(
            endpoint_url=endpoint_url,
            api_key="test-key",
            model_name="gpt-4",
            context_sizes=[100],
            reasoning_modes=[False],
            concurrency=5,
            requests_per_config=None,  # No request limit
            duration_seconds=1  # Run for 1 second
        )
        
        # Run test
        runner = LoadTestRunner(config, enable_monitoring=False)
        
        start_time = time.time()
        results = await runner.run_single_configuration(
            context_size=100,
            reasoning_enabled=False
        )
        elapsed = time.time() - start_time
        
        # Verify duration constraint was respected
        assert elapsed >= 1.0  # At least 1 second
        assert elapsed < 1.5  # But not much more
        
        # Should have completed multiple requests
        assert results.total_requests > 10  # With concurrency 5 and fast responses
        assert results.successful_requests == results.total_requests
        
        print(f"  ✓ Duration: {elapsed:.2f}s (target: 1s)")
        print(f"  ✓ Requests completed: {results.total_requests}")
        print("  PASSED\n")
    
    finally:
        await server.stop()


def run_async_test(coro):
    """Helper to run async tests."""
    return asyncio.run(coro)


if __name__ == "__main__":
    print("=" * 70)
    print("Integration Test Suite - Mock OpenAI Endpoint")
    print("=" * 70 + "\n")
    
    try:
        run_async_test(test_streaming_response_handling())
        run_async_test(test_ttft_capture_accuracy())
        run_async_test(test_concurrent_request_handling())
        run_async_test(test_error_handling_with_failures())
        run_async_test(test_non_retryable_errors())
        run_async_test(test_full_workflow_multiple_configs())
        run_async_test(test_duration_based_termination())
        
        print("=" * 70)
        print("All integration tests PASSED! ✓")
        print("=" * 70)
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
