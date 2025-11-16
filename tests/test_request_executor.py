"""Tests for RequestExecutor with mock responses."""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch
import aiohttp
from llm_load_tester import RequestExecutor, LoadTestConfig


def test_build_request_payload():
    """Test request payload construction."""
    print("Test 1: Build request payload")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4"
    )
    
    # Create a mock session (won't be used for this test)
    session = MagicMock()
    executor = RequestExecutor(session, config)
    
    # Test with reasoning disabled
    payload = executor._build_request_payload("Test prompt", reasoning_enabled=False)
    assert payload["model"] == "gpt-4"
    assert payload["messages"][0]["role"] == "user"
    assert payload["messages"][0]["content"] == "Test prompt"
    assert payload["stream"] is True
    assert "reasoning" not in payload
    print("  ✓ Payload without reasoning: PASSED")
    
    # Test with reasoning enabled
    payload = executor._build_request_payload("Test prompt", reasoning_enabled=True)
    assert payload["reasoning"] is True
    print("  ✓ Payload with reasoning: PASSED\n")


async def test_execute_request_success():
    """Test successful request execution with mock streaming response."""
    print("Test 2: Execute request with mock streaming response")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4"
    )
    
    # Create mock streaming response
    mock_chunks = [
        b'data: {"choices":[{"delta":{"content":"Hello"}}]}\n',
        b'data: {"choices":[{"delta":{"content":" world"}}]}\n',
        b'data: {"choices":[{"delta":{"content":"!"}}],"usage":{"prompt_tokens":10,"completion_tokens":3}}\n',
        b'data: [DONE]\n'
    ]
    
    # Create async iterator for mock response
    class MockContent:
        def __init__(self, chunks):
            self.chunks = chunks
            self.index = 0
        
        def __aiter__(self):
            return self
        
        async def __anext__(self):
            if self.index >= len(self.chunks):
                raise StopAsyncIteration
            chunk = self.chunks[self.index]
            self.index += 1
            return chunk
    
    # Create mock response
    class MockResponse:
        def __init__(self, chunks):
            self.status = 200
            self.content = MockContent(chunks)
        
        def raise_for_status(self):
            pass
        
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
    
    # Create mock session
    class MockSession:
        def __init__(self, response):
            self.response = response
        
        def post(self, url, **kwargs):
            return self.response
    
    mock_response = MockResponse(mock_chunks)
    mock_session = MockSession(mock_response)
    
    # Execute request
    executor = RequestExecutor(mock_session, config)
    metrics = await executor.execute_request(
        prompt="Test prompt",
        reasoning_enabled=False,
        request_id="test-001"
    )
    
    # Verify metrics
    assert metrics.request_id == "test-001"
    assert metrics.success is True
    assert metrics.error_message is None
    assert metrics.time_to_first_token > 0
    assert metrics.total_time > 0
    assert metrics.total_time >= metrics.time_to_first_token
    assert metrics.input_tokens == 10
    assert metrics.output_tokens == 3
    
    print(f"  Request ID: {metrics.request_id}")
    print(f"  Success: {metrics.success}")
    print(f"  TTFT: {metrics.time_to_first_token:.2f}ms")
    print(f"  Total time: {metrics.total_time:.2f}ms")
    print(f"  Input tokens: {metrics.input_tokens}")
    print(f"  Output tokens: {metrics.output_tokens}")
    print("  ✓ PASSED\n")


async def test_execute_request_http_error():
    """Test request execution with HTTP error."""
    print("Test 3: Execute request with HTTP error")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4"
    )
    
    # Create mock response that raises HTTP error
    class MockResponse:
        def __init__(self):
            self.status = 429
        
        def raise_for_status(self):
            raise aiohttp.ClientResponseError(
                request_info=MagicMock(),
                history=(),
                status=429,
                message="Too Many Requests"
            )
        
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
    
    # Create mock session
    class MockSession:
        def __init__(self, response):
            self.response = response
        
        def post(self, url, **kwargs):
            return self.response
    
    mock_response = MockResponse()
    mock_session = MockSession(mock_response)
    
    # Execute request
    executor = RequestExecutor(mock_session, config)
    metrics = await executor.execute_request(
        prompt="Test prompt",
        reasoning_enabled=False,
        request_id="test-002"
    )
    
    # Verify error handling
    assert metrics.request_id == "test-002"
    assert metrics.success is False
    assert metrics.error_message is not None
    assert "429" in metrics.error_message
    assert metrics.total_time > 0
    
    print(f"  Request ID: {metrics.request_id}")
    print(f"  Success: {metrics.success}")
    print(f"  Error: {metrics.error_message}")
    print(f"  Total time: {metrics.total_time:.2f}ms")
    print("  ✓ PASSED\n")


async def test_execute_request_generates_id():
    """Test that request ID is auto-generated if not provided."""
    print("Test 4: Auto-generate request ID")
    
    config = LoadTestConfig(
        endpoint_url="https://api.example.com/v1/chat/completions",
        api_key="test-key",
        model_name="gpt-4"
    )
    
    # Create mock streaming response
    mock_chunks = [
        b'data: {"choices":[{"delta":{"content":"Test"}}]}\n',
        b'data: [DONE]\n'
    ]
    
    class MockContent:
        def __init__(self, chunks):
            self.chunks = chunks
            self.index = 0
        
        def __aiter__(self):
            return self
        
        async def __anext__(self):
            if self.index >= len(self.chunks):
                raise StopAsyncIteration
            chunk = self.chunks[self.index]
            self.index += 1
            return chunk
    
    class MockResponse:
        def __init__(self, chunks):
            self.status = 200
            self.content = MockContent(chunks)
        
        def raise_for_status(self):
            pass
        
        async def __aenter__(self):
            return self
        
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass
    
    class MockSession:
        def __init__(self, response):
            self.response = response
        
        def post(self, url, **kwargs):
            return self.response
    
    mock_response = MockResponse(mock_chunks)
    mock_session = MockSession(mock_response)
    
    # Execute request without providing request_id
    executor = RequestExecutor(mock_session, config)
    metrics = await executor.execute_request(
        prompt="Test prompt",
        reasoning_enabled=False
    )
    
    # Verify ID was generated
    assert metrics.request_id is not None
    assert len(metrics.request_id) > 0
    print(f"  Generated request ID: {metrics.request_id}")
    print("  ✓ PASSED\n")


def run_async_test(coro):
    """Helper to run async tests."""
    return asyncio.run(coro)


if __name__ == "__main__":
    print("=" * 60)
    print("RequestExecutor Test Suite")
    print("=" * 60 + "\n")
    
    try:
        test_build_request_payload()
        run_async_test(test_execute_request_success())
        run_async_test(test_execute_request_http_error())
        run_async_test(test_execute_request_generates_id())
        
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
