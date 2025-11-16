"""Performance monitoring for client-side resource usage."""

import asyncio
import logging
import psutil
import time
from typing import Optional, Dict, Any
from dataclasses import dataclass, field


logger = logging.getLogger(__name__)


@dataclass
class PerformanceSnapshot:
    """Snapshot of client-side performance metrics.
    
    Attributes:
        timestamp: Unix timestamp when snapshot was taken
        cpu_percent: CPU usage percentage (0-100)
        memory_mb: Memory usage in megabytes
        memory_percent: Memory usage percentage (0-100)
    """
    timestamp: float
    cpu_percent: float
    memory_mb: float
    memory_percent: float


@dataclass
class PerformanceStats:
    """Aggregated performance statistics.
    
    Attributes:
        max_cpu_percent: Maximum CPU usage observed
        avg_cpu_percent: Average CPU usage
        max_memory_mb: Maximum memory usage in MB
        avg_memory_mb: Average memory usage in MB
        cpu_warnings: Number of times CPU exceeded threshold
        snapshots: List of performance snapshots taken
    """
    max_cpu_percent: float = 0.0
    avg_cpu_percent: float = 0.0
    max_memory_mb: float = 0.0
    avg_memory_mb: float = 0.0
    cpu_warnings: int = 0
    snapshots: list = field(default_factory=list)


