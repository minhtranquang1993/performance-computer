"""System monitoring module using psutil."""

import time
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any

import psutil


@dataclass
class CPUInfo:
    """CPU information data class."""

    percent: float  # Overall CPU usage %
    per_core: List[float]  # Per-core usage
    frequency_current: float  # Current frequency MHz
    frequency_max: float  # Max frequency MHz
    core_count: int  # Physical cores
    thread_count: int  # Logical processors
    temperature: Optional[float] = None  # CPU temp (if available)


@dataclass
class MemoryInfo:
    """Memory information data class."""

    total: int  # Total RAM bytes
    available: int  # Available RAM bytes
    used: int  # Used RAM bytes
    percent: float  # Usage percentage
    swap_total: int = 0  # Swap total bytes
    swap_used: int = 0  # Swap used bytes
    swap_percent: float = 0.0  # Swap usage %


@dataclass
class DiskInfo:
    """Disk information data class."""

    device: str
    mountpoint: str
    fstype: str
    total: int
    used: int
    free: int
    percent: float
    read_bytes: int = 0  # Cumulative read
    write_bytes: int = 0  # Cumulative write
    read_speed: float = 0.0  # Current read speed (bytes/sec)
    write_speed: float = 0.0  # Current write speed (bytes/sec)


@dataclass
class NetworkInfo:
    """Network information data class."""

    interface: str
    bytes_sent: int
    bytes_recv: int
    upload_speed: float = 0.0  # bytes/sec
    download_speed: float = 0.0  # bytes/sec
    packets_sent: int = 0
    packets_recv: int = 0
    is_up: bool = True


@dataclass
class BatteryInfo:
    """Battery information data class."""

    percent: float
    power_plugged: bool
    time_left: Optional[int]  # seconds remaining, None if unlimited/unknown


@dataclass
class SystemSnapshot:
    """Complete system snapshot."""

    timestamp: float
    cpu: CPUInfo
    memory: MemoryInfo
    disks: List[DiskInfo]
    networks: List[NetworkInfo]
    battery: Optional[BatteryInfo] = None
    uptime: float = 0.0


