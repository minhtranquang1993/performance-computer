"""File scanning module for finding large, old, and duplicate files."""

import os
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable, Generator, List, Optional, Dict, Set
from collections import defaultdict

try:
    import xxhash

    HASH_AVAILABLE = True
except ImportError:
    import hashlib

    HASH_AVAILABLE = False

from .platform_utils import PlatformUtils


class ScanType(Enum):
    """Types of file scans."""

    LARGE_FILES = "large_files"
    OLD_FILES = "old_files"
    DUPLICATE_FILES = "duplicate_files"


@dataclass
class FileInfo:
    """File information data class."""

    path: str
    name: str
    size: int
    created_time: float
    modified_time: float
    accessed_time: float
    is_hidden: bool
    file_hash: Optional[str] = None


@dataclass
class DuplicateGroup:
    """Group of duplicate files."""

    hash: str
    size: int
    files: List[FileInfo] = field(default_factory=list)

    @property
    def potential_savings(self) -> int:
        """Calculate potential space savings."""
        if len(self.files) <= 1:
            return 0
        return self.size * (len(self.files) - 1)

    @property
    def count(self) -> int:
        """Number of duplicate files."""
        return len(self.files)


@dataclass
class ScanProgress:
    """Scan progress information."""

    files_scanned: int = 0
    total_files: int = 0
    current_file: str = ""
    bytes_scanned: int = 0
    duplicates_found: int = 0
    large_files_found: int = 0
    old_files_found: int = 0


