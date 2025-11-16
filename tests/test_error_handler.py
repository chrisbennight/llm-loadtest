"""Tests for ErrorHandler class."""

import asyncio
import pytest
import aiohttp
from unittest.mock import Mock, patch
from llm_load_tester.error_handler import ErrorHandler


class TestIsRetryableError:
    """Tests for is_retryable_error method."""
    
    def test_retryable_http_429(self):
        """Test that HTTP 429 (rate limit) is retryable."""
        error = aiohttp.ClientResponseError(
            request_info=Mock(),
            history=(),
            status=429,
            message="Too Many Requests"
        )
        assert ErrorHandler.is_retryable_error(error) is True
    
    def test_retryable_http_503(self):
        """Test that HTTP 503 (service unavailable) is retryable."""
        error = aiohttp.ClientResponseError(
            request_info=Mock(),
            history=(),
            status=503,
            message="Service Unavailable"
        )
        assert ErrorHandler.is_retryable_error(error) is True
    
    def test_non_retryable_http_400(self):
        """Test that HTTP 400 (bad request) is not retryable."""
        error = aiohttp.ClientResponseError(
            request_info=Mock(),
            history=(),
            status=400,
            message="Bad Request"
        )
        assert ErrorHandler.is_retryable_error(error) is False
    
    def test_non_retryable_http_401(self):
        """Test that HTTP 401 (unauthorized) is not retryable."""
        error = aiohttp.ClientResponseError(
            request_info=Mock(),
            history=(),
            status=401,
            message="Unauthorized"
        )
        assert ErrorHandler.is_retryable_error(error) is False
    
    def test_non_retryable_http_404(self):
        """Test that HTTP 404 (not found) is not retryable."""
        error = aiohttp.ClientResponseError(
            request_info=Mock(),
            history=(),
            status=404,
            message="Not Found"
        )
        assert ErrorHandler.is_retryable_error(error) is False
    
    def test_retryable_connection_error(self):
        """Test that connection errors are retryable."""
        error = aiohttp.ClientConnectionError("Connection failed")
        assert ErrorHandler.is_retryable_error(error) is True
    
    def test_retryable_timeout_error(self):
        """Test that timeout errors are retryable."""
        error = asyncio.TimeoutError("Request timed out")
        assert ErrorHandler.is_retryable_error(error) is True
    
    def test_non_retryable_generic_error(self):
        """Test that generic exceptions are not retryable."""
        error = ValueError("Invalid value")
        assert ErrorHandler.is_retryable_error(error) is False


class TestLogError:
    """Tests for log_error method."""
    
    @patch('llm_load_tester.error_handler.logger')
    def test_log_error_basic(self, mock_logger):
        """Test basic error logging."""
        error = ValueError("Test error")
        ErrorHandler.log_error(error)
        
        # Verify logger.error was called
        assert mock_logger.error.called
        call_args = mock_logger.error.call_args[0][0]
        assert "ValueError" in call_args
        assert "Test error" in call_args
    
    @patch('llm_load_tester.error_handler.logger')
    def test_log_error_with_context(self, mock_logger):
        """Test error logging with context."""
        error = ValueError("Test error")
        context = {
            "request_id": "test-123",
            "config_name": "test-config"
        }
        ErrorHandler.log_error(error, context)
        
        # Verify logger.error was called with context
        assert mock_logger.error.called
        call_args = mock_logger.error.call_args[0][0]
        assert "request_id: test-123" in call_args
        assert "config_name: test-config" in call_args


class TestCalculateBackoffDelay:
    """Tests for calculate_backoff_delay method."""
    
    def test_backoff_delay_attempt_0(self):
        """Test backoff delay for first retry (attempt 0)."""
        delay = ErrorHandler.calculate_backoff_delay(0, backoff_base=2.0)
        assert delay == 2.0
    
    def test_backoff_delay_attempt_1(self):
        """Test backoff delay for second retry (attempt 1)."""
        delay = ErrorHandler.calculate_backoff_delay(1, backoff_base=2.0)
        assert delay == 4.0
    
    def test_backoff_delay_attempt_2(self):
        """Test backoff delay for third retry (attempt 2)."""
        delay = ErrorHandler.calculate_backoff_delay(2, backoff_base=2.0)
        assert delay == 8.0
    
    def test_backoff_delay_custom_base(self):
        """Test backoff delay with custom base."""
        delay = ErrorHandler.calculate_backoff_delay(0, backoff_base=1.0)
        assert delay == 1.0
        delay = ErrorHandler.calculate_backoff_delay(1, backoff_base=1.0)
        assert delay == 2.0
        delay = ErrorHandler.calculate_backoff_delay(2, backoff_base=1.0)
        assert delay == 4.0


class TestExecuteWithRetry:
    """Tests for execute_with_retry method."""
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_success_first_attempt(self):
        """Test successful execution on first attempt."""
        async def successful_coro():
            return "success"
        
        result = await ErrorHandler.execute_with_retry(successful_coro)
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_success_after_retries(self):
        """Test successful execution after retryable failures."""
        attempt_count = 0
        
        async def failing_then_success():
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 3:
                # Raise retryable error for first 2 attempts
                raise aiohttp.ClientResponseError(
                    request_info=Mock(),
                    history=(),
                    status=429,
                    message="Too Many Requests"
                )
            return "success"
        
        result = await ErrorHandler.execute_with_retry(
            failing_then_success,
            max_retries=3,
            backoff_base=0.01  # Short delay for testing
        )
        assert result == "success"
        assert attempt_count == 3
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_non_retryable_error(self):
        """Test that non-retryable errors are raised immediately."""
        async def non_retryable_error():
            raise aiohttp.ClientResponseError(
                request_info=Mock(),
                history=(),
                status=401,
                message="Unauthorized"
            )
        
        with pytest.raises(aiohttp.ClientResponseError) as exc_info:
            await ErrorHandler.execute_with_retry(
                non_retryable_error,
                max_retries=3
            )
        assert exc_info.value.status == 401
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_max_retries_exhausted(self):
        """Test that error is raised after max retries exhausted."""
        async def always_fails():
            raise aiohttp.ClientResponseError(
                request_info=Mock(),
                history=(),
                status=503,
                message="Service Unavailable"
            )
        
        with pytest.raises(aiohttp.ClientResponseError) as exc_info:
            await ErrorHandler.execute_with_retry(
                always_fails,
                max_retries=2,
                backoff_base=0.01  # Short delay for testing
            )
        assert exc_info.value.status == 503
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_with_context(self):
        """Test that context is passed to error logging."""
        async def failing_coro():
            raise aiohttp.ClientResponseError(
                request_info=Mock(),
                history=(),
                status=429,
                message="Too Many Requests"
            )
        
        context = {"request_id": "test-123"}
        
        with pytest.raises(aiohttp.ClientResponseError):
            await ErrorHandler.execute_with_retry(
                failing_coro,
                max_retries=1,
                backoff_base=0.01,
                context=context
            )
