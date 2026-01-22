"""Navigation sidebar component."""

import customtkinter as ctk
from typing import Callable, Optional


class SidebarButton(ctk.CTkButton):
    """Custom button for sidebar navigation."""

    def __init__(
        self,
        master,
        text: str,
        icon: str = "",
        command: Callable = None,
        **kwargs,
    ):
        super().__init__(
            master,
            text=f"  {icon}  {text}" if icon else f"  {text}",
            command=command,
            anchor="w",
            height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13),
            fg_color="transparent",
            text_color=("gray10", "gray90"),
            hover_color=("gray75", "gray25"),
            **kwargs,
        )
        self._is_selected = False

    def set_selected(self, selected: bool):
        """Set the selected state."""
        self._is_selected = selected
        if selected:
            self.configure(
                fg_color=("#3B82F6", "#1D4ED8"),
                text_color="white",
            )
        else:
            self.configure(
                fg_color="transparent",
                text_color=("gray10", "gray90"),
            )


class Sidebar(ctk.CTkFrame):
    """Navigation sidebar with menu items."""

    def __init__(
        self,
        master,
        on_navigate: Callable[[str], None],
        width: int = 200,
        **kwargs,
    ):
        """
        Initialize the sidebar.

        Args:
            master: Parent widget
            on_navigate: Callback when navigation item is clicked
            width: Sidebar width
        """
        super().__init__(master, width=width, corner_radius=0, **kwargs)

        self._on_navigate = on_navigate
        self._buttons: dict[str, SidebarButton] = {}
        self._current_view: Optional[str] = None

        self._setup_ui()

    def _setup_ui(self):
        """Create the sidebar UI."""
        # Prevent resizing
        self.grid_propagate(False)

        # App title
        title_frame = ctk.CTkFrame(self, fg_color="transparent")
        title_frame.pack(fill="x", padx=15, pady=(20, 30))

        title_label = ctk.CTkLabel(
            title_frame,
            text="Performance",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        title_label.pack(anchor="w")

        subtitle_label = ctk.CTkLabel(
            title_frame,
            text="Monitor",
            font=ctk.CTkFont(size=14),
            text_color="gray",
        )
        subtitle_label.pack(anchor="w")

        # Navigation items
        nav_items = [
            ("dashboard", "Dashboard", "📊"),
            ("monitor", "System Monitor", "💻"),
            ("processes", "Processes", "⚙️"),
            ("scanner", "File Scanner", "📁"),
            ("startup", "Startup Apps", "🚀"),
            ("settings", "Settings", "⚙️"),
        ]

        for view_id, label, icon in nav_items:
            btn = SidebarButton(
                self,
                text=label,
                icon=icon,
                command=lambda v=view_id: self._handle_click(v),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._buttons[view_id] = btn

        # Spacer
        spacer = ctk.CTkFrame(self, fg_color="transparent")
        spacer.pack(fill="both", expand=True)

        # Theme toggle at bottom
        self._theme_var = ctk.StringVar(value="dark")
        theme_frame = ctk.CTkFrame(self, fg_color="transparent")
        theme_frame.pack(fill="x", padx=15, pady=(10, 20))

        theme_label = ctk.CTkLabel(
            theme_frame,
            text="Theme",
            font=ctk.CTkFont(size=12),
        )
        theme_label.pack(side="left")

        theme_switch = ctk.CTkSwitch(
            theme_frame,
            text="",
            variable=self._theme_var,
            onvalue="dark",
            offvalue="light",
            command=self._toggle_theme,
            width=40,
        )
        theme_switch.pack(side="right")

        # Set initial theme based on system
        current_mode = ctk.get_appearance_mode()
        self._theme_var.set("dark" if current_mode == "Dark" else "light")

    def _handle_click(self, view_id: str):
        """Handle navigation button click."""
        if self._current_view == view_id:
            return

        self.select(view_id)
        self._on_navigate(view_id)

    def select(self, view_id: str):
        """
        Select a navigation item.

        Args:
            view_id: The view to select
        """
        # Deselect previous
        if self._current_view and self._current_view in self._buttons:
            self._buttons[self._current_view].set_selected(False)

        # Select new
        if view_id in self._buttons:
            self._buttons[view_id].set_selected(True)
            self._current_view = view_id

    def _toggle_theme(self):
        """Toggle between light and dark theme."""
        mode = "dark" if self._theme_var.get() == "dark" else "light"
        ctk.set_appearance_mode(mode)

    def get_current_view(self) -> Optional[str]:
        """Get the currently selected view."""
        return self._current_view
