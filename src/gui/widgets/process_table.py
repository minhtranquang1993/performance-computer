"""Process table widget for displaying process list."""

import customtkinter as ctk
from typing import List, Optional, Callable
from src.core.process_manager import ProcessInfo
from src.utils.formatters import format_bytes, format_percent


class ProcessTable(ctk.CTkScrollableFrame):
    """A scrollable table for displaying processes."""

    COLUMNS = [
        ("Name", 200),
        ("PID", 70),
        ("CPU %", 70),
        ("Memory", 90),
        ("Status", 80),
    ]

    def __init__(
        self,
        master,
        on_select: Optional[Callable[[ProcessInfo], None]] = None,
        **kwargs,
    ):
        """
        Initialize the process table.

        Args:
            master: Parent widget
            on_select: Callback when a process is selected
        """
        super().__init__(master, **kwargs)

        self._processes: List[ProcessInfo] = []
        self._rows: List[ctk.CTkFrame] = []
        self._selected_index: Optional[int] = None
        self._on_select = on_select

        self._setup_header()

    def _setup_header(self):
        """Create the header row."""
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(fill="x", padx=5, pady=(0, 5))

        for i, (name, width) in enumerate(self.COLUMNS):
            label = ctk.CTkLabel(
                header_frame,
                text=name,
                width=width,
                font=ctk.CTkFont(size=12, weight="bold"),
                anchor="w",
            )
            label.pack(side="left", padx=2)

    def _create_row(self, process: ProcessInfo, index: int) -> ctk.CTkFrame:
        """Create a row for a process."""
        # Alternate row colors
        if index % 2 == 0:
            fg_color = ("gray90", "gray20")
        else:
            fg_color = ("gray95", "gray17")

        row = ctk.CTkFrame(self, fg_color=fg_color, corner_radius=5)
        row.pack(fill="x", padx=5, pady=1)

        # Store process reference
        row._process = process
        row._index = index

        # Name
        name_label = ctk.CTkLabel(
            row,
            text=process.name[:25] + "..." if len(process.name) > 25 else process.name,
            width=self.COLUMNS[0][1],
            anchor="w",
        )
        name_label.pack(side="left", padx=5, pady=8)

        # PID
        pid_label = ctk.CTkLabel(
            row,
            text=str(process.pid),
            width=self.COLUMNS[1][1],
            anchor="w",
        )
        pid_label.pack(side="left", padx=2)

        # CPU %
        cpu_color = self._get_usage_color(process.cpu_percent)
        cpu_label = ctk.CTkLabel(
            row,
            text=format_percent(process.cpu_percent),
            width=self.COLUMNS[2][1],
            text_color=cpu_color,
            anchor="w",
        )
        cpu_label.pack(side="left", padx=2)

        # Memory
        mem_label = ctk.CTkLabel(
            row,
            text=format_bytes(process.memory_rss),
            width=self.COLUMNS[3][1],
            anchor="w",
        )
        mem_label.pack(side="left", padx=2)

        # Status
        status_color = "#22C55E" if process.status == "Running" else "gray"
        status_label = ctk.CTkLabel(
            row,
            text=process.status,
            width=self.COLUMNS[4][1],
            text_color=status_color,
            anchor="w",
        )
        status_label.pack(side="left", padx=2)

        # Bind click events
        for widget in [row, name_label, pid_label, cpu_label, mem_label, status_label]:
            widget.bind("<Button-1>", lambda e, idx=index: self._on_row_click(idx))

        return row

    def _get_usage_color(self, percent: float) -> str:
        """Get color based on usage percentage."""
        if percent > 80:
            return "#EF4444"  # Red
        elif percent > 50:
            return "#F59E0B"  # Orange
        elif percent > 20:
            return "#3B82F6"  # Blue
        return "#22C55E"  # Green

    def _on_row_click(self, index: int):
        """Handle row click."""
        # Deselect previous
        if self._selected_index is not None and self._selected_index < len(self._rows):
            self._rows[self._selected_index].configure(
                fg_color=("gray90", "gray20") if self._selected_index % 2 == 0 else ("gray95", "gray17")
            )

        # Select new
        self._selected_index = index
        if index < len(self._rows):
            self._rows[index].configure(fg_color=("#BFDBFE", "#1E3A5F"))

            # Callback
            if self._on_select and index < len(self._processes):
                self._on_select(self._processes[index])

    def update_processes(self, processes: List[ProcessInfo]):
        """
        Update the process list.

        Args:
            processes: List of ProcessInfo to display
        """
        self._processes = processes

        # Clear existing rows
        for row in self._rows:
            row.destroy()
        self._rows.clear()
        self._selected_index = None

        # Create new rows
        for i, process in enumerate(processes):
            row = self._create_row(process, i)
            self._rows.append(row)

    def get_selected_process(self) -> Optional[ProcessInfo]:
        """Get the currently selected process."""
        if self._selected_index is not None and self._selected_index < len(self._processes):
            return self._processes[self._selected_index]
        return None

    def clear_selection(self):
        """Clear the current selection."""
        if self._selected_index is not None and self._selected_index < len(self._rows):
            self._rows[self._selected_index].configure(
                fg_color=("gray90", "gray20") if self._selected_index % 2 == 0 else ("gray95", "gray17")
            )
        self._selected_index = None

    def refresh(self):
        """Refresh the display with current processes."""
        self.update_processes(self._processes)
