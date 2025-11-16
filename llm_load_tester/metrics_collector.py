"""Metrics collection and aggregation for LLM Load Testing Tool."""

import threading
from typing import List
from llm_load_tester.models import RequestMetrics


class MetricsCollector:
    """Collects and aggregates request metrics in a thread-safe manner.
    
    This class provides thread-safe storage for request metrics collected
    during load testing. It supports filtering metrics by configuration
    and clearing metrics between test runs.
    """
    
    def __init__(self):
        """Initialize the metrics collector with an empty metrics list and lock."""
        self._metrics: List[RequestMetrics] = []
        self._lock = threading.Lock()
    
    def add_metric(self, metric: RequestMetrics) -> None:
        """Add a single request metric in a thread-safe manner.
        
        Args:
            metric: The RequestMetrics object to add to the collection.
        """
        with self._lock:
            self._metrics.append(metric)
    
    def get_metrics_for_config(self, config_name: str) -> List[RequestMetrics]:
        """Retrieve all metrics for a specific configuration.
        
        Args:
            config_name: The name of the test configuration to filter by.
            
        Returns:
            A list of RequestMetrics objects matching the specified configuration.
            Returns an empty list if no metrics match.
        """
        with self._lock:
            return [
                metric for metric in self._metrics 
                if metric.config_name == config_name
            ]
    
    def clear(self) -> None:
        """Clear all collected metrics.
        
        This method is useful for resetting the collector between test runs
        or when starting a new test session.
        """
        with self._lock:
            self._metrics.clear()
    
    def get_all_metrics(self) -> List[RequestMetrics]:
        """Retrieve all collected metrics.
        
        Returns:
            A list of all RequestMetrics objects in the collection.
        """
        with self._lock:
            return self._metrics.copy()
    
    def count(self) -> int:
        """Get the total number of collected metrics.
        
        Returns:
            The number of metrics currently stored.
        """
        with self._lock:
            return len(self._metrics)
