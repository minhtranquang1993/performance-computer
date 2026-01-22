"""Startup programs manager view."""

import customtkinter as ctk
from typing import Optional, List
import sys

from .base_view import BaseView
from src.core.startup_manager import StartupManager, StartupItem


class StartupView(BaseView):
    """Startup programs manager view."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._startup_items: List[StartupItem] = []
        self._selected_item: Optional[StartupItem] = None

    def _setup_ui(self):
        """Set up the startup view UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))

        title = ctk.CTkLabel(
            header_frame,
            text="Startup Programs",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.pack(side="left")

        refresh_btn = ctk.CTkButton(
            header_frame,
            text="Refresh",
            width=80,
            command=self._load_startup_items,
        )
        refresh_btn.pack(side="right")

        # Main content
        content_frame = ctk.CTkFrame(self, fg_color="transparent")
        content_frame.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 10))
        content_frame.grid_columnconfigure(0, weight=1)
        content_frame.grid_rowconfigure(0, weight=1)

        # Items list
        list_card = self.create_card(content_frame)
        list_card.grid(row=0, column=0, sticky="nsew", pady=(0, 10))

        self._items_frame = ctk.CTkScrollableFrame(list_card, fg_color="transparent")
        self._items_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Details panel
        details_card = self.create_card(content_frame)
        details_card.grid(row=1, column=0, sticky="ew")

        self._setup_details_panel(details_card)

        # Actions
        actions_frame = ctk.CTkFrame(self, fg_color="transparent")
        actions_frame.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 20))

        self._disable_btn = ctk.CTkButton(
            actions_frame,
            text="Disable",
            fg_color="#F59E0B",
            hover_color="#D97706",
            command=self._disable_item,
            state="disabled",
        )
        self._disable_btn.pack(side="left", padx=(0, 10))

        self._delete_btn = ctk.CTkButton(
            actions_frame,
            text="Delete",
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=self._delete_item,
            state="disabled",
        )
        self._delete_btn.pack(side="left")

        # Platform warning
        if sys.platform not in ["win32", "darwin"]:
            warning = ctk.CTkLabel(
                actions_frame,
                text="Startup management not fully supported on this platform",
                text_color="#F59E0B",
            )
            warning.pack(side="right")

    def _setup_details_panel(self, parent):
        """Set up the details panel."""
        details_frame = ctk.CTkFrame(parent, fg_color="transparent")
        details_frame.pack(fill="x", padx=15, pady=15)

        self._detail_name = ctk.CTkLabel(
            details_frame,
            text="Select a startup item",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self._detail_name.pack(anchor="w")

        self._detail_path = ctk.CTkLabel(
            details_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            wraplength=600,
            justify="left",
        )
        self._detail_path.pack(anchor="w", pady=(5, 0))

        self._detail_info = ctk.CTkLabel(
            details_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._detail_info.pack(anchor="w", pady=(5, 0))

    def _on_show(self):
        """Load startup items when view is shown."""
        self._load_startup_items()

    def _load_startup_items(self):
        """Load all startup items."""
        # Clear existing
        for widget in self._items_frame.winfo_children():
            widget.destroy()

        try:
            self._startup_items = StartupManager.get_startup_items()
        except Exception as e:
            self._startup_items = []
            error_label = ctk.CTkLabel(
                self._items_frame,
                text=f"Error loading startup items: {e}",
                text_color="#EF4444",
            )
            error_label.pack(pady=20)
            return

        if not self._startup_items:
            empty_label = ctk.CTkLabel(
                self._items_frame,
                text="No startup items found",
                text_color="gray",
            )
            empty_label.pack(pady=20)
            return

        # Group by type
        user_items = [i for i in self._startup_items if i.startup_type == "user"]
        system_items = [i for i in self._startup_items if i.startup_type == "system"]

        if user_items:
            self._create_section("User Startup", user_items)

        if system_items:
            self._create_section("System Startup", system_items)

    def _create_section(self, title: str, items: List[StartupItem]):
        """Create a section for startup items."""
        header = ctk.CTkLabel(
            self._items_frame,
            text=title,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="gray",
        )
        header.pack(anchor="w", pady=(15, 5))

        for item in items:
            self._create_item_row(item)

    def _create_item_row(self, item: StartupItem):
        """Create a row for a startup item."""
        row = ctk.CTkFrame(self._items_frame)
        row.pack(fill="x", pady=2)
        row._item = item

        # Status indicator
        status_color = "#22C55E" if item.enabled else "#6B7280"
        status = ctk.CTkLabel(
            row,
            text="●",
            text_color=status_color,
            width=20,
        )
        status.pack(side="left", padx=5)

        # Name
        name_label = ctk.CTkLabel(
            row,
            text=item.name,
            font=ctk.CTkFont(weight="bold" if item.enabled else "normal"),
            anchor="w",
        )
        name_label.pack(side="left", padx=5, fill="x", expand=True)

        # Status text
        status_text = "Enabled" if item.enabled else "Disabled"
        status_label = ctk.CTkLabel(
            row,
            text=status_text,
            text_color=status_color,
            width=80,
        )
        status_label.pack(side="right", padx=5)

        # Type badge
        type_label = ctk.CTkLabel(
            row,
            text=item.startup_type.upper(),
            font=ctk.CTkFont(size=10),
            text_color="gray",
            width=60,
        )
        type_label.pack(side="right", padx=5)

        # Bind click
        for widget in [row, status, name_label, status_label, type_label]:
            widget.bind("<Button-1>", lambda e, i=item, r=row: self._on_item_click(i, r))

    def _on_item_click(self, item: StartupItem, row: ctk.CTkFrame):
        """Handle item selection."""
        # Deselect previous
        for widget in self._items_frame.winfo_children():
            if isinstance(widget, ctk.CTkFrame):
                widget.configure(fg_color="transparent")

        # Select new
        row.configure(fg_color=("#BFDBFE", "#1E3A5F"))
        self._selected_item = item

        # Update details
        self._detail_name.configure(text=item.name)
        self._detail_path.configure(text=f"Path: {item.path}")

        info_parts = [
            f"Type: {item.startup_type}",
            f"Status: {'Enabled' if item.enabled else 'Disabled'}",
            f"Location: {item.location}",
        ]
        if item.description:
            info_parts.append(f"Description: {item.description}")

        self._detail_info.configure(text=" | ".join(info_parts))

        # Enable buttons
        self._disable_btn.configure(
            state="normal",
            text="Disable" if item.enabled else "Enable",
        )
        self._delete_btn.configure(state="normal")

    def _disable_item(self):
        """Disable or enable the selected item."""
        if not self._selected_item:
            return

        try:
            if self._selected_item.enabled:
                success, message = StartupManager.disable_item(self._selected_item)
            else:
                success, message = StartupManager.enable_item(self._selected_item)

            if success:
                self._load_startup_items()
                self._detail_info.configure(text=message)
            else:
                self._detail_info.configure(text=f"Error: {message}")

        except Exception as e:
            self._detail_info.configure(text=f"Error: {e}")

    def _delete_item(self):
        """Delete the selected item."""
        if not self._selected_item:
            return

        # Confirm deletion
        confirm = ctk.CTkInputDialog(
            text=f"Type 'DELETE' to confirm removing '{self._selected_item.name}' from startup",
            title="Confirm Delete",
        )
        result = confirm.get_input()

        if result != "DELETE":
            return

        try:
            success, message = StartupManager.delete_item(self._selected_item)

            if success:
                self._selected_item = None
                self._disable_btn.configure(state="disabled")
                self._delete_btn.configure(state="disabled")
                self._load_startup_items()
                self._detail_name.configure(text="Item deleted")
                self._detail_path.configure(text="")
                self._detail_info.configure(text=message)
            else:
                self._detail_info.configure(text=f"Error: {message}")

        except Exception as e:
            self._detail_info.configure(text=f"Error: {e}")
