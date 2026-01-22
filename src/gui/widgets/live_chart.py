"""Live chart widget for real-time data visualization."""

import customtkinter as ctk
from typing import List, Optional, Tuple
from collections import deque


class LiveChart(ctk.CTkCanvas):
    """A live-updating line chart widget."""

    def __init__(
        self,
        master,
        width: int = 400,
        height: int = 150,
        max_points: int = 60,
        line_color: str = "#3B82F6",
        fill_color: str = None,
        grid_color: str = "#374151",
        show_grid: bool = True,
        y_min: float = 0,
        y_max: float = 100,
        line_width: int = 2,
        **kwargs,
    ):
        """
        Initialize the live chart.

        Args:
            master: Parent widget
            width: Chart width
            height: Chart height
            max_points: Maximum number of data points to display
            line_color: Color of the line
            fill_color: Color to fill under the line (None for no fill)
            grid_color: Color of grid lines
            show_grid: Whether to show grid lines
            y_min: Minimum Y value
            y_max: Maximum Y value
            line_width: Width of the line
        """
        super().__init__(
            master,
            width=width,
            height=height,
            highlightthickness=0,
            **kwargs,
        )

        self._width = width
        self._height = height
        self._max_points = max_points
        self._line_color = line_color
        self._fill_color = fill_color or self._lighten_color(line_color, 0.3)
        self._grid_color = grid_color
        self._show_grid = show_grid
        self._y_min = y_min
        self._y_max = y_max
        self._line_width = line_width

        # Data storage
        self._data: deque = deque(maxlen=max_points)

        # Padding
        self._padding = 10

        self._draw()

    def _lighten_color(self, color: str, factor: float) -> str:
        """Lighten a hex color."""
        try:
            # Remove # and convert to RGB
            color = color.lstrip("#")
            r = int(color[0:2], 16)
            g = int(color[2:4], 16)
            b = int(color[4:6], 16)

            # Lighten
            r = int(r + (255 - r) * factor)
            g = int(g + (255 - g) * factor)
            b = int(b + (255 - b) * factor)

            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return color

    def _value_to_y(self, value: float) -> float:
        """Convert a data value to Y coordinate."""
        chart_height = self._height - 2 * self._padding
        normalized = (value - self._y_min) / (self._y_max - self._y_min)
        return self._height - self._padding - (normalized * chart_height)

    def _get_bg_color(self) -> str:
        """Get appropriate background color."""
        is_dark = ctk.get_appearance_mode() == "Dark"
        default_bg = "#2B2B2B" if is_dark else "#F5F5F5"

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
        """Draw the chart."""
        self.delete("all")

        bg = self._get_bg_color()
        self.configure(bg=bg)

        chart_width = self._width - 2 * self._padding
        chart_height = self._height - 2 * self._padding

        # Draw grid
        if self._show_grid:
            # Horizontal grid lines
            for i in range(5):
                y = self._padding + (chart_height * i / 4)
                self.create_line(
                    self._padding,
                    y,
                    self._width - self._padding,
                    y,
                    fill=self._grid_color,
                    width=1,
                    dash=(2, 4),
                )

            # Y-axis labels
            for i in range(5):
                y = self._padding + (chart_height * i / 4)
                value = self._y_max - ((self._y_max - self._y_min) * i / 4)
                # Labels would require more space, skip for now

        # Draw data
        if len(self._data) > 1:
            points = []
            x_step = chart_width / (self._max_points - 1)

            for i, value in enumerate(self._data):
                x = self._padding + (i * x_step)
                y = self._value_to_y(value)
                points.extend([x, y])

            # Draw filled area
            if self._fill_color and len(points) >= 4:
                fill_points = points.copy()
                # Add bottom corners
                fill_points.extend([
                    points[-2],  # Last X
                    self._height - self._padding,  # Bottom
                    self._padding,  # First X
                    self._height - self._padding,  # Bottom
                ])
                self.create_polygon(
                    fill_points,
                    fill=self._fill_color,
                    outline="",
                    stipple="gray50",
                )

            # Draw line
            if len(points) >= 4:
                self.create_line(
                    points,
                    fill=self._line_color,
                    width=self._line_width,
                    smooth=True,
                    capstyle="round",
                    joinstyle="round",
                )

            # Draw current value dot
            if points:
                self.create_oval(
                    points[-2] - 4,
                    points[-1] - 4,
                    points[-2] + 4,
                    points[-1] + 4,
                    fill=self._line_color,
                    outline="white",
                    width=2,
                )

    def add_point(self, value: float):
        """
        Add a data point to the chart.

        Args:
            value: The value to add
        """
        self._data.append(value)
        self._draw()

    def add_points(self, values: List[float]):
        """
        Add multiple data points.

        Args:
            values: List of values to add
        """
        for value in values:
            self._data.append(value)
        self._draw()

    def clear(self):
        """Clear all data points."""
        self._data.clear()
        self._draw()

    def set_range(self, y_min: float, y_max: float):
        """
        Set the Y-axis range.

        Args:
            y_min: Minimum Y value
            y_max: Maximum Y value
        """
        self._y_min = y_min
        self._y_max = y_max
        self._draw()

    def set_color(self, line_color: str = None, fill_color: str = None):
        """Update chart colors."""
        if line_color:
            self._line_color = line_color
            if not fill_color:
                self._fill_color = self._lighten_color(line_color, 0.3)
        if fill_color:
            self._fill_color = fill_color
        self._draw()

    @property
    def data(self) -> List[float]:
        """Get current data points."""
        return list(self._data)

    @property
    def latest_value(self) -> Optional[float]:
        """Get the most recent data point."""
        return self._data[-1] if self._data else None
