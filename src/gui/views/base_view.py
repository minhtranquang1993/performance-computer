"""Base view class for all views."""

import customtkinter as ctk
from abc import ABC, abstractmethod


class BaseView(ctk.CTkFrame):
    """Abstract base class for all views."""

    def __init__(self, master, **kwargs):
        """
        Initialize the base view.

        Args:
            master: Parent widget
        """
        super().__init__(master, fg_color="transparent", **kwargs)
        self._is_visible = False
        self._is_initialized = False

    def on_show(self):
        """Called when view becomes visible."""
        self._is_visible = True
        if not self._is_initialized:
            self._setup_ui()
            self._is_initialized = True
        self._on_show()

    def on_hide(self):
        """Called when view is hidden."""
        self._is_visible = False
        self._on_hide()

    @abstractmethod
    def _setup_ui(self):
        """Set up the view's UI. Override in subclasses."""
        pass

    def _on_show(self):
        """Override to handle view becoming visible."""
        pass

    def _on_hide(self):
        """Override to handle view being hidden."""
        pass

    @property
    def is_visible(self) -> bool:
        """Check if view is currently visible."""
        return self._is_visible

    def create_section_header(self, parent, text: str) -> ctk.CTkLabel:
        """
        Create a section header label.

        Args:
            parent: Parent widget
            text: Header text

        Returns:
            CTkLabel widget
        """
        return ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(size=16, weight="bold"),
            anchor="w",
        )

    def create_card(self, parent, **kwargs) -> ctk.CTkFrame:
        """
        Create a card frame.

        Args:
            parent: Parent widget

        Returns:
            CTkFrame widget
        """
        return ctk.CTkFrame(parent, corner_radius=10, **kwargs)