class FileScanner:
    """Scan filesystem for large, old, and duplicate files."""

    # Default exclusions
    EXCLUDED_DIRS = {
        # Windows
        "$Recycle.Bin",
        "System Volume Information",
        "Windows",
        "ProgramData",
        "Program Files",
        "Program Files (x86)",
        # macOS
        ".Trash",
        "Library",
        ".Spotlight-V100",
        ".fseventsd",
        # Common
        "node_modules",
        ".git",
        ".svn",
        "__pycache__",
        ".venv",
        "venv",
    }

    EXCLUDED_EXTENSIONS = {
        ".sys",
        ".dll",
        ".exe",
        ".msi",
        ".cab",
    }

    def __init__(self):
        """Initialize the file scanner."""
        self._cancelled = False
        self._progress = ScanProgress()
        self._progress_callback: Optional[Callable[[ScanProgress], None]] = None

    def set_progress_callback(self, callback: Callable[[ScanProgress], None]):
        """Set callback for progress updates."""
        self._progress_callback = callback

    def cancel_scan(self):
        """Cancel ongoing scan."""
        self._cancelled = True

    def reset(self):
        """Reset scanner state."""
        self._cancelled = False
        self._progress = ScanProgress()

    def _update_progress(self, current_file: str = ""):
        """Update and report progress."""
        if current_file:
            self._progress.current_file = current_file
        if self._progress_callback:
            self._progress_callback(self._progress)

    def _should_skip_dir(self, dir_path: Path) -> bool:
        """Check if directory should be skipped."""
        name = dir_path.name

        # Skip hidden directories
        if name.startswith(".") and name not in [".", ".."]:
            return True

        # Skip excluded directories
        if name in self.EXCLUDED_DIRS:
            return True

        return False

    def _get_file_info(self, filepath: Path) -> Optional[FileInfo]:
        """Get file information safely."""
        try:
            stat = filepath.stat()
            return FileInfo(
                path=str(filepath),
                name=filepath.name,
                size=stat.st_size,
                created_time=stat.st_ctime,
                modified_time=stat.st_mtime,
                accessed_time=stat.st_atime,
                is_hidden=PlatformUtils.is_file_hidden(filepath),
            )
        except (OSError, PermissionError):
            return None

    def _walk_directory(
        self, path: Path, include_hidden: bool = False
    ) -> Generator[Path, None, None]:
        """
        Walk directory tree yielding file paths.

        Args:
            path: Root directory to scan
            include_hidden: Include hidden files/directories

        Yields:
            Path objects for each file
        """
        try:
            for entry in os.scandir(path):
                if self._cancelled:
                    return

                try:
                    if entry.is_dir(follow_symlinks=False):
                        dir_path = Path(entry.path)

                        # Skip excluded directories
                        if self._should_skip_dir(dir_path):
                            continue

                        # Skip hidden directories if not included
                        if not include_hidden and entry.name.startswith("."):
                            continue

                        # Recurse into subdirectory
                        yield from self._walk_directory(dir_path, include_hidden)

                    elif entry.is_file(follow_symlinks=False):
                        # Skip hidden files if not included
                        if not include_hidden and entry.name.startswith("."):
                            continue

                        yield Path(entry.path)

                except (PermissionError, OSError):
                    continue

        except (PermissionError, OSError):
            pass

    def scan_large_files(
        self,
        paths: List[str],
        min_size_mb: int = 100,
        file_types: Optional[List[str]] = None,
        include_hidden: bool = False,
    ) -> Generator[FileInfo, None, None]:
        """
        Scan for files larger than min_size_mb.

        Args:
            paths: List of directories to scan
            min_size_mb: Minimum file size in MB
            file_types: Optional list of extensions to include (e.g., ['.mp4', '.zip'])
            include_hidden: Include hidden files

        Yields:
            FileInfo for each large file found
        """
        self.reset()
        min_size_bytes = min_size_mb * 1024 * 1024

        for scan_path in paths:
            if self._cancelled:
                break

            root_path = Path(scan_path)
            if not root_path.exists():
                continue

            for filepath in self._walk_directory(root_path, include_hidden):
                if self._cancelled:
                    break

                self._progress.files_scanned += 1
                self._update_progress(str(filepath))

                # Check extension filter
                if file_types:
                    if filepath.suffix.lower() not in [ext.lower() for ext in file_types]:
                        continue

                # Get file info
                file_info = self._get_file_info(filepath)
                if file_info and file_info.size >= min_size_bytes:
                    self._progress.large_files_found += 1
                    yield file_info

    def scan_old_files(
        self,
        paths: List[str],
        days_unused: int = 365,
        min_size_mb: int = 10,
        include_hidden: bool = False,
    ) -> Generator[FileInfo, None, None]:
        """
        Scan for files not accessed in days_unused days.

        Args:
            paths: List of directories to scan
            days_unused: Days since last access
            min_size_mb: Minimum file size in MB (to avoid noise)
            include_hidden: Include hidden files

        Yields:
            FileInfo for each old file found
        """
        self.reset()
        min_size_bytes = min_size_mb * 1024 * 1024
        cutoff_time = time.time() - (days_unused * 24 * 60 * 60)

        for scan_path in paths:
            if self._cancelled:
                break

            root_path = Path(scan_path)
            if not root_path.exists():
                continue

            for filepath in self._walk_directory(root_path, include_hidden):
                if self._cancelled:
                    break

                self._progress.files_scanned += 1
                self._update_progress(str(filepath))

                file_info = self._get_file_info(filepath)
                if file_info:
                    # Check size and access time
                    if file_info.size >= min_size_bytes and file_info.accessed_time < cutoff_time:
                        self._progress.old_files_found += 1
                        yield file_info

    def _hash_file(self, filepath: str, quick: bool = False) -> Optional[str]:
        """
        Hash file content.

        Args:
            filepath: Path to file
            quick: If True, hash only first 4KB

        Returns:
            Hash string or None on error
        """
        try:
            if HASH_AVAILABLE:
                hasher = xxhash.xxh64()
            else:
                hasher = hashlib.md5()

            with open(filepath, "rb") as f:
                if quick:
                    hasher.update(f.read(4096))
                else:
                    while chunk := f.read(65536):  # 64KB chunks
                        hasher.update(chunk)
                        if self._cancelled:
                            return None

            return hasher.hexdigest()

        except (OSError, PermissionError):
            return None

    def scan_duplicate_files(
        self,
        paths: List[str],
        min_size_mb: float = 1,
        include_hidden: bool = False,
    ) -> Generator[DuplicateGroup, None, None]:
        """
        Find duplicate files using multi-stage hashing.

        Strategy for performance:
        1. Group files by size
        2. For same-size files, hash first 4KB
        3. If partial hashes match, hash entire file

        Args:
            paths: List of directories to scan
            min_size_mb: Minimum file size in MB
            include_hidden: Include hidden files

        Yields:
            DuplicateGroup for each set of duplicates found
        """
        self.reset()
        min_size_bytes = int(min_size_mb * 1024 * 1024)

        # Stage 1: Group files by size
        size_groups: Dict[int, List[FileInfo]] = defaultdict(list)

        for scan_path in paths:
            if self._cancelled:
                break

            root_path = Path(scan_path)
            if not root_path.exists():
                continue

            for filepath in self._walk_directory(root_path, include_hidden):
                if self._cancelled:
                    break

                self._progress.files_scanned += 1
                self._update_progress(str(filepath))

                file_info = self._get_file_info(filepath)
                if file_info and file_info.size >= min_size_bytes:
                    size_groups[file_info.size].append(file_info)

        if self._cancelled:
            return

        # Stage 2 & 3: Hash files with same size
        for size, files in size_groups.items():
            if self._cancelled:
                break

            if len(files) < 2:
                continue

            # Stage 2: Quick hash (first 4KB)
            quick_hash_groups: Dict[str, List[FileInfo]] = defaultdict(list)
            for file_info in files:
                if self._cancelled:
                    break

                quick_hash = self._hash_file(file_info.path, quick=True)
                if quick_hash:
                    file_info.file_hash = quick_hash
                    quick_hash_groups[quick_hash].append(file_info)

            # Stage 3: Full hash for matching quick hashes
            for quick_hash, matching_files in quick_hash_groups.items():
                if self._cancelled:
                    break

                if len(matching_files) < 2:
                    continue

                # Full hash
                full_hash_groups: Dict[str, List[FileInfo]] = defaultdict(list)
                for file_info in matching_files:
                    if self._cancelled:
                        break

                    self._update_progress(file_info.path)
                    full_hash = self._hash_file(file_info.path, quick=False)
                    if full_hash:
                        file_info.file_hash = full_hash
                        full_hash_groups[full_hash].append(file_info)

                # Yield duplicate groups
                for full_hash, duplicates in full_hash_groups.items():
                    if len(duplicates) >= 2:
                        self._progress.duplicates_found += len(duplicates) - 1
                        yield DuplicateGroup(
                            hash=full_hash,
                            size=size,
                            files=duplicates,
                        )

    def calculate_folder_size(self, path: str) -> int:
        """
        Calculate total size of folder.

        Args:
            path: Folder path

        Returns:
            Total size in bytes
        """
        total_size = 0
        root_path = Path(path)

        if not root_path.exists():
            return 0

        for filepath in self._walk_directory(root_path, include_hidden=True):
            if self._cancelled:
                break

            try:
                total_size += filepath.stat().st_size
            except (OSError, PermissionError):
                continue

        return total_size

    def get_file_type_distribution(self, path: str) -> Dict[str, int]:
        """
        Get breakdown of disk usage by file type.

        Args:
            path: Directory to analyze

        Returns:
            Dictionary mapping extension to total size
        """
        distribution: Dict[str, int] = defaultdict(int)
        root_path = Path(path)

        if not root_path.exists():
            return {}

        for filepath in self._walk_directory(root_path, include_hidden=False):
            if self._cancelled:
                break

            try:
                size = filepath.stat().st_size
                ext = filepath.suffix.lower() or "(no extension)"
                distribution[ext] += size
            except (OSError, PermissionError):
                continue

        # Sort by size descending
        return dict(sorted(distribution.items(), key=lambda x: x[1], reverse=True))

    @property
    def progress(self) -> ScanProgress:
        """Get current scan progress."""
        return self._progress

    @property
    def is_cancelled(self) -> bool:
        """Check if scan was cancelled."""
        return self._cancelled
