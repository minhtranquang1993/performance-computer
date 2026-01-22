"""Process manager view."""

import customtkinter as ctk
from typing import Optional
import threading
import time

from .base_view import BaseView
from src.gui.widgets.process_table import ProcessTable
from src.core.process_manager import ProcessManager, ProcessInfo
from src.utils.formatters import format_bytes, format_timestamp


class ProcessView(BaseView):
    """Process manager view."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._process_manager = ProcessManager()
        self._selected_process: Optional[ProcessInfo] = None
        self._update_thread: Optional[threading.Thread] = None
        self._running = False
        self._sort_by = "cpu"
        self._search_query = ""

    def _setup_ui(self):
        """Set up the process view UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=20, pady=(20, 10))
        header_frame.grid_columnconfigure(1, weight=1)

        title = ctk.CTkLabel(
            header_frame,
            text="Process Manager",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.grid(row=0, column=0, sticky="w")

        # Search
        self._search_var = ctk.StringVar()
        self._search_var.trace_add("write", self._on_search_change)

        search_entry = ctk.CTkEntry(
            header_frame,
            placeholder_text="Search processes...",
            textvariable=self._search_var,
            width=200,
        )
        search_entry.grid(row=0, column=1, sticky="e", padx=10)

        # Refresh button
        refresh_btn = ctk.CTkButton(
            header_frame,
            text="Refresh",
            width=80,
            command=self._refresh_processes,
        )
        refresh_btn.grid(row=0, column=2, sticky="e")

        # Stats bar
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))

        self._stats_label = ctk.CTkLabel(
            stats_frame,
            text="Loading processes...",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._stats_label.pack(side="left")

        # Sort dropdown
        sort_frame = ctk.CTkFrame(stats_frame, fg_color="transparent")
        sort_frame.pack(side="right")

        ctk.CTkLabel(sort_frame, text="Sort by:").pack(side="left", padx=(0, 5))

        self._sort_var = ctk.StringVar(value="CPU")
        sort_menu = ctk.CTkOptionMenu(
            sort_frame,
            values=["CPU", "Memory", "Name", "PID"],
            variable=self._sort_var,
            command=self._on_sort_change,
            width=100,
        )
        sort_menu.pack(side="left")

        # Process table
        table_frame = self.create_card(self)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 10))

        self._process_table = ProcessTable(
            table_frame,
            on_select=self._on_process_select,
        )
        self._process_table.pack(fill="both", expand=True, padx=10, pady=10)

        # Details panel
        details_card = self.create_card(self)
        details_card.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 10))

        self._setup_details_panel(details_card)

        # Action buttons
        actions_frame = ctk.CTkFrame(self, fg_color="transparent")
        actions_frame.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 20))

        self._end_btn = ctk.CTkButton(
            actions_frame,
            text="End Process",
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=self._end_process,
            state="disabled",
        )
        self._end_btn.pack(side="left", padx=(0, 10))

        self._force_end_btn = ctk.CTkButton(
            actions_frame,
            text="Force End",
            fg_color="#991B1B",
            hover_color="#7F1D1D",
            command=lambda: self._end_process(force=True),
            state="disabled",
        )
        self._force_end_btn.pack(side="left", padx=(0, 10))

        self._priority_var = ctk.StringVar(value="Normal")
        self._priority_menu = ctk.CTkOptionMenu(
            actions_frame,
            values=list(ProcessManager.get_priority_classes().keys()),
            variable=self._priority_var,
            command=self._change_priority,
            state="disabled",
            width=120,
        )
        self._priority_menu.pack(side="left")

    def _setup_details_panel(self, parent):
        """Set up the process details panel."""
        self._details_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._details_frame.pack(fill="x", padx=15, pady=15)

        self._detail_name = ctk.CTkLabel(
            self._details_frame,
            text="Select a process to view details",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self._detail_name.pack(anchor="w")

        self._detail_info = ctk.CTkLabel(
            self._details_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
            justify="left",
        )
        self._detail_info.pack(anchor="w", pady=(5, 0))

    def _on_show(self):
        """Start updating when view is shown."""
        self._running = True
        self._update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self._update_thread.start()

    def _on_hide(self):
        """Stop updating when view is hidden."""
        self._running = False

    def _update_loop(self):
        """Background thread for updating process list."""
        while self._running:
            self._refresh_processes()
            time.sleep(2)  # Update every 2 seconds

    def _refresh_processes(self):
        """Refresh the process list."""
        try:
            # Get sort key
            sort_map = {
                "CPU": "cpu",
                "Memory": "memory",
                "Name": "name",
                "PID": "pid",
            }
            sort_by = sort_map.get(self._sort_var.get(), "cpu")

            # Get processes
            processes = self._process_manager.get_all_processes(sort_by=sort_by)

            # Filter by search
            if self._search_query:
                query = self._search_query.lower()
                processes = [
                    p for p in processes
                    if query in p.name.lower() or query == str(p.pid)
                ]

            # Update UI in main thread
            self.after(0, lambda: self._update_table(processes))

        except Exception as e:
            print(f"Process refresh error: {e}")

    def _update_table(self, processes: list):
        """Update the process table."""
        if not self._is_visible:
            return

        self._process_table.update_processes(processes)

        # Update stats
        total = len(processes)
        total_cpu = sum(p.cpu_percent for p in processes)
        total_mem = sum(p.memory_rss for p in processes)

        self._stats_label.configure(
            text=f"{total} processes | CPU: {total_cpu:.1f}% | Memory: {format_bytes(total_mem)}"
        )

    def _on_process_select(self, process: ProcessInfo):
        """Handle process selection."""
        self._selected_process = process

        # Enable action buttons
        self._end_btn.configure(state="normal")
        self._force_end_btn.configure(state="normal")
        self._priority_menu.configure(state="normal")

        # Update details
        self._detail_name.configure(text=f"{process.name} (PID: {process.pid})")

        details = []
        if process.exe_path:
            details.append(f"Path: {process.exe_path}")
        if process.username:
            details.append(f"User: {process.username}")
        details.append(f"Status: {process.status}")
        details.append(f"Threads: {process.num_threads}")
        details.append(f"Started: {format_timestamp(process.create_time)}")
        details.append(f"Memory: {format_bytes(process.memory_rss)} (RSS)")

        self._detail_info.configure(text="\n".join(details))

    def _on_search_change(self, *args):
        """Handle search input change."""
        self._search_query = self._search_var.get()
        self._refresh_processes()

    def _on_sort_change(self, value):
        """Handle sort change."""
        self._refresh_processes()

    def _end_process(self, force: bool = False):
        """End the selected process."""
        if not self._selected_process:
            return

        success, message = self._process_manager.kill_process(
            self._selected_process.pid,
            force=force,
        )

        # Show message
        if success:
            self._selected_process = None
            self._end_btn.configure(state="disabled")
            self._force_end_btn.configure(state="disabled")
            self._priority_menu.configure(state="disabled")
            self._detail_name.configure(text="Process terminated")
            self._detail_info.configure(text=message)
        else:
            self._detail_info.configure(text=f"Error: {message}")

        self._refresh_processes()

    def _change_priority(self, value):
        """Change the priority of selected process."""
        if not self._selected_process:
            return

        priority_classes = ProcessManager.get_priority_classes()
        priority = priority_classes.get(value)

        if priority is not None:
            success, message = self._process_manager.set_process_priority(
                self._selected_process.pid,
                priority,
            )

            if not success:
                self._detail_info.configure(text=f"Error: {message}")
