"""Startup programs manager for Windows and macOS."""

import sys
import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional
from abc import ABC, abstractmethod


@dataclass
class StartupItem:
    """Startup program information."""

    name: str
    path: str
    enabled: bool
    location: str  # Registry key (Windows) or plist path (macOS)
    startup_type: str  # 'user' or 'system'
    description: Optional[str] = None


class BaseStartupManager(ABC):
    """Abstract base class for startup management."""

    @abstractmethod
    def get_startup_items(self) -> List[StartupItem]:
        """Get all startup programs."""
        pass

    @abstractmethod
    def enable_startup_item(self, item: StartupItem) -> tuple:
        """Enable a startup item."""
        pass

    @abstractmethod
    def disable_startup_item(self, item: StartupItem) -> tuple:
        """Disable a startup item."""
        pass

    @abstractmethod
    def delete_startup_item(self, item: StartupItem) -> tuple:
        """Delete a startup item."""
        pass

    @abstractmethod
    def add_startup_item(self, name: str, path: str) -> tuple:
        """Add a new startup item."""
        pass


class WindowsStartupManager(BaseStartupManager):
    """Startup manager for Windows."""

    # Registry paths
    USER_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
    SYSTEM_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

    def __init__(self):
        """Initialize Windows startup manager."""
        if sys.platform != "win32":
            raise RuntimeError("WindowsStartupManager only works on Windows")

        import winreg

        self.winreg = winreg

    def _get_startup_folder(self, all_users: bool = False) -> Path:
        """Get startup folder path."""
        if all_users:
            base = os.environ.get("PROGRAMDATA", "C:\\ProgramData")
            return Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        else:
            base = os.environ.get("APPDATA", "")
            return Path(base) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"

    def _get_registry_items(self, hkey, path: str, startup_type: str) -> List[StartupItem]:
        """Get startup items from a registry key."""
        items = []
        try:
            key = self.winreg.OpenKey(hkey, path, 0, self.winreg.KEY_READ)
            i = 0
            while True:
                try:
                    name, value, _ = self.winreg.EnumValue(key, i)
                    items.append(
                        StartupItem(
                            name=name,
                            path=value,
                            enabled=True,
                            location=f"Registry: {path}",
                            startup_type=startup_type,
                        )
                    )
                    i += 1
                except OSError:
                    break
            self.winreg.CloseKey(key)
        except OSError:
            pass
        return items

    def _get_startup_folder_items(self, folder: Path, startup_type: str) -> List[StartupItem]:
        """Get startup items from startup folder."""
        items = []
        if not folder.exists():
            return items

        for item in folder.iterdir():
            if item.suffix.lower() in [".lnk", ".url", ".bat", ".cmd"]:
                # For .lnk files, we would need to parse them to get target
                # For simplicity, we just record the shortcut path
                items.append(
                    StartupItem(
                        name=item.stem,
                        path=str(item),
                        enabled=True,
                        location=f"Folder: {folder}",
                        startup_type=startup_type,
                    )
                )
        return items

    def get_startup_items(self) -> List[StartupItem]:
        """Get all Windows startup programs."""
        items = []

        # User registry items
        items.extend(
            self._get_registry_items(
                self.winreg.HKEY_CURRENT_USER, self.USER_RUN_KEY, "user"
            )
        )

        # System registry items (requires admin for modification)
        items.extend(
            self._get_registry_items(
                self.winreg.HKEY_LOCAL_MACHINE, self.SYSTEM_RUN_KEY, "system"
            )
        )

        # User startup folder
        items.extend(
            self._get_startup_folder_items(self._get_startup_folder(False), "user")
        )

        # All users startup folder
        items.extend(
            self._get_startup_folder_items(self._get_startup_folder(True), "system")
        )

        return items

    def enable_startup_item(self, item: StartupItem) -> tuple:
        """Enable a startup item (re-add to registry)."""
        # This would require storing disabled items somewhere
        return False, "Enable not implemented for Windows registry items"

    def disable_startup_item(self, item: StartupItem) -> tuple:
        """Disable a startup item by removing from registry."""
        if "Registry" in item.location:
            return self._remove_registry_item(item)
        else:
            # For folder items, we could rename the file
            return False, "Disable not implemented for startup folder items"

    def _remove_registry_item(self, item: StartupItem) -> tuple:
        """Remove item from registry."""
        try:
            if item.startup_type == "user":
                hkey = self.winreg.HKEY_CURRENT_USER
            else:
                hkey = self.winreg.HKEY_LOCAL_MACHINE

            key = self.winreg.OpenKey(hkey, self.USER_RUN_KEY, 0, self.winreg.KEY_SET_VALUE)
            self.winreg.DeleteValue(key, item.name)
            self.winreg.CloseKey(key)
            return True, f"Removed '{item.name}' from startup"
        except OSError as e:
            return False, f"Failed to remove: {str(e)}"

    def delete_startup_item(self, item: StartupItem) -> tuple:
        """Delete a startup item."""
        if "Registry" in item.location:
            return self._remove_registry_item(item)
        elif "Folder" in item.location:
            try:
                Path(item.path).unlink()
                return True, f"Deleted '{item.name}' from startup folder"
            except OSError as e:
                return False, f"Failed to delete: {str(e)}"
        return False, "Unknown item location"

    def add_startup_item(self, name: str, path: str) -> tuple:
        """Add a new startup item to registry."""
        try:
            key = self.winreg.OpenKey(
                self.winreg.HKEY_CURRENT_USER,
                self.USER_RUN_KEY,
                0,
                self.winreg.KEY_SET_VALUE,
            )
            self.winreg.SetValueEx(key, name, 0, self.winreg.REG_SZ, path)
            self.winreg.CloseKey(key)
            return True, f"Added '{name}' to startup"
        except OSError as e:
            return False, f"Failed to add: {str(e)}"