class PerformanceMonitor:
    """Monitors client-side CPU and memory usage during load testing.
    
    This class runs a background task that periodically samples CPU and memory
    usage, logging warnings when CPU usage exceeds the configured threshold.
    This helps validate that the client is not the bottleneck in load tests.
    
    Attributes:
        cpu_threshold: CPU usage percentage that triggers warnings (default: 80%)
        sample_interval: Seconds between performance samples (default: 1.0)
        process: psutil.Process instance for the current process
        stats: Aggregated performance statistics
        _monitoring_task: Background asyncio task for monitoring
        _stop_event: Event to signal monitoring should stop
    """
    
    def __init__(
        self,
        cpu_threshold: float = 80.0,
        sample_interval: float = 1.0
    ):
        """Initialize the performance monitor.
        
        Args:
            cpu_threshold: CPU usage percentage that triggers warnings (0-100)
            sample_interval: Seconds between performance samples
        """
        self.cpu_threshold = cpu_threshold
        self.sample_interval = sample_interval
        self.process = psutil.Process()
        self.stats = PerformanceStats()
        self._monitoring_task: Optional[asyncio.Task] = None
        self._stop_event = asyncio.Event()
    
    def start(self) -> None:
        """Start monitoring performance in the background.
        
        Creates an asyncio task that periodically samples CPU and memory usage.
        """
        if self._monitoring_task is not None:
            logger.warning("Performance monitoring already started")
            return
        
        self._stop_event.clear()
        self._monitoring_task = asyncio.create_task(self._monitor_loop())
        logger.info(
            f"Performance monitoring started "
            f"(CPU threshold: {self.cpu_threshold}%, "
            f"sample interval: {self.sample_interval}s)"
        )
    
    async def stop(self) -> PerformanceStats:
        """Stop monitoring and return aggregated statistics.
        
        Returns:
            PerformanceStats with aggregated metrics from the monitoring session.
        """
        if self._monitoring_task is None:
            logger.warning("Performance monitoring not started")
            return self.stats
        
        # Signal the monitoring loop to stop
        self._stop_event.set()
        
        # Wait for the monitoring task to complete
        try:
            await asyncio.wait_for(self._monitoring_task, timeout=5.0)
        except asyncio.TimeoutError:
            logger.warning("Performance monitoring task did not stop gracefully")
            self._monitoring_task.cancel()
        
        self._monitoring_task = None
        
        # Calculate final statistics
        self._calculate_final_stats()
        
        logger.info(
            f"Performance monitoring stopped. "
            f"Max CPU: {self.stats.max_cpu_percent:.1f}%, "
            f"Avg CPU: {self.stats.avg_cpu_percent:.1f}%, "
            f"Max Memory: {self.stats.max_memory_mb:.1f}MB, "
            f"CPU warnings: {self.stats.cpu_warnings}"
        )
        
        return self.stats
    
    async def _monitor_loop(self) -> None:
        """Background loop that periodically samples performance metrics."""
        logger.debug("Performance monitoring loop started")
        
        while not self._stop_event.is_set():
            try:
                # Take a performance snapshot
                snapshot = self._take_snapshot()
                self.stats.snapshots.append(snapshot)
                
                # Check CPU threshold
                if snapshot.cpu_percent > self.cpu_threshold:
                    self.stats.cpu_warnings += 1
                    logger.warning(
                        f"Client CPU usage high: {snapshot.cpu_percent:.1f}% "
                        f"(threshold: {self.cpu_threshold}%). "
                        f"This may indicate the client is the bottleneck."
                    )
                
                # Update running maximums
                if snapshot.cpu_percent > self.stats.max_cpu_percent:
                    self.stats.max_cpu_percent = snapshot.cpu_percent
                
                if snapshot.memory_mb > self.stats.max_memory_mb:
                    self.stats.max_memory_mb = snapshot.memory_mb
                
                # Wait for next sample interval
                await asyncio.sleep(self.sample_interval)
                
            except Exception as e:
                logger.error(f"Error in performance monitoring loop: {e}")
                # Continue monitoring despite errors
                await asyncio.sleep(self.sample_interval)
        
        logger.debug("Performance monitoring loop stopped")
    
    def _take_snapshot(self) -> PerformanceSnapshot:
        """Take a snapshot of current performance metrics.
        
        Returns:
            PerformanceSnapshot with current CPU and memory usage.
        """
        # Get CPU usage (percentage across all cores)
        # Use interval=None to get instant value based on previous call
        cpu_percent = self.process.cpu_percent(interval=None)
        
        # Get memory usage
        memory_info = self.process.memory_info()
        memory_mb = memory_info.rss / (1024 * 1024)  # Convert bytes to MB
        memory_percent = self.process.memory_percent()
        
        return PerformanceSnapshot(
            timestamp=time.time(),
            cpu_percent=cpu_percent,
            memory_mb=memory_mb,
            memory_percent=memory_percent
        )
    
    def _calculate_final_stats(self) -> None:
        """Calculate final aggregated statistics from all snapshots."""
        if not self.stats.snapshots:
            return
        
        # Calculate averages
        total_cpu = sum(s.cpu_percent for s in self.stats.snapshots)
        total_memory = sum(s.memory_mb for s in self.stats.snapshots)
        count = len(self.stats.snapshots)
        
        self.stats.avg_cpu_percent = total_cpu / count
        self.stats.avg_memory_mb = total_memory / count
    
    def get_current_stats(self) -> Dict[str, Any]:
        """Get current performance statistics without stopping monitoring.
        
        Returns:
            Dictionary with current performance metrics.
        """
        if not self.stats.snapshots:
            return {
                "max_cpu_percent": 0.0,
                "avg_cpu_percent": 0.0,
                "max_memory_mb": 0.0,
                "avg_memory_mb": 0.0,
                "cpu_warnings": 0,
                "sample_count": 0
            }
        
        # Calculate current averages
        total_cpu = sum(s.cpu_percent for s in self.stats.snapshots)
        total_memory = sum(s.memory_mb for s in self.stats.snapshots)
        count = len(self.stats.snapshots)
        
        return {
            "max_cpu_percent": self.stats.max_cpu_percent,
            "avg_cpu_percent": total_cpu / count,
            "max_memory_mb": self.stats.max_memory_mb,
            "avg_memory_mb": total_memory / count,
            "cpu_warnings": self.stats.cpu_warnings,
            "sample_count": count
        }
