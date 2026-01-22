"""Dashboard view with system overview."""

import customtkinter as ctk
from typing import Optional

from .base_view import BaseView
from src.gui.widgets.stat_card import StatCard
from src.gui.widgets.circular_progress import CircularProgress
from src.gui.widgets.live_chart import LiveChart
from src.services.monitor_service import get_monitor_service, MonitorService
from src.core.system_monitor import SystemSnapshot
from src.utils.formatters import format_bytes, format_speed, format_percent, format_time


class DashboardView(BaseView):
    """Dashboard view showing system overview."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._monitor_service: Optional[MonitorService] = None
        self._subscription_id: Optional[int] = None

    def _setup_ui(self):
        """Set up the dashboard UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # Title
        title = ctk.CTkLabel(
            self,
            text="Dashboard",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.grid(row=0, column=0, columnspan=2, sticky="w", padx=20, pady=(20, 10))

        # Stats row
        stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        stats_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=20, pady=10)
        stats_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        # CPU Card
        self._cpu_card = StatCard(
            stats_frame,
            title="CPU Usage",
            value="0%",
            subtitle="Loading...",
            color="#3B82F6",
        )
        self._cpu_card.grid(row=0, column=0, padx=5, pady=5, sticky="ew")

        # Memory Card
        self._memory_card = StatCard(
            stats_frame,
            title="Memory",
            value="0%",
            subtitle="Loading...",
            color="#8B5CF6",
        )
        self._memory_card.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        # Disk Card
        self._disk_card = StatCard(
            stats_frame,
            title="Disk",
            value="0%",
            subtitle="Loading...",
            color="#F59E0B",
        )
        self._disk_card.grid(row=0, column=2, padx=5, pady=5, sticky="ew")

        # Network Card
        self._network_card = StatCard(
            stats_frame,
            title="Network",
            value="0 B/s",
            subtitle="Loading...",
            color="#10B981",
        )
        self._network_card.grid(row=0, column=3, padx=5, pady=5, sticky="ew")

        # Charts row
        charts_frame = ctk.CTkFrame(self, fg_color="transparent")
        charts_frame.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=20, pady=10)
        charts_frame.grid_columnconfigure(0, weight=2)
        charts_frame.grid_columnconfigure(1, weight=1)
        charts_frame.grid_rowconfigure(0, weight=1)

        # CPU Chart Card
        cpu_chart_card = self.create_card(charts_frame)
        cpu_chart_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=5)

        cpu_chart_title = ctk.CTkLabel(
            cpu_chart_card,
            text="CPU Usage History",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        cpu_chart_title.pack(anchor="w", padx=15, pady=(15, 10))

        self._cpu_chart = LiveChart(
            cpu_chart_card,
            width=500,
            height=180,
            line_color="#3B82F6",
            y_min=0,
            y_max=100,
        )
        self._cpu_chart.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        # System Info Card
        info_card = self.create_card(charts_frame)
        info_card.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=5)

        info_title = ctk.CTkLabel(
            info_card,
            text="System Info",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        info_title.pack(anchor="w", padx=15, pady=(15, 10))

        # Circular progress indicators
        progress_frame = ctk.CTkFrame(info_card, fg_color="transparent")
        progress_frame.pack(fill="x", padx=15, pady=10)

        # CPU Progress
        cpu_progress_frame = ctk.CTkFrame(progress_frame, fg_color="transparent")
        cpu_progress_frame.pack(side="left", expand=True)

        self._cpu_progress = CircularProgress(
            cpu_progress_frame,
            size=80,
            thickness=8,
            fg_color="#3B82F6",
        )
        self._cpu_progress.pack()

        ctk.CTkLabel(
            cpu_progress_frame,
            text="CPU",
            font=ctk.CTkFont(size=11),
        ).pack(pady=(5, 0))

        # Memory Progress
        mem_progress_frame = ctk.CTkFrame(progress_frame, fg_color="transparent")
        mem_progress_frame.pack(side="left", expand=True)

        self._mem_progress = CircularProgress(
            mem_progress_frame,
            size=80,
            thickness=8,
            fg_color="#8B5CF6",
        )
        self._mem_progress.pack()

        ctk.CTkLabel(
            mem_progress_frame,
            text="RAM",
            font=ctk.CTkFont(size=11),
        ).pack(pady=(5, 0))

        # System details
        details_frame = ctk.CTkFrame(info_card, fg_color="transparent")
        details_frame.pack(fill="x", padx=15, pady=10)

        self._uptime_label = ctk.CTkLabel(
            details_frame,
            text="Uptime: --",
            font=ctk.CTkFont(size=12),
            anchor="w",
        )
        self._uptime_label.pack(fill="x", pady=2)

        self._processes_label = ctk.CTkLabel(
            details_frame,
            text="Processes: --",
            font=ctk.CTkFont(size=12),
            anchor="w",
        )
        self._processes_label.pack(fill="x", pady=2)

        self._battery_label = ctk.CTkLabel(
            details_frame,
            text="Battery: --",
            font=ctk.CTkFont(size=12),
            anchor="w",
        )
        self._battery_label.pack(fill="x", pady=2)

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

        # Schedule update in main thread
        self.after(0, lambda: self._do_update(snapshot))

    def _do_update(self, snapshot: SystemSnapshot):
        """Perform UI update in main thread."""
        try:
            # Update CPU
            cpu_percent = snapshot.cpu.percent
            self._cpu_card.update_values(
                format_percent(cpu_percent, 0),
                f"{snapshot.cpu.frequency_current:.0f} MHz | {snapshot.cpu.thread_count} threads",
            )
            self._cpu_progress.set_progress(cpu_percent)
            self._cpu_chart.add_point(cpu_percent)

            # Update color based on usage
            if cpu_percent > 80:
                self._cpu_card.set_color("#EF4444")
            elif cpu_percent > 50:
                self._cpu_card.set_color("#F59E0B")
            else:
                self._cpu_card.set_color("#3B82F6")

            # Update Memory
            mem = snapshot.memory
            self._memory_card.update_values(
                format_percent(mem.percent, 0),
                f"{format_bytes(mem.used)} / {format_bytes(mem.total)}",
            )
            self._mem_progress.set_progress(mem.percent)

            # Update Disk
            if snapshot.disks:
                disk = snapshot.disks[0]  # Primary disk
                self._disk_card.update_values(
                    format_percent(disk.percent, 0),
                    f"{format_bytes(disk.used)} / {format_bytes(disk.total)}",
                )

            # Update Network
            total_upload = sum(n.upload_speed for n in snapshot.networks if n.is_up)
            total_download = sum(n.download_speed for n in snapshot.networks if n.is_up)
            self._network_card.update_values(
                f"↓ {format_speed(total_download)}",
                f"↑ {format_speed(total_upload)}",
            )

            # Update system info
            self._uptime_label.configure(text=f"Uptime: {format_time(snapshot.uptime)}")

            # Process count
            import psutil
            process_count = len(list(psutil.process_iter()))
            self._processes_label.configure(text=f"Processes: {process_count}")

            # Battery
            if snapshot.battery:
                status = "Charging" if snapshot.battery.power_plugged else "On Battery"
                self._battery_label.configure(
                    text=f"Battery: {snapshot.battery.percent:.0f}% ({status})"
                )
            else:
                self._battery_label.configure(text="Battery: N/A")

        except Exception as e:
            print(f"Dashboard update error: {e}")
