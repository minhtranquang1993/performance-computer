"""Detailed system monitor view."""

import customtkinter as ctk
from typing import Optional

from .base_view import BaseView
from src.gui.widgets.live_chart import LiveChart
from src.services.monitor_service import get_monitor_service, MonitorService
from src.core.system_monitor import SystemSnapshot
from src.utils.formatters import format_bytes, format_speed, format_percent, format_frequency


class MonitorView(BaseView):
    """Detailed system monitoring view."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._monitor_service: Optional[MonitorService] = None
        self._subscription_id: Optional[int] = None

    def _setup_ui(self):
        """Set up the monitor view UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        title = ctk.CTkLabel(
            self,
            text="System Monitor",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 10))

        # CPU Section
        cpu_card = self.create_card(self)
        cpu_card.grid(row=1, column=0, sticky="nsew", padx=(20, 10), pady=10)
        self._setup_cpu_section(cpu_card)

        # Memory Section
        mem_card = self.create_card(self)
        mem_card.grid(row=1, column=1, sticky="nsew", padx=(10, 20), pady=10)
        self._setup_memory_section(mem_card)

        # Disk Section
        disk_card = self.create_card(self)
        disk_card.grid(row=2, column=0, sticky="nsew", padx=(20, 10), pady=10)
        self._setup_disk_section(disk_card)

        # Network Section
        net_card = self.create_card(self)
        net_card.grid(row=2, column=1, sticky="nsew", padx=(10, 20), pady=10)
        self._setup_network_section(net_card)

    def _setup_cpu_section(self, parent):
        """Set up CPU monitoring section."""
        header = ctk.CTkLabel(
            parent,
            text="CPU",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        header.pack(anchor="w", padx=15, pady=(15, 10))

        # CPU stats
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=15)

        self._cpu_usage_label = ctk.CTkLabel(
            stats_frame,
            text="Usage: --%",
            font=ctk.CTkFont(size=14),
        )
        self._cpu_usage_label.pack(anchor="w")

        self._cpu_freq_label = ctk.CTkLabel(
            stats_frame,
            text="Frequency: -- MHz",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._cpu_freq_label.pack(anchor="w")

        self._cpu_cores_label = ctk.CTkLabel(
            stats_frame,
            text="Cores: -- | Threads: --",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._cpu_cores_label.pack(anchor="w")

        # CPU Chart
        self._cpu_chart = LiveChart(
            parent,
            width=350,
            height=120,
            line_color="#3B82F6",
        )
        self._cpu_chart.pack(fill="x", padx=15, pady=15)

        # Per-core usage
        self._core_frame = ctk.CTkFrame(parent, fg_color="transparent")
        self._core_frame.pack(fill="x", padx=15, pady=(0, 15))
        self._core_bars = []

    def _setup_memory_section(self, parent):
        """Set up memory monitoring section."""
        header = ctk.CTkLabel(
            parent,
            text="Memory",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        header.pack(anchor="w", padx=15, pady=(15, 10))

        # Memory stats
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=15)

        self._mem_usage_label = ctk.CTkLabel(
            stats_frame,
            text="RAM: -- / --",
            font=ctk.CTkFont(size=14),
        )
        self._mem_usage_label.pack(anchor="w")

        self._mem_percent_label = ctk.CTkLabel(
            stats_frame,
            text="Usage: --%",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._mem_percent_label.pack(anchor="w")

        self._swap_label = ctk.CTkLabel(
            stats_frame,
            text="Swap: -- / --",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._swap_label.pack(anchor="w")

        # Memory bar
        bar_frame = ctk.CTkFrame(parent, fg_color="transparent")
        bar_frame.pack(fill="x", padx=15, pady=15)

        ctk.CTkLabel(bar_frame, text="RAM", font=ctk.CTkFont(size=11)).pack(anchor="w")
        self._mem_bar = ctk.CTkProgressBar(bar_frame, height=20)
        self._mem_bar.pack(fill="x", pady=5)
        self._mem_bar.set(0)

        ctk.CTkLabel(bar_frame, text="Swap", font=ctk.CTkFont(size=11)).pack(anchor="w")
        self._swap_bar = ctk.CTkProgressBar(bar_frame, height=20)
        self._swap_bar.pack(fill="x", pady=5)
        self._swap_bar.set(0)

        # Memory chart
        self._mem_chart = LiveChart(
            parent,
            width=350,
            height=100,
            line_color="#8B5CF6",
        )
        self._mem_chart.pack(fill="x", padx=15, pady=(0, 15))

    def _setup_disk_section(self, parent):
        """Set up disk monitoring section."""
        header = ctk.CTkLabel(
            parent,
            text="Disk",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        header.pack(anchor="w", padx=15, pady=(15, 10))

        # Disk list
        self._disk_frame = ctk.CTkScrollableFrame(parent, fg_color="transparent", height=200)
        self._disk_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        self._disk_widgets = {}

    def _setup_network_section(self, parent):
        """Set up network monitoring section."""
        header = ctk.CTkLabel(
            parent,
            text="Network",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        header.pack(anchor="w", padx=15, pady=(15, 10))

        # Network stats
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=15)

        self._net_download_label = ctk.CTkLabel(
            stats_frame,
            text="↓ Download: 0 B/s",
            font=ctk.CTkFont(size=14),
            text_color="#22C55E",
        )
        self._net_download_label.pack(anchor="w")

        self._net_upload_label = ctk.CTkLabel(
            stats_frame,
            text="↑ Upload: 0 B/s",
            font=ctk.CTkFont(size=14),
            text_color="#3B82F6",
        )
        self._net_upload_label.pack(anchor="w")

        self._net_total_label = ctk.CTkLabel(
            stats_frame,
            text="Total: Sent -- | Recv --",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._net_total_label.pack(anchor="w")

        # Network chart
        self._net_chart = LiveChart(
            parent,
            width=350,
            height=120,
            line_color="#22C55E",
        )
        self._net_chart.pack(fill="x", padx=15, pady=15)

    def _on_show(self):
        """Start monitoring when view is shown."""
        self._monitor_service = get_monitor_service()
        self._subscription_id = self._monitor_service.subscribe(
            self._update_ui,
            interval=1.0,
        )

        if not self._monitor_service.is_running:
            self._monitor_service.start()

    def _on_hide(self):
        """Stop updates when view is hidden."""
        if self._monitor_service and self._subscription_id is not None:
            self._monitor_service.unsubscribe(self._subscription_id)
            self._subscription_id = None

    def _update_ui(self, snapshot: SystemSnapshot):
        """Update UI with new data."""
        if not self._is_visible:
            return
        self.after(0, lambda: self._do_update(snapshot))

    def _do_update(self, snapshot: SystemSnapshot):
        """Perform UI update in main thread."""
        try:
            # Update CPU
            cpu = snapshot.cpu
            self._cpu_usage_label.configure(text=f"Usage: {format_percent(cpu.percent)}")
            self._cpu_freq_label.configure(
                text=f"Frequency: {format_frequency(cpu.frequency_current)} / {format_frequency(cpu.frequency_max)}"
            )
            self._cpu_cores_label.configure(
                text=f"Cores: {cpu.core_count} | Threads: {cpu.thread_count}"
            )
            self._cpu_chart.add_point(cpu.percent)

            # Update per-core bars
            self._update_core_bars(cpu.per_core)

            # Update Memory
            mem = snapshot.memory
            self._mem_usage_label.configure(
                text=f"RAM: {format_bytes(mem.used)} / {format_bytes(mem.total)}"
            )
            self._mem_percent_label.configure(text=f"Usage: {format_percent(mem.percent)}")
            self._swap_label.configure(
                text=f"Swap: {format_bytes(mem.swap_used)} / {format_bytes(mem.swap_total)}"
            )
            self._mem_bar.set(mem.percent / 100)
            self._swap_bar.set(mem.swap_percent / 100 if mem.swap_total > 0 else 0)
            self._mem_chart.add_point(mem.percent)

            # Update Disks
            self._update_disks(snapshot.disks)

            # Update Network
            total_download = sum(n.download_speed for n in snapshot.networks if n.is_up)
            total_upload = sum(n.upload_speed for n in snapshot.networks if n.is_up)
            total_sent = sum(n.bytes_sent for n in snapshot.networks)
            total_recv = sum(n.bytes_recv for n in snapshot.networks)

            self._net_download_label.configure(text=f"↓ Download: {format_speed(total_download)}")
            self._net_upload_label.configure(text=f"↑ Upload: {format_speed(total_upload)}")
            self._net_total_label.configure(
                text=f"Total: Sent {format_bytes(total_sent)} | Recv {format_bytes(total_recv)}"
            )
            self._net_chart.add_point(total_download / 1024 / 1024)  # MB/s

        except Exception as e:
            print(f"Monitor update error: {e}")

    def _update_core_bars(self, per_core: list):
        """Update per-core usage bars."""
        # Create bars if needed
        while len(self._core_bars) < len(per_core):
            idx = len(self._core_bars)
            frame = ctk.CTkFrame(self._core_frame, fg_color="transparent")
            frame.pack(side="left", expand=True, padx=2)

            label = ctk.CTkLabel(frame, text=f"C{idx}", font=ctk.CTkFont(size=9))
            label.pack()

            bar = ctk.CTkProgressBar(frame, width=20, height=40, orientation="vertical")
            bar.pack()
            bar.set(0)

            self._core_bars.append(bar)

        # Update bars
        for i, percent in enumerate(per_core):
            if i < len(self._core_bars):
                self._core_bars[i].set(percent / 100)

    def _update_disks(self, disks: list):
        """Update disk information."""
        for disk in disks:
            key = disk.mountpoint

            if key not in self._disk_widgets:
                # Create new disk widget
                frame = ctk.CTkFrame(self._disk_frame, fg_color="transparent")
                frame.pack(fill="x", pady=5)

                name_label = ctk.CTkLabel(
                    frame,
                    text=f"{disk.device} ({disk.mountpoint})",
                    font=ctk.CTkFont(size=12, weight="bold"),
                )
                name_label.pack(anchor="w")

                bar = ctk.CTkProgressBar(frame, height=15)
                bar.pack(fill="x", pady=2)

                info_label = ctk.CTkLabel(
                    frame,
                    text="",
                    font=ctk.CTkFont(size=11),
                    text_color="gray",
                )
                info_label.pack(anchor="w")

                self._disk_widgets[key] = {
                    "bar": bar,
                    "info": info_label,
                }

            # Update widget
            widget = self._disk_widgets[key]
            widget["bar"].set(disk.percent / 100)
            widget["info"].configure(
                text=f"{format_bytes(disk.used)} / {format_bytes(disk.total)} ({format_percent(disk.percent)}) | R: {format_speed(disk.read_speed)} W: {format_speed(disk.write_speed)}"
            )
