"""Formatting utilities for human-readable output."""

from typing import Union
import time


def format_bytes(bytes_value: Union[int, float], precision: int = 1) -> str:
    """
    Convert bytes to human-readable format.

    Args:
        bytes_value: Size in bytes
        precision: Number of decimal places

    Returns:
        Human-readable string (e.g., "1.5 GB")
    """
    if bytes_value < 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    unit_index = 0
    size = float(bytes_value)

    while size >= 1024 and unit_index < len(units) - 1:
        size /= 1024
        unit_index += 1

    if unit_index == 0:
        return f"{int(size)} {units[unit_index]}"

    return f"{size:.{precision}f} {units[unit_index]}"


def format_speed(bytes_per_second: Union[int, float], precision: int = 1) -> str:
    """
    Convert bytes per second to human-readable speed.

    Args:
        bytes_per_second: Speed in bytes/second
        precision: Number of decimal places

    Returns:
        Human-readable string (e.g., "1.5 MB/s")
    """
    return f"{format_bytes(bytes_per_second, precision)}/s"


def format_percent(value: float, precision: int = 1) -> str:
    """
    Format percentage value.

    Args:
        value: Percentage value (0-100)
        precision: Number of decimal places

    Returns:
        Formatted string (e.g., "45.2%")
    """
    return f"{value:.{precision}f}%"


def format_time(seconds: Union[int, float]) -> str:
    """
    Convert seconds to human-readable time duration.

    Args:
        seconds: Duration in seconds

    Returns:
        Human-readable string (e.g., "2 days, 3 hours")
    """
    if seconds < 0:
        return "0 seconds"

    seconds = int(seconds)

    if seconds < 60:
        return f"{seconds} second{'s' if seconds != 1 else ''}"

    minutes, secs = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''}"

    hours, mins = divmod(minutes, 60)
    if hours < 24:
        return f"{hours} hour{'s' if hours != 1 else ''}, {mins} min"

    days, hrs = divmod(hours, 24)
    if days < 30:
        return f"{days} day{'s' if days != 1 else ''}, {hrs} hour{'s' if hrs != 1 else ''}"

    months = days // 30
    remaining_days = days % 30
    return f"{months} month{'s' if months != 1 else ''}, {remaining_days} day{'s' if remaining_days != 1 else ''}"


def format_timestamp(timestamp: float) -> str:
    """
    Convert Unix timestamp to readable date/time.

    Args:
        timestamp: Unix timestamp

    Returns:
        Formatted date/time string
    """
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(timestamp))


def format_frequency(mhz: float) -> str:
    """
    Format CPU frequency.

    Args:
        mhz: Frequency in MHz

    Returns:
        Formatted string (e.g., "2.4 GHz")
    """
    if mhz >= 1000:
        return f"{mhz / 1000:.1f} GHz"
    return f"{mhz:.0f} MHz"
