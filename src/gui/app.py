"""Main application window."""

import customtkinter as ctk
from typing import Dict, Optional

try:
    import darkdetect
    HAS_DARKDETECT = True
except ImportError:
    HAS_DARKDETECT = False

from src.gui.sidebar import Sidebar
from src.gui.views import (
    DashboardView,
    MonitorView,
    ProcessView,
    ScannerView,
    StartupView,
    SettingsView,
)
from src.services.monitor_service import get_monitor_service


class PerformanceMonitorApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        # Window configuration
        self.title("Performance Monitor")
        self.geometry("1200x800")
        self.minsize(900, 600)

        # Set up theme
        self._setup_theme()

        # Create layout
        self._create_layout()

        # Initialize monitor service
        self._monitor_service = get_monitor_service()

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

        # Start with dashboard
        self._show_view("dashboard")

    def _setup_theme(self):
        """Configure application theme."""
        # Auto-detect system theme
        if HAS_DARKDETECT:
            mode = "dark" if darkdetect.isDark() else "light"
        else:
            mode = "dark"

        ctk.set_appearance_mode(mode)
        ctk.set_default_color_theme("blue")

    def _create_layout(self):
        """Create the main layout."""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self._sidebar = Sidebar(self, on_navigate=self._on_nav_change, width=200)
        self._sidebar.grid(row=0, column=0, sticky="nsw")

        # Content frame
        self._content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._content_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self._content_frame.grid_columnconfigure(0, weight=1)
        self._content_frame.grid_rowconfigure(0, weight=1)

        # Initialize views (lazy loading - only create when first shown)
        self._views: Dict[str, Optional[ctk.CTkFrame]] = {
            "dashboard": None,
            "monitor": None,
            "processes": None,
            "scanner": None,
            "startup": None,
            "settings": None,
        }

        self._view_classes = {
            "dashboard": DashboardView,
            "monitor": MonitorView,
            "processes": ProcessView,
            "scanner": ScannerView,
            "startup": StartupView,
            "settings": SettingsView,
        }

        self._current_view: Optional[str] = None

    def _get_or_create_view(self, view_name: str) -> ctk.CTkFrame:
        """Get or create a view by name."""
        if self._views[view_name] is None:
            view_class = self._view_classes[view_name]
            self._views[view_name] = view_class(self._content_frame)
        return self._views[view_name]

    def _on_nav_change(self, view_name: str):
        """Handle navigation changes."""
        self._show_view(view_name)

    def _show_view(self, view_name: str):
        """Show the selected view."""
        if view_name == self._current_view:
            return

        # Hide current view
        if self._current_view and self._views[self._current_view]:
            self._views[self._current_view].pack_forget()
            self._views[self._current_view].on_hide()

        # Get or create and show new view
        view = self._get_or_create_view(view_name)
        view.pack(fill="both", expand=True)
        view.on_show()

        # Update sidebar selection
        self._sidebar.select(view_name)
        self._current_view = view_name

    def _on_closing(self):
        """Handle window close."""
        # Stop monitor service
        if self._monitor_service:
            self._monitor_service.stop()

        # Hide all views
        for view_name, view in self._views.items():
            if view:
                view.on_hide()

        self.destroy()


def main():
    """Application entry point."""
    app = PerformanceMonitorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
