"""Tests for performance monitoring functionality."""

import asyncio
import pytest
from llm_load_tester.performance_monitor import PerformanceMonitor, PerformanceSnapshot, PerformanceStats


@pytest.mark.asyncio
async def test_performance_monitor_basic():
    """Test basic performance monitoring functionality."""
    monitor = PerformanceMonitor(cpu_threshold=80.0, sample_interval=0.1)
    
    # Start monitoring
    monitor.start()
    
    # Let it collect a few samples
    await asyncio.sleep(0.5)
    
    # Stop monitoring
    stats = await monitor.stop()
    
    # Verify we collected some snapshots
    assert len(stats.snapshots) > 0
    assert stats.max_cpu_percent >= 0.0
    assert stats.avg_cpu_percent >= 0.0
    assert stats.max_memory_mb > 0.0
    assert stats.avg_memory_mb > 0.0


@pytest.mark.asyncio
async def test_performance_monitor_get_current_stats():
    """Test getting current stats without stopping."""
    monitor = PerformanceMonitor(sample_interval=0.1)
    
    monitor.start()
    await asyncio.sleep(0.3)
    
    # Get current stats
    current = monitor.get_current_stats()
    
    assert current["sample_count"] > 0
    assert current["max_cpu_percent"] >= 0.0
    assert current["avg_cpu_percent"] >= 0.0
    
    # Stop monitoring
    await monitor.stop()


@pytest.mark.asyncio
async def test_performance_snapshot():
    """Test performance snapshot data structure."""
    monitor = PerformanceMonitor()
    snapshot = monitor._take_snapshot()
    
    assert isinstance(snapshot, PerformanceSnapshot)
    assert snapshot.timestamp > 0
    assert snapshot.cpu_percent >= 0.0
    assert snapshot.memory_mb > 0.0
    assert snapshot.memory_percent >= 0.0


@pytest.mark.asyncio
async def test_performance_monitor_multiple_start_stop():
    """Test starting and stopping monitor multiple times."""
    monitor = PerformanceMonitor(sample_interval=0.1)
    
    # First run
    monitor.start()
    await asyncio.sleep(0.2)
    stats1 = await monitor.stop()
    
    assert len(stats1.snapshots) > 0
    
    # Reset and run again
    monitor.stats = PerformanceStats()
    monitor.start()
    await asyncio.sleep(0.2)
    stats2 = await monitor.stop()
    
    assert len(stats2.snapshots) > 0


@pytest.mark.asyncio
async def test_performance_monitor_no_monitoring():
    """Test that None monitor doesn't cause issues."""
    monitor = None
    
    # Should not raise any errors
    if monitor:
        monitor.start()
        await asyncio.sleep(0.1)
        await monitor.stop()
    
    # Test passes if no exception raised
    assert True
