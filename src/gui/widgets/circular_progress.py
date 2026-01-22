"""Circular progress indicator widget."""

import customtkinter as ctk
import math
from typing import Optional


class CircularProgress(ctk.CTkCanvas):
    """A circular progress indicator widget."""

    def __init__(
        self,
        master,
        size: int = 120,
        thickness: int = 10,
        progress: float = 0,
        fg_color: str = "#3B82F6",
        bg_color: str = "#374151",
        text_color: str = None,
        show_text: bool = True,
        text_format: str = "{:.0f}%",
        **kwargs,
    ):
        """
        Initialize the circular progress.

        Args:
            master: Parent widget
            size: Diameter of the circle
            thickness: Width of the progress arc
            progress: Initial progress value (0-100)
            fg_color: Progress arc color
            bg_color: Background arc color
            text_color: Text color (defaults to fg_color)
            show_text: Whether to show percentage text
            text_format: Format string for the text
        """
        super().__init__(
            master,
            width=size,
            height=size,
            highlightthickness=0,
            **kwargs,
        )

        self._size = size
        self._thickness = thickness
        self._progress = progress
        self._fg_color = fg_color
        self._bg_color = bg_color
        self._text_color = text_color or fg_color
        self._show_text = show_text
        self._text_format = text_format

        # Calculate arc bounds
        self._padding = thickness // 2 + 2
        self._x0 = self._padding
        self._y0 = self._padding
        self._x1 = size - self._padding
        self._y1 = size - self._padding

        self._draw()

    def _get_bg_color(self) -> str:
        """Get appropriate background color."""
        is_dark = ctk.get_appearance_mode() == "Dark"
        default_bg = "#2B2B2B" if is_dark else "#DBDBDB"

        try:
            bg = self.master.cget("fg_color")
            if bg is None or bg == "transparent":
                return default_bg
            if isinstance(bg, tuple):
                color = bg[1] if is_dark else bg[0]
                return default_bg if color == "transparent" else color
            if isinstance(bg, str):
                if bg == "transparent":
                    return default_bg
                if " " in bg:
                    parts = bg.split()
                    color = parts[1] if is_dark and len(parts) > 1 else parts[0]
                    return default_bg if color == "transparent" else color
                return bg
        except Exception:
            pass
        return default_bg

    def _draw(self):
        """Draw the progress indicator."""
        self.delete("all")

        canvas_bg = self._get_bg_color()
        self.configure(bg=canvas_bg)

        # Draw background arc (full circle)
        self.create_arc(
            self._x0,
            self._y0,
            self._x1,
            self._y1,
            start=90,
            extent=-360,
            style="arc",
            outline=self._bg_color,
            width=self._thickness,
        )

        # Draw progress arc
        if self._progress > 0:
            extent = -360 * (min(self._progress, 100) / 100)
            self.create_arc(
                self._x0,
                self._y0,
                self._x1,
                self._y1,
                start=90,
                extent=extent,
                style="arc",
                outline=self._fg_color,
                width=self._thickness,
            )

        # Draw text
        if self._show_text:
            text = self._text_format.format(self._progress)
            self.create_text(
                self._size // 2,
                self._size // 2,
                text=text,
                fill=self._text_color,
                font=("Segoe UI", self._size // 6, "bold"),
            )

    def set_progress(self, progress: float):
        """
        Update the progress value.

        Args:
            progress: New progress value (0-100)
        """
        self._progress = max(0, min(100, progress))
        self._draw()

    def set_color(self, fg_color: str = None, bg_color: str = None, text_color: str = None):
        """Update colors."""
        if fg_color:
            self._fg_color = fg_color
        if bg_color:
            self._bg_color = bg_color
        if text_color:
            self._text_color = text_color
        self._draw()

    def get_progress(self) -> float:
        """Get current progress value."""
        return self._progress
