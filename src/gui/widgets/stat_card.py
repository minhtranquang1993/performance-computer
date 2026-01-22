"""Stat card widget for displaying metrics."""

import customtkinter as ctk
from typing import Optional


class StatCard(ctk.CTkFrame):
    """A card widget for displaying a single statistic."""

    def __init__(
        self,
        master,
        title: str,
        value: str = "0",
        subtitle: str = "",
        icon: Optional[str] = None,
        color: str = "#3B82F6",  # Blue
        **kwargs,
    ):
        """
        Initialize the stat card.

        Args:
            master: Parent widget
            title: Card title (e.g., "CPU Usage")
            value: Main value to display (e.g., "45%")
            subtitle: Additional info (e.g., "2.4 GHz")
            icon: Optional icon character or emoji
            color: Accent color for the card
        """
        super().__init__(master, **kwargs)

        self._title = title
        self._value = value
        self._subtitle = subtitle
        self._color = color

        self._setup_ui(icon)

    def _setup_ui(self, icon: Optional[str]):
        """Create the card UI."""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)

        # Icon (optional)
        if icon:
            self._icon_label = ctk.CTkLabel(
                self,
                text=icon,
                font=ctk.CTkFont(size=32),
                text_color=self._color,
            )
            self._icon_label.grid(row=0, column=0, rowspan=2, padx=(15, 10), pady=15)

        # Title
        self._title_label = ctk.CTkLabel(
            self,
            text=self._title,
            font=ctk.CTkFont(size=12),
            text_color="gray",
            anchor="w",
        )
        self._title_label.grid(
            row=0,
            column=1 if icon else 0,
            sticky="sw",
            padx=15,
            pady=(15, 0),
        )

        # Value
        self._value_label = ctk.CTkLabel(
            self,
            text=self._value,
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=self._color,
            anchor="w",
        )
        self._value_label.grid(
            row=1,
            column=1 if icon else 0,
            sticky="nw",
            padx=15,
            pady=(0, 5),
        )

        # Subtitle
        self._subtitle_label = ctk.CTkLabel(
            self,
            text=self._subtitle,
            font=ctk.CTkFont(size=11),
            text_color="gray",
            anchor="w",
        )
        self._subtitle_label.grid(
            row=2,
            column=1 if icon else 0,
            sticky="nw",
            padx=15,
            pady=(0, 15),
        )

    def set_value(self, value: str):
        """Update the displayed value."""
        self._value = value
        self._value_label.configure(text=value)

    def set_subtitle(self, subtitle: str):
        """Update the subtitle text."""
        self._subtitle = subtitle
        self._subtitle_label.configure(text=subtitle)

    def set_color(self, color: str):
        """Update the accent color."""
        self._color = color
        self._value_label.configure(text_color=color)
        if hasattr(self, "_icon_label"):
            self._icon_label.configure(text_color=color)

    def update_values(self, value: str, subtitle: str = None):
        """Update both value and optionally subtitle."""
        self.set_value(value)
        if subtitle is not None:
            self.set_subtitle(subtitle)
