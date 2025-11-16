"""Error handling and retry logic for LLM Load Testing Tool."""

import asyncio
import logging
from typing import Any, Callable, Coroutine, Optional, Dict
from datetime import datetime

import aiohttp


# Configure logging
logger = logging.getLogger(__name__)


class ErrorHandler:
    """Handles errors and implements retry logic with exponential backoff.
    
    This class provides utilities for executing async operations with automatic
    retry on transient failures, distinguishing between retryable and non-retryable
    errors, and logging errors with contextual information.
    """
    
    @staticmethod
    def is_retryable_error(error: Exception) -> bool:
        """Determine if an error should trigger a retry.
        
        Retryable errors include:
        - HTTP 429 (Too Many Requests / Rate Limiting)
        - HTTP 503 (Service Unavailable)
        - Connection errors and timeouts
        
        Non-retryable errors include:
        - HTTP 400 (Bad Request)
        - HTTP 401 (Unauthorized)
        - HTTP 403 (Forbidden)
        - HTTP 404 (Not Found)
        - Other client errors (4xx)
        
        Args:
            error: The exception to evaluate
            
        Returns:
            True if the error is retryable, False otherwise
        """
        # Check for HTTP response errors
        if isinstance(error, aiohttp.ClientResponseError):
            # Retryable HTTP status codes
            retryable_statuses = {429, 503}
            return error.status in retryable_statuses
        
        # Connection errors are retryable
        if isinstance(error, (
            aiohttp.ClientConnectionError,
            aiohttp.ServerTimeoutError,
            asyncio.TimeoutError
        )):
            return True
        
        # All other errors are not retryable
        return False
    
    @staticmethod
    def log_error(
        error: Exception,
        context: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log error with contextual information.
        
        Logs errors with timestamp, error type, message, and any additional
        context provided (e.g., request ID, configuration name).
        
        Args:
            error: The exception to log
            context: Optional dictionary with additional context information
        """
        timestamp = datetime.now().isoformat()
        error_type = type(error).__name__
        error_message = str(error)
        
        # Build log message
        log_parts = [
            f"[{timestamp}]",
            f"Error: {error_type}",
            f"Message: {error_message}"
        ]
        
        # Add context if provided
        if context:
            for key, value in context.items():
                log_parts.append(f"{key}: {value}")
        
        log_message = " | ".join(log_parts)
        logger.error(log_message)
    
    @staticmethod
    def calculate_backoff_delay(attempt: int, backoff_base: float = 2.0) -> float:
        """Calculate exponential backoff delay for a given attempt.
        
        The backoff delay doubles with each retry:
        - Attempt 0: backoff_base seconds (default 2s)
        - Attempt 1: backoff_base * 2 seconds (default 4s)
        - Attempt 2: backoff_base * 4 seconds (default 8s)
        
        Args:
            attempt: The attempt number (0-indexed)
            backoff_base: Base delay in seconds for exponential backoff (default 2.0)
            
        Returns:
            The delay in seconds for this attempt
        """
        return backoff_base * (2 ** attempt)
    
    @staticmethod
    async def execute_with_retry(
        coro_func: Callable[[], Coroutine],
        max_retries: int = 3,
        backoff_base: float = 2.0,
        context: Optional[Dict[str, Any]] = None
    ) -> Any:
        """Execute coroutine with exponential backoff retry logic.
        
        Attempts to execute the provided coroutine function, retrying on retryable errors
        with exponential backoff. Non-retryable errors are raised immediately.
        
        Args:
            coro_func: A callable that returns a coroutine to execute
            max_retries: Maximum number of retry attempts (default 3)
            backoff_base: Base delay in seconds for exponential backoff (default 2.0)
            context: Optional context dictionary for error logging
            
        Returns:
            The result of the coroutine execution
            
        Raises:
            The last exception encountered if all retries are exhausted,
            or immediately if the error is not retryable
        """
        last_error = None
        
        for attempt in range(max_retries + 1):  # +1 for initial attempt
            try:
                # Execute the coroutine (create a new one each time)
                result = await coro_func()
                return result
            
            except Exception as error:
                last_error = error
                
                # Log the error with context
                log_context = context.copy() if context else {}
                log_context['attempt'] = attempt + 1
                log_context['max_retries'] = max_retries
                ErrorHandler.log_error(error, log_context)
                
                # Check if we should retry
                if attempt < max_retries and ErrorHandler.is_retryable_error(error):
                    # Calculate backoff delay
                    delay = ErrorHandler.calculate_backoff_delay(attempt, backoff_base)
                    
                    logger.info(
                        f"Retrying operation in {delay:.1f}s "
                        f"(attempt {attempt + 1}/{max_retries})..."
                    )
                    
                    # Wait before retrying
                    await asyncio.sleep(delay)
                else:
                    # Non-retryable error or max retries reached
                    raise error
        
        # This should never be reached, but raise the last error if it does
        if last_error:
            raise last_error

