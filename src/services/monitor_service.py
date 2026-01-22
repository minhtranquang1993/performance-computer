"""Background service for real-time system monitoring."""

import threading
import time
from typing import Callable, Optional, List
from dataclasses import dataclass

from src.core.system_monitor import SystemMonitor, SystemSnapshot


@dataclass
class MonitorCallback:
    """Wrapper for monitor callbacks."""

    callback: Callable[[SystemSnapshot], None]
    interval: float  # Callback frequency in seconds
    last_call: float = 0.0


class MonitorService:
    """Background service for real-time system monitoring."""

    def __init__(self, update_interval: float = 1.0):
        """
        Initialize the monitor service.

        Args:
            update_interval: Base update interval in seconds
        """
        self._interval = update_interval
        self._running = False
        self._paused = False
        self._thread: Optional[threading.Thread] = None
        self._monitor = SystemMonitor()
        self._callbacks: List[MonitorCallback] = []
        self._lock = threading.Lock()
        self._latest_snapshot: Optional[SystemSnapshot] = None

    @property
    def is_running(self) -> bool:
        """Check if service is running."""
        return self._running

    @property
    def is_paused(self) -> bool:
        """Check if service is paused."""
        return self._paused

    @property
    def latest_snapshot(self) -> Optional[SystemSnapshot]:
        """Get the latest system snapshot."""
        return self._latest_snapshot

    def start(self):
        """Start monitoring in background thread."""
        if self._running:
            return

        self._running = True
        self._paused = False
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop monitoring."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2.0)
            self._thread = None

    def pause(self):
        """Pause monitoring (stops collecting data but keeps thread alive)."""
        self._paused = True

    def resume(self):
        """Resume monitoring."""
        self._paused = False

    def subscribe(
        self,
        callback: Callable[[SystemSnapshot], None],
        interval: float = None,
    ) -> int:
        """
        Subscribe to monitoring updates.

        Args:
            callback: Function to call with SystemSnapshot
            interval: Optional custom interval for this callback

        Returns:
            Subscription ID for unsubscribing
        """
        with self._lock:
            wrapper = MonitorCallback(
                callback=callback,
                interval=interval or self._interval,
            )
            self._callbacks.append(wrapper)
            return len(self._callbacks) - 1

    def unsubscribe(self, subscription_id: int):
        """
        Unsubscribe from updates.

        Args:
            subscription_id: ID returned from subscribe()
        """
        with self._lock:
            if 0 <= subscription_id < len(self._callbacks):
                self._callbacks[subscription_id] = None

    def unsubscribe_all(self):
        """Remove all subscriptions."""
        with self._lock:
            self._callbacks.clear()

    def set_interval(self, interval: float):
        """
        Set the base update interval.

        Args:
            interval: New interval in seconds
        """
        self._interval = max(0.1, interval)  # Minimum 100ms

    def _monitor_loop(self):
        """Main monitoring loop (runs in background thread)."""
        while self._running:
            try:
                if not self._paused:
                    # Get system snapshot
                    snapshot = self._monitor.get_snapshot()
                    self._latest_snapshot = snapshot
                    current_time = time.time()

                    # Notify callbacks
                    with self._lock:
                        for wrapper in self._callbacks:
                            if wrapper is None:
                                continue

                            # Check if enough time has passed for this callback
                            if current_time - wrapper.last_call >= wrapper.interval:
                                try:
                                    wrapper.callback(snapshot)
                                    wrapper.last_call = current_time
                                except Exception as e:
                                    print(f"Callback error: {e}")

            except Exception as e:
                print(f"Monitor loop error: {e}")

            # Sleep for base interval
            time.sleep(self._interval)

    def get_snapshot_now(self) -> SystemSnapshot:
        """
        Get a fresh system snapshot immediately.

        Returns:
            Current SystemSnapshot
        """
        return self._monitor.get_snapshot()


# Singleton instance
_service_instance: Optional[MonitorService] = None


def get_monitor_service(update_interval: float = 1.0) -> MonitorService:
    """
    Get the singleton MonitorService instance.

    Args:
        update_interval: Update interval (only used on first call)

    Returns:
        MonitorService instance
    """
    global _service_instance
    if _service_instance is None:
        _service_instance = MonitorService(update_interval)
    return _service_instance