class MacOSStartupManager(BaseStartupManager):
    """Startup manager for macOS."""

    def __init__(self):
        """Initialize macOS startup manager."""
        if sys.platform != "darwin":
            raise RuntimeError("MacOSStartupManager only works on macOS")

    def _get_launch_agents_dirs(self) -> List[tuple]:
        """Get LaunchAgents directories."""
        return [
            (Path.home() / "Library" / "LaunchAgents", "user"),
            (Path("/Library/LaunchAgents"), "system"),
        ]

    def _parse_plist(self, plist_path: Path) -> Optional[dict]:
        """Parse a plist file."""
        try:
            import plistlib

            with open(plist_path, "rb") as f:
                return plistlib.load(f)
        except Exception:
            return None

    def get_startup_items(self) -> List[StartupItem]:
        """Get all macOS startup programs (LaunchAgents)."""
        items = []

        for folder, startup_type in self._get_launch_agents_dirs():
            if not folder.exists():
                continue

            for plist_file in folder.glob("*.plist"):
                plist = self._parse_plist(plist_file)
                if not plist:
                    continue

                # Get program path
                program = plist.get("Program")
                if not program:
                    program_args = plist.get("ProgramArguments", [])
                    program = program_args[0] if program_args else ""

                # Check if disabled
                disabled = plist.get("Disabled", False)

                items.append(
                    StartupItem(
                        name=plist.get("Label", plist_file.stem),
                        path=program,
                        enabled=not disabled,
                        location=str(plist_file),
                        startup_type=startup_type,
                        description=plist.get("Description"),
                    )
                )

        return items

    def enable_startup_item(self, item: StartupItem) -> tuple:
        """Enable a LaunchAgent."""
        return self._set_disabled_state(item, False)

    def disable_startup_item(self, item: StartupItem) -> tuple:
        """Disable a LaunchAgent."""
        return self._set_disabled_state(item, True)

    def _set_disabled_state(self, item: StartupItem, disabled: bool) -> tuple:
        """Set the Disabled state in a plist."""
        try:
            import plistlib

            plist_path = Path(item.location)
            if not plist_path.exists():
                return False, "Plist file not found"

            # Read plist
            with open(plist_path, "rb") as f:
                plist = plistlib.load(f)

            # Update disabled state
            plist["Disabled"] = disabled

            # Write back
            with open(plist_path, "wb") as f:
                plistlib.dump(plist, f)

            action = "disabled" if disabled else "enabled"
            return True, f"'{item.name}' {action}"

        except PermissionError:
            return False, "Permission denied. Try running with sudo."
        except Exception as e:
            return False, f"Error: {str(e)}"

    def delete_startup_item(self, item: StartupItem) -> tuple:
        """Delete a LaunchAgent plist."""
        try:
            plist_path = Path(item.location)
            if plist_path.exists():
                plist_path.unlink()
                return True, f"Deleted '{item.name}'"
            return False, "Plist file not found"
        except PermissionError:
            return False, "Permission denied"
        except Exception as e:
            return False, f"Error: {str(e)}"

    def add_startup_item(self, name: str, path: str) -> tuple:
        """Create a new LaunchAgent plist."""
        try:
            import plistlib

            # Create plist content
            plist = {
                "Label": name,
                "ProgramArguments": [path],
                "RunAtLoad": True,
            }

            # Write to user LaunchAgents
            plist_path = Path.home() / "Library" / "LaunchAgents" / f"{name}.plist"
            plist_path.parent.mkdir(parents=True, exist_ok=True)

            with open(plist_path, "wb") as f:
                plistlib.dump(plist, f)

            return True, f"Created LaunchAgent for '{name}'"

        except Exception as e:
            return False, f"Error: {str(e)}"


class StartupManager:
    """Cross-platform startup manager factory."""

    _instance: Optional[BaseStartupManager] = None

    @classmethod
    def get_manager(cls) -> BaseStartupManager:
        """Get the appropriate startup manager for the current platform."""
        if cls._instance is None:
            if sys.platform == "win32":
                cls._instance = WindowsStartupManager()
            elif sys.platform == "darwin":
                cls._instance = MacOSStartupManager()
            else:
                raise NotImplementedError(f"Startup manager not implemented for {sys.platform}")
        return cls._instance

    @classmethod
    def get_startup_items(cls) -> List[StartupItem]:
        """Get all startup items."""
        return cls.get_manager().get_startup_items()

    @classmethod
    def enable_item(cls, item: StartupItem) -> tuple:
        """Enable a startup item."""
        return cls.get_manager().enable_startup_item(item)

    @classmethod
    def disable_item(cls, item: StartupItem) -> tuple:
        """Disable a startup item."""
        return cls.get_manager().disable_startup_item(item)

    @classmethod
    def delete_item(cls, item: StartupItem) -> tuple:
        """Delete a startup item."""
        return cls.get_manager().delete_startup_item(item)

    @classmethod
    def add_item(cls, name: str, path: str) -> tuple:
        """Add a new startup item."""
        return cls.get_manager().add_startup_item(name, path)
