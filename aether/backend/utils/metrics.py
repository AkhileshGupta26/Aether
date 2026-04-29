"""
Application metrics and monitoring
"""
import time
import logging
from typing import Dict, Any, Optional, Callable
from collections import defaultdict
from datetime import datetime, timedelta
import threading
from dataclasses import dataclass, field
from functools import wraps
import asyncio

logger = logging.getLogger(__name__)


@dataclass
class Metric:
    """Base metric class"""
    name: str
    value: float
    timestamp: datetime = field(default_factory=datetime.utcnow)
    tags: Dict[str, str] = field(default_factory=dict)


class MetricsRegistry:
    """Registry for collecting and storing metrics"""

    def __init__(self):
        self._counters: Dict[str, float] = defaultdict(float)
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, list] = defaultdict(list)
        self._lock = threading.Lock()

    def increment(self, name: str, value: float = 1.0, tags: Optional[Dict[str, str]] = None) -> None:
        """Increment a counter metric"""
        with self._lock:
            key = self._make_key(name, tags)
            self._counters[key] += value
            logger.debug(f"Counter incremented: {name} by {value}")

    def gauge(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None:
        """Set a gauge metric"""
        with self._lock:
            key = self._make_key(name, tags)
            self._gauges[key] = value
            logger.debug(f"Gauge set: {name} to {value}")

    def histogram(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None:
        """Record a value in a histogram"""
        with self._lock:
            key = self._make_key(name, tags)
            self._histograms[key].append(value)
            # Keep only last 1000 values
            if len(self._histograms[key]) > 1000:
                self._histograms[key] = self._histograms[key][-1000:]
            logger.debug(f"Histogram recorded: {name} value {value}")

    def timing(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None:
        """Record a timing value"""
        self.histogram(f"{name}_duration", value, tags)

    def get_counter(self, name: str, tags: Optional[Dict[str, str]] = None) -> float:
        """Get counter value"""
        key = self._make_key(name, tags)
        return self._counters.get(key, 0.0)

    def get_gauge(self, name: str, tags: Optional[Dict[str, str]] = None) -> Optional[float]:
        """Get gauge value"""
        key = self._make_key(name, tags)
        return self._gauges.get(key)

    def get_histogram_stats(self, name: str, tags: Optional[Dict[str, str]] = None) -> Dict[str, float]:
        """Get histogram statistics"""
        key = self._make_key(name, tags)
        values = self._histograms.get(key, [])

        if not values:
            return {}

        sorted_values = sorted(values)
        count = len(values)
        total = sum(values)

        return {
            "count": count,
            "sum": total,
            "min": sorted_values[0],
            "max": sorted_values[-1],
            "mean": total / count,
            "p50": sorted_values[int(count * 0.5)],
            "p95": sorted_values[int(count * 0.95)],
            "p99": sorted_values[int(count * 0.99)],
        }

    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all metrics"""
        with self._lock:
            return {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {
                    key: self.get_histogram_stats(key)
                    for key in self._histograms.keys()
                },
                "timestamp": datetime.utcnow().isoformat(),
            }

    def reset(self) -> None:
        """Reset all metrics"""
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            logger.info("Metrics reset")

    def _make_key(self, name: str, tags: Optional[Dict[str, str]] = None) -> str:
        """Create a unique key for a metric"""
        if tags:
            tag_str = ",".join(f"{k}={v}" for k, v in sorted(tags.items()))
            return f"{name}{{{tag_str}}}"
        return name


# Global metrics registry
metrics = MetricsRegistry()


def track_time(metric_name: str, tags: Optional[Dict[str, str]] = None):
    """Decorator to track function execution time"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                metrics.timing(metric_name, duration, tags)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                metrics.timing(metric_name, duration, tags)

        # Return appropriate wrapper based on whether function is async
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def track_counter(metric_name: str, tags: Optional[Dict[str, str]] = None):
    """Decorator to track function call count"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            metrics.increment(metric_name, tags=tags)
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            metrics.increment(metric_name, tags=tags)
            return func(*args, **kwargs)

        # Return appropriate wrapper based on whether function is async
        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


class HealthChecker:
    """Health check manager"""

    def __init__(self):
        self._checks: Dict[str, callable] = {}

    def register(self, name: str, check_func: callable) -> None:
        """Register a health check"""
        self._checks[name] = check_func
        logger.info(f"Health check registered: {name}")

    async def check_all(self) -> Dict[str, Any]:
        """Run all health checks"""
        results = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {}
        }

        for name, check_func in self._checks.items():
            try:
                result = await check_func() if asyncio.iscoroutinefunction(check_func) else check_func()
                results["checks"][name] = {
                    "status": "pass" if result else "fail",
                    "timestamp": datetime.utcnow().isoformat()
                }
                if not result:
                    results["status"] = "unhealthy"
            except Exception as e:
                results["checks"][name] = {
                    "status": "error",
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                }
                results["status"] = "unhealthy"

        return results

    async def check_single(self, name: str) -> Dict[str, Any]:
        """Run a single health check"""
        if name not in self._checks:
            return {
                "status": "error",
                "error": f"Health check '{name}' not found",
                "timestamp": datetime.utcnow().isoformat()
            }

        try:
            check_func = self._checks[name]
            result = await check_func() if asyncio.iscoroutinefunction(check_func) else check_func()
            return {
                "status": "pass" if result else "fail",
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }


# Global health checker
import asyncio
health_checker = HealthChecker()