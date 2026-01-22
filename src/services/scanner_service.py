"""Background service for file scanning."""

import threading
from typing import Callable, Optional, List, Union
from dataclasses import dataclass
from enum import Enum

from src.core.file_scanner import (
    FileScanner,
    FileInfo,
    DuplicateGroup,
    ScanType,
    ScanProgress,
)


class ScanStatus(Enum):
    """Scan status enumeration."""

    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass
class ScanResult:
    """Scan result container."""

    scan_type: ScanType
    status: ScanStatus
    items: List[Union[FileInfo, DuplicateGroup]]
    progress: ScanProgress
    error: Optional[str] = None


class ScannerService:
    """Background service for file scanning."""

    def __init__(self):
        """Initialize the scanner service."""
        self._scanner = FileScanner()
        self._thread: Optional[threading.Thread] = None
        self._status = ScanStatus.IDLE
        self._current_scan_type: Optional[ScanType] = None
        self._results: List[Union[FileInfo, DuplicateGroup]] = []
        self._error: Optional[str] = None

        # Callbacks
        self._on_progress: Optional[Callable[[ScanProgress], None]] = None
        self._on_result: Optional[Callable[[Union[FileInfo, DuplicateGroup]], None]] = None
        self._on_complete: Optional[Callable[[ScanResult], None]] = None

    @property
    def status(self) -> ScanStatus:
        """Get current scan status."""
        return self._status

    @property
    def is_scanning(self) -> bool:
        """Check if a scan is in progress."""
        return self._status == ScanStatus.RUNNING

    @property
    def progress(self) -> ScanProgress:
        """Get current scan progress."""
        return self._scanner.progress

    @property
    def results(self) -> List[Union[FileInfo, DuplicateGroup]]:
        """Get current scan results."""
        return self._results.copy()

    def set_callbacks(
        self,
        on_progress: Optional[Callable[[ScanProgress], None]] = None,
        on_result: Optional[Callable[[Union[FileInfo, DuplicateGroup]], None]] = None,
        on_complete: Optional[Callable[[ScanResult], None]] = None,
    ):
        """
        Set scan callbacks.

        Args:
            on_progress: Called with progress updates
            on_result: Called for each result found
            on_complete: Called when scan completes
        """
        self._on_progress = on_progress
        self._on_result = on_result
        self._on_complete = on_complete

    def scan_large_files(
        self,
        paths: List[str],
        min_size_mb: int = 100,
        file_types: Optional[List[str]] = None,
        include_hidden: bool = False,
    ):
        """
        Start scanning for large files.

        Args:
            paths: Directories to scan
            min_size_mb: Minimum file size in MB
            file_types: Optional file extension filter
            include_hidden: Include hidden files
        """
        if self._status == ScanStatus.RUNNING:
            raise RuntimeError("A scan is already in progress")

        self._start_scan(
            ScanType.LARGE_FILES,
            lambda: self._scanner.scan_large_files(
                paths, min_size_mb, file_types, include_hidden
            ),
        )

    def scan_old_files(
        self,
        paths: List[str],
        days_unused: int = 365,
        min_size_mb: int = 10,
        include_hidden: bool = False,
    ):
        """
        Start scanning for old unused files.

        Args:
            paths: Directories to scan
            days_unused: Days since last access
            min_size_mb: Minimum file size in MB
            include_hidden: Include hidden files
        """
        if self._status == ScanStatus.RUNNING:
            raise RuntimeError("A scan is already in progress")

        self._start_scan(
            ScanType.OLD_FILES,
            lambda: self._scanner.scan_old_files(
                paths, days_unused, min_size_mb, include_hidden
            ),
        )

    def scan_duplicate_files(
        self,
        paths: List[str],
        min_size_mb: float = 1,
        include_hidden: bool = False,
    ):
        """
        Start scanning for duplicate files.

        Args:
            paths: Directories to scan
            min_size_mb: Minimum file size in MB
            include_hidden: Include hidden files
        """
        if self._status == ScanStatus.RUNNING:
            raise RuntimeError("A scan is already in progress")

        self._start_scan(
            ScanType.DUPLICATE_FILES,
            lambda: self._scanner.scan_duplicate_files(
                paths, min_size_mb, include_hidden
            ),
        )

    def _start_scan(self, scan_type: ScanType, scan_func: Callable):
        """Start a scan in background thread."""
        self._status = ScanStatus.RUNNING
        self._current_scan_type = scan_type
        self._results = []
        self._error = None

        # Set progress callback
        self._scanner.set_progress_callback(self._handle_progress)

        # Start thread
        self._thread = threading.Thread(
            target=self._scan_thread,
            args=(scan_func,),
            daemon=True,
        )
        self._thread.start()

    def _scan_thread(self, scan_func: Callable):
        """Background scanning thread."""
        try:
            for item in scan_func():
                if self._scanner.is_cancelled:
                    break

                self._results.append(item)

                if self._on_result:
                    try:
                        self._on_result(item)
                    except Exception:
                        pass

            # Determine final status
            if self._scanner.is_cancelled:
                self._status = ScanStatus.CANCELLED
            else:
                self._status = ScanStatus.COMPLETED

        except Exception as e:
            self._error = str(e)
            self._status = ScanStatus.ERROR

        finally:
            # Call completion callback
            if self._on_complete:
                result = ScanResult(
                    scan_type=self._current_scan_type,
                    status=self._status,
                    items=self._results,
                    progress=self._scanner.progress,
                    error=self._error,
                )
                try:
                    self._on_complete(result)
                except Exception:
                    pass

    def _handle_progress(self, progress: ScanProgress):
        """Handle progress updates from scanner."""
        if self._on_progress:
            try:
                self._on_progress(progress)
            except Exception:
                pass

    def cancel(self):
        """Cancel the current scan."""
        if self._status == ScanStatus.RUNNING:
            self._scanner.cancel_scan()

    def wait_for_completion(self, timeout: Optional[float] = None) -> ScanResult:
        """
        Wait for scan to complete.

        Args:
            timeout: Maximum time to wait in seconds

        Returns:
            ScanResult with final status and results
        """
        if self._thread:
            self._thread.join(timeout=timeout)

        return ScanResult(
            scan_type=self._current_scan_type or ScanType.LARGE_FILES,
            status=self._status,
            items=self._results,
            progress=self._scanner.progress,
            error=self._error,
        )

    def reset(self):
        """Reset service state for a new scan."""
        if self._status == ScanStatus.RUNNING:
            self.cancel()
            if self._thread:
                self._thread.join(timeout=2.0)

        self._status = ScanStatus.IDLE
        self._results = []
        self._error = None
        self._scanner.reset()


# Singleton instance
_scanner_service: Optional[ScannerService] = None


def get_scanner_service() -> ScannerService:
    """
    Get the singleton ScannerService instance.

    Returns:
        ScannerService instance
    """
    global _scanner_service
    if _scanner_service is None:
        _scanner_service = ScannerService()
    return _scanner_service
