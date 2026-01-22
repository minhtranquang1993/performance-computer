"""Settings view."""

import customtkinter as ctk
import json
from pathlib import Path
from typing import Optional

from .base_view import BaseView
from src.core.platform_utils import PlatformUtils


class SettingsView(BaseView):
    """Application settings view."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._settings = {}
        self._settings_file = PlatformUtils.get_config_dir() / "settings.json"

    def _setup_ui(self):
        """Set up the settings view UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)

        # Title
        title = ctk.CTkLabel(
            self,
            text="Settings",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.grid(row=0, column=0, sticky="w", padx=20, pady=(20, 10))

        # Appearance section
        appearance_card = self.create_card(self)
        appearance_card.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        self._setup_appearance_section(appearance_card)

        # Monitoring section
        monitoring_card = self.create_card(self)
        monitoring_card.grid(row=2, column=0, sticky="ew", padx=20, pady=10)
        self._setup_monitoring_section(monitoring_card)

        # Scanner section
        scanner_card = self.create_card(self)
        scanner_card.grid(row=3, column=0, sticky="ew", padx=20, pady=10)
        self._setup_scanner_section(scanner_card)

        # About section
        about_card = self.create_card(self)
        about_card.grid(row=4, column=0, sticky="ew", padx=20, pady=10)
        self._setup_about_section(about_card)

        # Load settings
        self._load_settings()

    def _setup_appearance_section(self, parent):
        """Set up appearance settings."""
        ctk.CTkLabel(
            parent,
            text="Appearance",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(15, 10))

        options_frame = ctk.CTkFrame(parent, fg_color="transparent")
        options_frame.pack(fill="x", padx=15, pady=(0, 15))

        # Theme
        theme_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        theme_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(theme_frame, text="Theme:").pack(side="left")

        self._theme_var = ctk.StringVar(value=ctk.get_appearance_mode())
        theme_menu = ctk.CTkOptionMenu(
            theme_frame,
            values=["System", "Light", "Dark"],
            variable=self._theme_var,
            command=self._on_theme_change,
            width=150,
        )
        theme_menu.pack(side="right")

        # Color scheme
        color_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        color_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(color_frame, text="Color Scheme:").pack(side="left")

        self._color_var = ctk.StringVar(value="blue")
        color_menu = ctk.CTkOptionMenu(
            color_frame,
            values=["blue", "green", "dark-blue"],
            variable=self._color_var,
            command=self._on_color_change,
            width=150,
        )
        color_menu.pack(side="right")

    def _setup_monitoring_section(self, parent):
        """Set up monitoring settings."""
        ctk.CTkLabel(
            parent,
            text="Monitoring",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(15, 10))

        options_frame = ctk.CTkFrame(parent, fg_color="transparent")
        options_frame.pack(fill="x", padx=15, pady=(0, 15))

        # Update interval
        interval_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        interval_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(interval_frame, text="Update Interval:").pack(side="left")

        self._interval_var = ctk.StringVar(value="1 second")
        interval_menu = ctk.CTkOptionMenu(
            interval_frame,
            values=["0.5 seconds", "1 second", "2 seconds", "5 seconds"],
            variable=self._interval_var,
            command=self._on_interval_change,
            width=150,
        )
        interval_menu.pack(side="right")

        # Chart history
        history_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        history_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(history_frame, text="Chart History:").pack(side="left")

        self._history_var = ctk.StringVar(value="60 seconds")
        history_menu = ctk.CTkOptionMenu(
            history_frame,
            values=["30 seconds", "60 seconds", "120 seconds", "300 seconds"],
            variable=self._history_var,
            command=self._on_history_change,
            width=150,
        )
        history_menu.pack(side="right")

    def _setup_scanner_section(self, parent):
        """Set up scanner settings."""
        ctk.CTkLabel(
            parent,
            text="File Scanner",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(15, 10))

        options_frame = ctk.CTkFrame(parent, fg_color="transparent")
        options_frame.pack(fill="x", padx=15, pady=(0, 15))

        # Default min size
        size_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        size_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(size_frame, text="Default Min Size (MB):").pack(side="left")

        self._min_size_var = ctk.StringVar(value="100")
        size_entry = ctk.CTkEntry(
            size_frame,
            textvariable=self._min_size_var,
            width=150,
        )
        size_entry.pack(side="right")

        # Default days unused
        days_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        days_frame.pack(fill="x", pady=5)

        ctk.CTkLabel(days_frame, text="Default Days Unused:").pack(side="left")

        self._days_var = ctk.StringVar(value="365")
        days_entry = ctk.CTkEntry(
            days_frame,
            textvariable=self._days_var,
            width=150,
        )
        days_entry.pack(side="right")

        # Include hidden by default
        hidden_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        hidden_frame.pack(fill="x", pady=5)

        self._hidden_var = ctk.BooleanVar(value=False)
        hidden_cb = ctk.CTkCheckBox(
            hidden_frame,
            text="Include hidden files by default",
            variable=self._hidden_var,
        )
        hidden_cb.pack(side="left")

    def _setup_about_section(self, parent):
        """Set up about section."""
        ctk.CTkLabel(
            parent,
            text="About",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=15, pady=(15, 10))

        info_frame = ctk.CTkFrame(parent, fg_color="transparent")
        info_frame.pack(fill="x", padx=15, pady=(0, 15))

        ctk.CTkLabel(
            info_frame,
            text="Performance Monitor",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            info_frame,
            text="Version 1.0.0",
            text_color="gray",
        ).pack(anchor="w")

        ctk.CTkLabel(
            info_frame,
            text="A cross-platform system monitoring tool",
            text_color="gray",
        ).pack(anchor="w", pady=(5, 0))

        # System info
        os_info = PlatformUtils.get_os_info()
        system_text = f"Running on: {os_info['system']} {os_info['release']}"

        ctk.CTkLabel(
            info_frame,
            text=system_text,
            text_color="gray",
            font=ctk.CTkFont(size=11),
        ).pack(anchor="w", pady=(10, 0))

        # Save button
        save_btn = ctk.CTkButton(
            parent,
            text="Save Settings",
            command=self._save_settings,
        )
        save_btn.pack(pady=(0, 15))

    def _on_theme_change(self, value):
        """Handle theme change."""
        ctk.set_appearance_mode(value.lower())
        self._save_settings()

    def _on_color_change(self, value):
        """Handle color scheme change."""
        ctk.set_default_color_theme(value)
        self._save_settings()

    def _on_interval_change(self, value):
        """Handle update interval change."""
        self._save_settings()

    def _on_history_change(self, value):
        """Handle chart history change."""
        self._save_settings()

    def _load_settings(self):
        """Load settings from file."""
        try:
            if self._settings_file.exists():
                with open(self._settings_file, "r") as f:
                    self._settings = json.load(f)

                # Apply loaded settings
                if "theme" in self._settings:
                    self._theme_var.set(self._settings["theme"])
                    ctk.set_appearance_mode(self._settings["theme"].lower())

                if "color_scheme" in self._settings:
                    self._color_var.set(self._settings["color_scheme"])

                if "update_interval" in self._settings:
                    self._interval_var.set(self._settings["update_interval"])

                if "chart_history" in self._settings:
                    self._history_var.set(self._settings["chart_history"])

                if "min_size" in self._settings:
                    self._min_size_var.set(self._settings["min_size"])

                if "days_unused" in self._settings:
                    self._days_var.set(self._settings["days_unused"])

                if "include_hidden" in self._settings:
                    self._hidden_var.set(self._settings["include_hidden"])

        except Exception as e:
            print(f"Error loading settings: {e}")

    def _save_settings(self):
        """Save settings to file."""
        try:
            self._settings = {
                "theme": self._theme_var.get(),
                "color_scheme": self._color_var.get(),
                "update_interval": self._interval_var.get(),
                "chart_history": self._history_var.get(),
                "min_size": self._min_size_var.get(),
                "days_unused": self._days_var.get(),
                "include_hidden": self._hidden_var.get(),
            }

            # Ensure directory exists
            PlatformUtils.ensure_dir(self._settings_file.parent)

            with open(self._settings_file, "w") as f:
                json.dump(self._settings, f, indent=2)

        except Exception as e:
            print(f"Error saving settings: {e}")

    def get_setting(self, key: str, default=None):
        """Get a setting value."""
        return self._settings.get(key, default)
