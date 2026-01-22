"""Process management module using psutil."""

from dataclasses import dataclass
from typing import List, Optional
import psutil


@dataclass
class ProcessInfo:
    """Process information data class."""

    pid: int
    name: str
    status: str
    username: Optional[str]
    cpu_percent: float
    memory_percent: float
    memory_rss: int  # Resident Set Size (physical memory)
    memory_vms: int  # Virtual Memory Size
    create_time: float  # Timestamp
    num_threads: int
    cmdline: List[str]
    exe_path: Optional[str]
    priority: int
    io_read_bytes: int
    io_write_bytes: int


class ProcessManager:
    """Manage and monitor system processes."""

    # Process status mapping
    STATUS_MAP = {
        psutil.STATUS_RUNNING: "Running",
        psutil.STATUS_SLEEPING: "Sleeping",
        psutil.STATUS_DISK_SLEEP: "Disk Sleep",
        psutil.STATUS_STOPPED: "Stopped",
        psutil.STATUS_TRACING_STOP: "Tracing",
        psutil.STATUS_ZOMBIE: "Zombie",
        psutil.STATUS_DEAD: "Dead",
        psutil.STATUS_WAKING: "Waking",
        psutil.STATUS_IDLE: "Idle",
    }

    def __init__(self):
        """Initialize the process manager."""
        # Warm up CPU percent calculation
        for proc in psutil.process_iter(["cpu_percent"]):
            try:
                proc.cpu_percent(interval=None)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass

    def _get_process_info(self, proc: psutil.Process) -> Optional[ProcessInfo]:
        """
        Extract process information safely.

        Args:
            proc: psutil.Process object

        Returns:
            ProcessInfo or None if process is inaccessible
        """
        try:
            with proc.oneshot():
                # Get basic info
                pid = proc.pid
                name = proc.name()
                status = self.STATUS_MAP.get(proc.status(), proc.status())

                # Get username (may fail)
                try:
                    username = proc.username()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    username = None

                # Get CPU and memory
                cpu_percent = proc.cpu_percent(interval=None)
                memory_percent = proc.memory_percent()

                # Get memory info
                try:
                    mem_info = proc.memory_info()
                    memory_rss = mem_info.rss
                    memory_vms = mem_info.vms
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    memory_rss = 0
                    memory_vms = 0

                # Get timing
                create_time = proc.create_time()

                # Get threads
                try:
                    num_threads = proc.num_threads()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    num_threads = 0

                # Get command line
                try:
                    cmdline = proc.cmdline()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    cmdline = []

                # Get executable path
                try:
                    exe_path = proc.exe()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    exe_path = None

                # Get priority (nice value)
                try:
                    priority = proc.nice()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    priority = 0

                # Get I/O counters
                try:
                    io_counters = proc.io_counters()
                    io_read_bytes = io_counters.read_bytes
                    io_write_bytes = io_counters.write_bytes
                except (psutil.AccessDenied, psutil.NoSuchProcess, AttributeError):
                    io_read_bytes = 0
                    io_write_bytes = 0

                return ProcessInfo(
                    pid=pid,
                    name=name,
                    status=status,
                    username=username,
                    cpu_percent=cpu_percent,
                    memory_percent=memory_percent,
                    memory_rss=memory_rss,
                    memory_vms=memory_vms,
                    create_time=create_time,
                    num_threads=num_threads,
                    cmdline=cmdline,
                    exe_path=exe_path,
                    priority=priority,
                    io_read_bytes=io_read_bytes,
                    io_write_bytes=io_write_bytes,
                )

        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            return None

    def get_all_processes(self, sort_by: str = "cpu") -> List[ProcessInfo]:
        """
        Get list of all running processes.

        Args:
            sort_by: Sort key - 'cpu', 'memory', 'name', 'pid'

        Returns:
            List of ProcessInfo sorted by specified key
        """
        processes = []

        for proc in psutil.process_iter():
            info = self._get_process_info(proc)
            if info:
                processes.append(info)

        # Sort by specified key
        sort_keys = {
            "cpu": lambda p: p.cpu_percent,
            "memory": lambda p: p.memory_percent,
            "name": lambda p: p.name.lower(),
            "pid": lambda p: p.pid,
            "memory_rss": lambda p: p.memory_rss,
        }

        key_func = sort_keys.get(sort_by, sort_keys["cpu"])
        reverse = sort_by in ["cpu", "memory", "memory_rss"]  # Descending for resource usage

        return sorted(processes, key=key_func, reverse=reverse)

    def get_process_by_pid(self, pid: int) -> Optional[ProcessInfo]:
        """
        Get detailed info for specific process.

        Args:
            pid: Process ID

        Returns:
            ProcessInfo or None if not found
        """
        try:
            proc = psutil.Process(pid)
            return self._get_process_info(proc)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None

    def kill_process(self, pid: int, force: bool = False) -> tuple:
        """
        Terminate a process.

        Args:
            pid: Process ID to kill
            force: If True, use SIGKILL instead of SIGTERM

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            proc = psutil.Process(pid)
            name = proc.name()

            if force:
                proc.kill()  # SIGKILL
                action = "force killed"
            else:
                proc.terminate()  # SIGTERM
                action = "terminated"

            # Wait briefly to confirm
            try:
                proc.wait(timeout=1)
            except psutil.TimeoutExpired:
                if not force:
                    return False, f"Process '{name}' did not terminate. Try force kill."

            return True, f"Process '{name}' (PID: {pid}) {action} successfully."

        except psutil.NoSuchProcess:
            return False, f"Process with PID {pid} not found."
        except psutil.AccessDenied:
            return False, f"Access denied. Try running as administrator."
        except Exception as e:
            return False, f"Error killing process: {str(e)}"

    def set_process_priority(self, pid: int, priority: int) -> tuple:
        """
        Change process priority.

        Args:
            pid: Process ID
            priority: Priority value (platform-specific)
                Windows: Use psutil priority classes
                Unix: Nice value (-20 to 19)

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            proc = psutil.Process(pid)
            name = proc.name()
            proc.nice(priority)
            return True, f"Priority of '{name}' changed to {priority}."
        except psutil.NoSuchProcess:
            return False, f"Process with PID {pid} not found."
        except psutil.AccessDenied:
            return False, "Access denied. Try running as administrator."
        except Exception as e:
            return False, f"Error changing priority: {str(e)}"

    def get_process_children(self, pid: int, recursive: bool = True) -> List[ProcessInfo]:
        """
        Get child processes of a process.

        Args:
            pid: Parent process ID
            recursive: Include all descendants

        Returns:
            List of child ProcessInfo
        """
        try:
            proc = psutil.Process(pid)
            children = proc.children(recursive=recursive)
            return [info for child in children if (info := self._get_process_info(child))]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return []

    def search_processes(self, query: str) -> List[ProcessInfo]:
        """
        Search processes by name or PID.

        Args:
            query: Search string

        Returns:
            List of matching ProcessInfo
        """
        query_lower = query.lower().strip()
        processes = self.get_all_processes(sort_by="cpu")

        # Try to match as PID first
        try:
            pid = int(query)
            return [p for p in processes if p.pid == pid]
        except ValueError:
            pass

        # Search by name
        return [p for p in processes if query_lower in p.name.lower()]

    def get_process_count(self) -> int:
        """Get total number of running processes."""
        return len(list(psutil.process_iter()))

    def get_top_cpu_processes(self, count: int = 5) -> List[ProcessInfo]:
        """Get top N CPU-consuming processes."""
        return self.get_all_processes(sort_by="cpu")[:count]

    def get_top_memory_processes(self, count: int = 5) -> List[ProcessInfo]:
        """Get top N memory-consuming processes."""
        return self.get_all_processes(sort_by="memory")[:count]

    @staticmethod
    def get_priority_classes() -> dict:
        """
        Get available priority classes for current platform.

        Returns:
            Dictionary of priority names to values
        """
        import sys

        if sys.platform == "win32":
            return {
                "Realtime": psutil.REALTIME_PRIORITY_CLASS,
                "High": psutil.HIGH_PRIORITY_CLASS,
                "Above Normal": psutil.ABOVE_NORMAL_PRIORITY_CLASS,
                "Normal": psutil.NORMAL_PRIORITY_CLASS,
                "Below Normal": psutil.BELOW_NORMAL_PRIORITY_CLASS,
                "Idle": psutil.IDLE_PRIORITY_CLASS,
            }
        else:
            # Unix nice values
            return {
                "Highest": -20,
                "High": -10,
                "Above Normal": -5,
                "Normal": 0,
                "Below Normal": 5,
                "Low": 10,
                "Lowest": 19,
            }