class SystemMonitor:
    """Cross-platform system monitoring using psutil."""

    def __init__(self):
        """Initialize the system monitor."""
        self._prev_disk_io: Optional[Dict[str, Any]] = None
        self._prev_net_io: Optional[Dict[str, Any]] = None
        self._prev_time: Optional[float] = None

        # Initialize CPU percent (first call returns 0)
        psutil.cpu_percent(interval=None)
        for _ in psutil.cpu_percent(percpu=True, interval=None):
            pass

    def get_cpu_info(self) -> CPUInfo:
        """
        Get current CPU statistics.

        Returns:
            CPUInfo with current CPU metrics
        """
        # Get CPU percentages
        overall_percent = psutil.cpu_percent(interval=None)
        per_core_percent = psutil.cpu_percent(percpu=True, interval=None)

        # Get frequency info
        freq = psutil.cpu_freq()
        freq_current = freq.current if freq else 0.0
        freq_max = freq.max if freq and freq.max else freq_current

        # Get core counts
        physical_cores = psutil.cpu_count(logical=False) or 1
        logical_cores = psutil.cpu_count(logical=True) or 1

        # Try to get temperature (Linux only, usually)
        temperature = None
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                # Try common sensor names
                for name in ["coretemp", "cpu_thermal", "k10temp", "acpitz"]:
                    if name in temps and temps[name]:
                        temperature = temps[name][0].current
                        break
        except (AttributeError, KeyError):
            pass

        return CPUInfo(
            percent=overall_percent,
            per_core=per_core_percent,
            frequency_current=freq_current,
            frequency_max=freq_max,
            core_count=physical_cores,
            thread_count=logical_cores,
            temperature=temperature,
        )

    def get_memory_info(self) -> MemoryInfo:
        """
        Get current memory statistics.

        Returns:
            MemoryInfo with current memory metrics
        """
        mem = psutil.virtual_memory()
        swap = psutil.swap_memory()

        return MemoryInfo(
            total=mem.total,
            available=mem.available,
            used=mem.used,
            percent=mem.percent,
            swap_total=swap.total,
            swap_used=swap.used,
            swap_percent=swap.percent,
        )

    def get_disk_info(self) -> List[DiskInfo]:
        """
        Get disk usage and I/O statistics.

        Returns:
            List of DiskInfo for each disk partition
        """
        disks = []
        current_time = time.time()

        # Get disk I/O counters
        try:
            disk_io = psutil.disk_io_counters(perdisk=True)
        except Exception:
            disk_io = {}

        # Get partitions
        partitions = psutil.disk_partitions(all=False)

        for partition in partitions:
            try:
                usage = psutil.disk_usage(partition.mountpoint)

                # Get I/O stats for this disk
                read_bytes = 0
                write_bytes = 0
                read_speed = 0.0
                write_speed = 0.0

                # Find matching disk in I/O counters
                device_name = partition.device.replace("/dev/", "").replace("\\", "").rstrip("0123456789")

                for disk_name, io_stats in disk_io.items():
                    if disk_name.startswith(device_name) or device_name.startswith(disk_name):
                        read_bytes = io_stats.read_bytes
                        write_bytes = io_stats.write_bytes

                        # Calculate speed if we have previous data
                        if self._prev_disk_io and self._prev_time:
                            time_delta = current_time - self._prev_time
                            if time_delta > 0 and disk_name in self._prev_disk_io:
                                prev = self._prev_disk_io[disk_name]
                                read_speed = (io_stats.read_bytes - prev.read_bytes) / time_delta
                                write_speed = (io_stats.write_bytes - prev.write_bytes) / time_delta
                        break

                disks.append(
                    DiskInfo(
                        device=partition.device,
                        mountpoint=partition.mountpoint,
                        fstype=partition.fstype,
                        total=usage.total,
                        used=usage.used,
                        free=usage.free,
                        percent=usage.percent,
                        read_bytes=read_bytes,
                        write_bytes=write_bytes,
                        read_speed=max(0, read_speed),
                        write_speed=max(0, write_speed),
                    )
                )
            except (PermissionError, OSError):
                # Skip inaccessible partitions
                continue

        # Store current I/O stats for next calculation
        self._prev_disk_io = disk_io
        self._prev_time = current_time

        return disks

    def get_network_info(self) -> List[NetworkInfo]:
        """
        Get network I/O statistics.

        Returns:
            List of NetworkInfo for each network interface
        """
        networks = []
        current_time = time.time()

        # Get network I/O counters
        net_io = psutil.net_io_counters(pernic=True)

        # Get interface stats
        try:
            net_stats = psutil.net_if_stats()
        except Exception:
            net_stats = {}

        for interface, io_stats in net_io.items():
            # Skip loopback and virtual interfaces
            if interface.lower() in ["lo", "loopback"]:
                continue

            is_up = True
            if interface in net_stats:
                is_up = net_stats[interface].isup

            upload_speed = 0.0
            download_speed = 0.0

            # Calculate speed if we have previous data
            if self._prev_net_io and self._prev_time:
                time_delta = current_time - self._prev_time
                if time_delta > 0 and interface in self._prev_net_io:
                    prev = self._prev_net_io[interface]
                    upload_speed = (io_stats.bytes_sent - prev.bytes_sent) / time_delta
                    download_speed = (io_stats.bytes_recv - prev.bytes_recv) / time_delta

            networks.append(
                NetworkInfo(
                    interface=interface,
                    bytes_sent=io_stats.bytes_sent,
                    bytes_recv=io_stats.bytes_recv,
                    upload_speed=max(0, upload_speed),
                    download_speed=max(0, download_speed),
                    packets_sent=io_stats.packets_sent,
                    packets_recv=io_stats.packets_recv,
                    is_up=is_up,
                )
            )

        # Store current I/O stats for next calculation
        self._prev_net_io = net_io
        if self._prev_time is None:
            self._prev_time = current_time

        return networks

    def get_battery_info(self) -> Optional[BatteryInfo]:
        """
        Get battery status if available.

        Returns:
            BatteryInfo or None if no battery
        """
        try:
            battery = psutil.sensors_battery()
            if battery is None:
                return None

            return BatteryInfo(
                percent=battery.percent,
                power_plugged=battery.power_plugged,
                time_left=battery.secsleft if battery.secsleft > 0 else None,
            )
        except Exception:
            return None

    def get_system_uptime(self) -> float:
        """
        Get system uptime in seconds.

        Returns:
            Uptime in seconds
        """
        return time.time() - psutil.boot_time()

    def get_boot_time(self) -> float:
        """
        Get system boot timestamp.

        Returns:
            Unix timestamp of boot time
        """
        return psutil.boot_time()

    def get_snapshot(self) -> SystemSnapshot:
        """
        Get complete system snapshot.

        Returns:
            SystemSnapshot with all current metrics
        """
        return SystemSnapshot(
            timestamp=time.time(),
            cpu=self.get_cpu_info(),
            memory=self.get_memory_info(),
            disks=self.get_disk_info(),
            networks=self.get_network_info(),
            battery=self.get_battery_info(),
            uptime=self.get_system_uptime(),
        )

    def get_total_network_speed(self) -> tuple:
        """
        Get total network upload/download speed across all interfaces.

        Returns:
            Tuple of (upload_speed, download_speed) in bytes/sec
        """
        networks = self.get_network_info()
        total_upload = sum(n.upload_speed for n in networks if n.is_up)
        total_download = sum(n.download_speed for n in networks if n.is_up)
        return total_upload, total_download

    def get_primary_disk_info(self) -> Optional[DiskInfo]:
        """
        Get info for the primary/system disk.

        Returns:
            DiskInfo for system disk or None
        """
        disks = self.get_disk_info()
        if not disks:
            return None

        # On Windows, look for C:
        # On Unix, look for /
        for disk in disks:
            if disk.mountpoint in ["C:\\", "/"]:
                return disk

        # Fallback to first disk
        return disks[0]
