"""Cross-platform utility functions."""

import sys
import os
import platform
from pathlib import Path
from typing import Optional, Dict, Any

try:
    import appdirs
except ImportError:
    appdirs = None


class PlatformUtils:
    """Cross-platform utility functions."""

    WINDOWS = "win32"
    MACOS = "darwin"
    LINUX = "linux"

    APP_NAME = "PerformanceMonitor"
    APP_AUTHOR = "PerformanceMonitor"

    @staticmethod
    def get_platform() -> str:
        """Get current platform identifier."""
        return sys.platform

    @staticmethod
    def is_windows() -> bool:
        """Check if running on Windows."""
        return sys.platform == "win32"

    @staticmethod
    def is_macos() -> bool:
        """Check if running on macOS."""
        return sys.platform == "darwin"

    @staticmethod
    def is_linux() -> bool:
        """Check if running on Linux."""
        return sys.platform.startswith("linux")

    @classmethod
    def get_app_data_dir(cls) -> Path:
        """
        Get platform-appropriate app data directory.

        Returns:
            Path to app data directory
        """
        if appdirs:
            return Path(appdirs.user_data_dir(cls.APP_NAME, cls.APP_AUTHOR))

        # Fallback if appdirs not available
        if cls.is_windows():
            base = os.environ.get("APPDATA", Path.home())
            return Path(base) / cls.APP_NAME
        elif cls.is_macos():
            return Path.home() / "Library" / "Application Support" / cls.APP_NAME
        else:
            return Path.home() / f".{cls.APP_NAME.lower()}"

    @classmethod
    def get_config_dir(cls) -> Path:
        """
        Get platform-appropriate config directory.

        Returns:
            Path to config directory
        """
        if appdirs:
            return Path(appdirs.user_config_dir(cls.APP_NAME, cls.APP_AUTHOR))

        return cls.get_app_data_dir() / "config"

    @classmethod
    def get_cache_dir(cls) -> Path:
        """
        Get platform-appropriate cache directory.

        Returns:
            Path to cache directory
        """
        if appdirs:
            return Path(appdirs.user_cache_dir(cls.APP_NAME, cls.APP_AUTHOR))

        return cls.get_app_data_dir() / "cache"

    @staticmethod
    def is_file_hidden(filepath: Path) -> bool:
        """
        Check if file is hidden (platform-specific).

        Args:
            filepath: Path to check

        Returns:
            True if file is hidden
        """
        if PlatformUtils.is_windows():
            try:
                import ctypes

                attrs = ctypes.windll.kernel32.GetFileAttributesW(str(filepath))
                if attrs == -1:
                    return False
                return bool(attrs & 0x2)  # FILE_ATTRIBUTE_HIDDEN
            except Exception:
                return False
        else:
            # Unix-like: hidden files start with dot
            return filepath.name.startswith(".")

    @staticmethod
    def get_os_info() -> Dict[str, Any]:
        """
        Get detailed OS information.

        Returns:
            Dictionary with OS details
        """
        info = {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "python_version": platform.python_version(),
        }

        if PlatformUtils.is_windows():
            info["windows_edition"] = platform.win32_edition() if hasattr(platform, "win32_edition") else "Unknown"
        elif PlatformUtils.is_macos():
            info["mac_version"] = platform.mac_ver()[0]

        return info

    @staticmethod
    def is_admin() -> bool:
        """
        Check if running with admin/root privileges.

        Returns:
            True if running as admin/root
        """
        if PlatformUtils.is_windows():
            try:
                import ctypes

                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            except Exception:
                return False
        else:
            return os.geteuid() == 0

    @staticmethod
    def get_home_dir() -> Path:
        """Get user's home directory."""
        return Path.home()

    @staticmethod
    def get_temp_dir() -> Path:
        """Get system temp directory."""
        import tempfile

        return Path(tempfile.gettempdir())

    @staticmethod
    def get_downloads_dir() -> Path:
        """Get user's Downloads directory."""
        home = Path.home()

        if PlatformUtils.is_windows():
            # Try to get from registry
            try:
                import winreg

                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
                )
                downloads, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
                winreg.CloseKey(key)
                return Path(downloads)
            except Exception:
                pass

        return home / "Downloads"

    @staticmethod
    def get_documents_dir() -> Path:
        """Get user's Documents directory."""
        home = Path.home()

        if PlatformUtils.is_windows():
            try:
                import winreg

                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders",
                )
                docs, _ = winreg.QueryValueEx(key, "Personal")
                winreg.CloseKey(key)
                return Path(docs)
            except Exception:
                pass

        return home / "Documents"

    @staticmethod
    def get_common_scan_paths() -> list:
        """
        Get common paths to scan for files.

        Returns:
            List of Path objects for common directories
        """
        paths = [
            PlatformUtils.get_home_dir(),
            PlatformUtils.get_downloads_dir(),
            PlatformUtils.get_documents_dir(),
        ]

        if PlatformUtils.is_windows():
            # Add common Windows paths
            for drive in ["C:", "D:", "E:", "F:"]:
                drive_path = Path(f"{drive}\\")
                if drive_path.exists():
                    paths.append(drive_path)
        elif PlatformUtils.is_macos():
            paths.append(Path("/Applications"))

        return [p for p in paths if p.exists()]

    @staticmethod
    def ensure_dir(path: Path) -> Path:
        """
        Ensure directory exists, create if not.

        Args:
            path: Directory path

        Returns:
            The path (created if needed)
        """
        path.mkdir(parents=True, exist_ok=True)
        return path
