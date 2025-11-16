"""Request executor for LLM Load Testing Tool with streaming support."""

import time
import uuid
from typing import Optional

import aiohttp

from llm_load_tester.config import LoadTestConfig
from llm_load_tester.models import RequestMetrics
from llm_load_tester.error_handler import ErrorHandler


class RequestExecutor:
    """Executes individual async requests and captures timing metrics.
    
    This class handles streaming requests to OpenAI-compatible endpoints,
    capturing precise timing metrics including time to first token (TTFT)
    and total request time.
    
    Attributes:
        session: aiohttp ClientSession for making HTTP requests
        config: Load test configuration containing endpoint details
    """
    
    def __init__(self, session: aiohttp.ClientSession, config: LoadTestConfig):
        """Initialize the request executor.
        
        Args:
            session: aiohttp ClientSession for making requests
            config: LoadTestConfig with endpoint and authentication details
        """
        self.session = session
        self.config = config
    
    def _build_request_payload(self, prompt: str, reasoning_enabled: bool) -> dict:
        """Build OpenAI-compatible request payload.
        
        Creates a request body following the OpenAI chat completions API format.
        When reasoning is enabled, includes the appropriate parameter.
        
        Args:
            prompt: The input prompt text
            reasoning_enabled: Whether to enable reasoning mode
            
        Returns:
            Dictionary containing the request payload
        """
        payload = {
            "model": self.config.model_name,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": True,  # Enable streaming for TTFT measurement
        }
        
        # Add reasoning parameter if enabled (OpenRouter format)
        if reasoning_enabled:
            payload["extra_body"] = {
                "reasoning": {
                    "enabled": True
                }
            }
        
        return payload
    
    async def execute_request(
        self,
        prompt: str,
        reasoning_enabled: bool,
        request_id: Optional[str] = None
    ) -> RequestMetrics:
        """Execute a single streaming request to the LLM endpoint.
        
        Captures timing metrics with millisecond precision:
        - Start time: When the request begins
        - Time to first token (TTFT): When the first response chunk arrives
        - Total time: When the complete response is received
        
        Also extracts token counts from the response metadata.
        Uses ErrorHandler for automatic retry on transient failures.
        
        Args:
            prompt: The input prompt text
            reasoning_enabled: Whether reasoning mode is enabled
            request_id: Optional unique identifier (generated if not provided)
            
        Returns:
            RequestMetrics object containing all captured metrics
        """
        if request_id is None:
            request_id = str(uuid.uuid4())
        
        reasoning_str = "reasoning-on" if reasoning_enabled else "reasoning-off"
        config_name = f"streaming-{reasoning_str}"
        
        # Initialize metrics with default values
        start_time = time.time()
        
        # Context for error logging
        error_context = {
            "request_id": request_id,
            "config_name": config_name,
            "reasoning_enabled": reasoning_enabled
        }
        
        # Retry logic with exponential backoff
        max_retries = 3
        backoff_base = 2.0
        last_error = None
        
        for attempt in range(max_retries + 1):  # +1 for initial attempt
            try:
                # Execute the request
                result = await self._execute_single_request(
                    prompt, reasoning_enabled, request_id, config_name
                )
                return result
            
            except Exception as error:
                last_error = error
                
                # Log the error with context
                attempt_context = error_context.copy()
                attempt_context['attempt'] = attempt + 1
                attempt_context['max_retries'] = max_retries
                ErrorHandler.log_error(error, attempt_context)
                
                # Check if we should retry
                if attempt < max_retries and ErrorHandler.is_retryable_error(error):
                    # Calculate backoff delay with exponential increase
                    delay = backoff_base * (2 ** attempt)
                    
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.info(
                        f"Retrying request {request_id} in {delay:.1f}s "
                        f"(attempt {attempt + 1}/{max_retries})..."
                    )
                    
                    # Wait before retrying
                    import asyncio
                    await asyncio.sleep(delay)
                else:
                    # Non-retryable error or max retries reached
                    # Calculate total time including all retry attempts
                    end_time = time.time()
                    total_time = (end_time - start_time) * 1000  # Convert to ms
                    
                    # Return failed metrics
                    return RequestMetrics(
                        request_id=request_id,
                        config_name=config_name,
                        start_time=start_time,
                        time_to_first_token=0.0,
                        total_time=total_time,
                        input_tokens=0,
                        output_tokens=0,
                        success=False,
                        error_message=f"{type(error).__name__}: {str(error)}"
                    )
        
        # This should never be reached, but just in case
        end_time = time.time()
        total_time = (end_time - start_time) * 1000  # Convert to ms
        
        return RequestMetrics(
            request_id=request_id,
            config_name=config_name,
            start_time=start_time,
            time_to_first_token=0.0,
            total_time=total_time,
            input_tokens=0,
            output_tokens=0,
            success=False,
            error_message=f"{type(last_error).__name__}: {str(last_error)}" if last_error else "Unknown error"
        )
    
    async def _execute_single_request(
        self,
        prompt: str,
        reasoning_enabled: bool,
        request_id: str,
        config_name: str
    ) -> RequestMetrics:
        """Execute a single request attempt without retry logic.
        
        This is the internal method that performs the actual request.
        It's wrapped by execute_request which adds retry logic.
        
        Args:
            prompt: The input prompt text
            reasoning_enabled: Whether reasoning mode is enabled
            request_id: Unique identifier for the request
            config_name: Name of the test configuration
            
        Returns:
            RequestMetrics object containing all captured metrics
            
        Raises:
            Various exceptions that may be retryable by ErrorHandler
        """
        start_time = time.time()
        time_to_first_token = 0.0
        total_time = 0.0
        input_tokens = 0
        output_tokens = 0
        success = False
        error_message = None
        
        # Build request payload
        payload = self._build_request_payload(prompt, reasoning_enabled)
        
        # Prepare headers
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json"
        }
        
        # Debug: Print request details if enabled
        if self.config.debug_requests:
            import json as json_module
            from rich.console import Console
            console = Console()
            console.print(f"\n[bold cyan]═══ Request {request_id} ═══[/bold cyan]")
            console.print(f"[yellow]URL:[/yellow] {self.config.endpoint_url}")
            console.print(f"[yellow]Model:[/yellow] {self.config.model_name}")
            console.print(f"[yellow]Reasoning:[/yellow] {reasoning_enabled}")
            console.print(f"[yellow]Payload:[/yellow]")
            # Mask API key in headers for security
            debug_headers = headers.copy()
            if "Authorization" in debug_headers:
                debug_headers["Authorization"] = "Bearer ***MASKED***"
            console.print(json_module.dumps(payload, indent=2))
        
        # Record precise start time
        request_start = time.perf_counter()
        
        # Make the streaming request
        http_status_code = None
        async with self.session.post(
            self.config.endpoint_url,
            json=payload,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        ) as response:
            # Capture HTTP status code
            http_status_code = response.status
            
            # Only accept HTTP 200 responses as successful
            # Any other status code (including 201, 202, 3xx, 4xx, 5xx) is treated as failure
            if response.status != 200:
                error_body = await response.text()
                error_msg = f"HTTP {response.status}: {error_body}"
                
                # Try to parse JSON error for better formatting
                try:
                    import json
                    error_json = json.loads(error_body)
                    if 'error' in error_json:
                        error_detail = error_json['error']
                        if isinstance(error_detail, dict):
                            error_msg = f"HTTP {response.status}: {error_detail.get('message', error_body)}"
                        else:
                            error_msg = f"HTTP {response.status}: {error_detail}"
                except:
                    pass  # Use the raw error_msg if JSON parsing fails
                
                # Raise with detailed error message
                raise aiohttp.ClientResponseError(
                    request_info=response.request_info,
                    history=response.history,
                    status=response.status,
                    message=error_msg,
                    headers=response.headers
                )
            
            first_token_received = False
            ttft_time = 0.0
            
            # Debug: Print streaming header
            if self.config.debug_requests:
                from rich.console import Console
                console = Console()
                console.print(f"\n[bold green]═══ Response Stream {request_id} ═══[/bold green]")
                console.print(f"[yellow]Status:[/yellow] {response.status}")
            
            # Process streaming response
            async for line in response.content:
                # Capture time to first token on first chunk
                if not first_token_received:
                    ttft_time = time.perf_counter()
                    time_to_first_token = (ttft_time - request_start) * 1000  # Convert to ms
                    first_token_received = True
                    
                    if self.config.debug_requests:
                        from rich.console import Console
                        console = Console()
                        console.print(f"[yellow]TTFT:[/yellow] {time_to_first_token:.2f}ms")
                        console.print(f"[yellow]Content:[/yellow] ", end="")
                
                # Decode the line
                line_text = line.decode('utf-8').strip()
                
                # Skip empty lines
                if not line_text:
                    continue
                
                # Handle SSE format (data: prefix)
                if line_text.startswith('data: '):
                    line_text = line_text[6:]  # Remove 'data: ' prefix
                
                # Check for stream end marker
                if line_text == '[DONE]':
                    break
                
                # Parse JSON chunk
                try:
                    import json
                    chunk = json.loads(line_text)
                    
                    # Debug: Print content as it streams
                    if self.config.debug_requests:
                        if 'choices' in chunk and len(chunk['choices']) > 0:
                            delta = chunk['choices'][0].get('delta', {})
                            content = delta.get('content', '')
                            if content:
                                from rich.console import Console
                                console = Console()
                                console.print(content, end="", highlight=False)
                    
                    # Extract token usage if present (usually in final chunk)
                    if 'usage' in chunk:
                        usage = chunk['usage']
                        input_tokens = usage.get('prompt_tokens', 0)
                        output_tokens = usage.get('completion_tokens', 0)
                except json.JSONDecodeError:
                    # Skip malformed chunks
                    continue
            
            # Calculate total time
            end_time = time.perf_counter()
            total_time = (end_time - request_start) * 1000  # Convert to ms
            
            # Debug: Print completion stats
            if self.config.debug_requests:
                from rich.console import Console
                console = Console()
                console.print()  # New line after streamed content
                console.print(f"\n[yellow]Total Time:[/yellow] {total_time:.2f}ms")
                console.print(f"[yellow]Input Tokens:[/yellow] {input_tokens}")
                console.print(f"[yellow]Output Tokens:[/yellow] {output_tokens}")
                console.print(f"[bold green]═══ End Response ═══[/bold green]\n")
            
            # If we received at least one token, mark as success
            if first_token_received:
                success = True
            else:
                error_message = "No tokens received in streaming response"
            
            # Debug: Print response summary if enabled
            if self.config.debug_requests:
                from rich.console import Console
                console = Console()
                console.print(f"\n[bold green]═══ Response {request_id} ═══[/bold green]")
                console.print(f"[yellow]Status:[/yellow] {'✓ Success' if success else '✗ Failed'}")
                console.print(f"[yellow]TTFT:[/yellow] {time_to_first_token:.2f}ms")
                console.print(f"[yellow]Total Time:[/yellow] {total_time:.2f}ms")
                console.print(f"[yellow]Input Tokens:[/yellow] {input_tokens}")
                console.print(f"[yellow]Output Tokens:[/yellow] {output_tokens}")
                if error_message:
                    console.print(f"[red]Error:[/red] {error_message}")
                console.print()
        
        # Create and return metrics
        return RequestMetrics(
            request_id=request_id,
            config_name=config_name,
            start_time=start_time,
            time_to_first_token=time_to_first_token,
            total_time=total_time,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            success=success,
            error_message=error_message,
            http_status_code=http_status_code,
            retry_count=0  # TODO: Implement retry logic
        )
