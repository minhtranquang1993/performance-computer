"""File scanner view."""

import customtkinter as ctk
from tkinter import filedialog
from typing import Optional, Union, List
import threading

from .base_view import BaseView
from src.core.file_scanner import FileInfo, DuplicateGroup, ScanType, ScanProgress
from src.services.scanner_service import get_scanner_service, ScannerService, ScanStatus
from src.utils.formatters import format_bytes, format_time
from src.core.platform_utils import PlatformUtils


class ScannerView(BaseView):
    """File scanner view."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self._scanner_service: Optional[ScannerService] = None
        self._scan_paths: List[str] = []
        self._results: List[Union[FileInfo, DuplicateGroup]] = []

    def _setup_ui(self):
        """Set up the scanner view UI."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        # Title
        title = ctk.CTkLabel(
            self,
            text="File Scanner",
            font=ctk.CTkFont(size=24, weight="bold"),
        )
        title.grid(row=0, column=0, sticky="w", padx=20, pady=(20, 10))

        # Options card
        options_card = self.create_card(self)
        options_card.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        self._setup_options(options_card)

        # Progress card
        progress_card = self.create_card(self)
        progress_card.grid(row=2, column=0, sticky="ew", padx=20, pady=10)
        self._setup_progress(progress_card)

        # Results card
        results_card = self.create_card(self)
        results_card.grid(row=3, column=0, sticky="nsew", padx=20, pady=(10, 20))
        self._setup_results(results_card)

    def _setup_options(self, parent):
        """Set up scan options."""
        options_frame = ctk.CTkFrame(parent, fg_color="transparent")
        options_frame.pack(fill="x", padx=15, pady=15)

        # Scan type
        type_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        type_frame.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(type_frame, text="Scan Type:").pack(side="left")

        self._scan_type_var = ctk.StringVar(value="large")
        types = [
            ("Large Files", "large"),
            ("Old Files", "old"),
            ("Duplicates", "duplicate"),
        ]

        for text, value in types:
            rb = ctk.CTkRadioButton(
                type_frame,
                text=text,
                variable=self._scan_type_var,
                value=value,
            )
            rb.pack(side="left", padx=10)

        # Location
        location_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        location_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(location_frame, text="Location:").pack(side="left")

        self._path_var = ctk.StringVar(value=str(PlatformUtils.get_home_dir()))
        self._path_entry = ctk.CTkEntry(
            location_frame,
            textvariable=self._path_var,
            width=400,
        )
        self._path_entry.pack(side="left", padx=10, expand=True, fill="x")

        browse_btn = ctk.CTkButton(
            location_frame,
            text="Browse",
            width=80,
            command=self._browse_folder,
        )
        browse_btn.pack(side="left")

        # Options
        opts_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        opts_frame.pack(fill="x", pady=10)

        # Min size
        ctk.CTkLabel(opts_frame, text="Min Size (MB):").pack(side="left")
        self._min_size_var = ctk.StringVar(value="100")
        size_entry = ctk.CTkEntry(
            opts_frame,
            textvariable=self._min_size_var,
            width=80,
        )
        size_entry.pack(side="left", padx=10)

        # Days (for old files)
        ctk.CTkLabel(opts_frame, text="Days Unused:").pack(side="left", padx=(20, 0))
        self._days_var = ctk.StringVar(value="365")
        days_entry = ctk.CTkEntry(
            opts_frame,
            textvariable=self._days_var,
            width=80,
        )
        days_entry.pack(side="left", padx=10)

        # Include hidden
        self._hidden_var = ctk.BooleanVar(value=False)
        hidden_cb = ctk.CTkCheckBox(
            opts_frame,
            text="Include Hidden",
            variable=self._hidden_var,
        )
        hidden_cb.pack(side="left", padx=20)

        # Buttons
        btn_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        btn_frame.pack(fill="x", pady=(10, 0))

        self._start_btn = ctk.CTkButton(
            btn_frame,
            text="Start Scan",
            fg_color="#22C55E",
            hover_color="#16A34A",
            command=self._start_scan,
        )
        self._start_btn.pack(side="left", padx=(0, 10))

        self._cancel_btn = ctk.CTkButton(
            btn_frame,
            text="Cancel",
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=self._cancel_scan,
            state="disabled",
        )
        self._cancel_btn.pack(side="left")

    def _setup_progress(self, parent):
        """Set up progress display."""
        progress_frame = ctk.CTkFrame(parent, fg_color="transparent")
        progress_frame.pack(fill="x", padx=15, pady=15)

        self._progress_bar = ctk.CTkProgressBar(progress_frame)
        self._progress_bar.pack(fill="x", pady=(0, 10))
        self._progress_bar.set(0)

        self._progress_label = ctk.CTkLabel(
            progress_frame,
            text="Ready to scan",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._progress_label.pack(anchor="w")

        self._current_file_label = ctk.CTkLabel(
            progress_frame,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        )
        self._current_file_label.pack(anchor="w")

    def _setup_results(self, parent):
        """Set up results display."""
        header_frame = ctk.CTkFrame(parent, fg_color="transparent")
        header_frame.pack(fill="x", padx=15, pady=(15, 5))

        self._results_title = ctk.CTkLabel(
            header_frame,
            text="Results",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self._results_title.pack(side="left")

        self._results_summary = ctk.CTkLabel(
            header_frame,
            text="",
            font=ctk.CTkFont(size=12),
            text_color="gray",
        )
        self._results_summary.pack(side="right")

        # Results list
        self._results_frame = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self._results_frame.pack(fill="both", expand=True, padx=15, pady=(5, 15))

        # Action buttons
        actions_frame = ctk.CTkFrame(parent, fg_color="transparent")
        actions_frame.pack(fill="x", padx=15, pady=(0, 15))

        self._delete_btn = ctk.CTkButton(
            actions_frame,
            text="Delete Selected",
            fg_color="#EF4444",
            hover_color="#DC2626",
            command=self._delete_selected,
            state="disabled",
        )
        self._delete_btn.pack(side="left", padx=(0, 10))

        self._export_btn = ctk.CTkButton(
            actions_frame,
            text="Export Report",
            command=self._export_report,
            state="disabled",
        )
        self._export_btn.pack(side="left")

    def _browse_folder(self):
        """Open folder browser dialog."""
        folder = filedialog.askdirectory(
            initialdir=self._path_var.get(),
            title="Select Folder to Scan",
        )
        if folder:
            self._path_var.set(folder)

    def _start_scan(self):
        """Start the file scan."""
        self._scanner_service = get_scanner_service()

        # Check if already scanning
        if self._scanner_service.is_scanning:
            return

        # Get options
        scan_type = self._scan_type_var.get()
        path = self._path_var.get()

        try:
            min_size = int(self._min_size_var.get())
        except ValueError:
            min_size = 100

        try:
            days = int(self._days_var.get())
        except ValueError:
            days = 365

        include_hidden = self._hidden_var.get()

        # Clear results
        self._clear_results()

        # Set callbacks
        self._scanner_service.set_callbacks(
            on_progress=self._on_progress,
            on_result=self._on_result,
            on_complete=self._on_complete,
        )

        # Update UI
        self._start_btn.configure(state="disabled")
        self._cancel_btn.configure(state="normal")
        self._progress_bar.set(0)
        self._progress_label.configure(text="Scanning...")

        # Start appropriate scan
        if scan_type == "large":
            self._scanner_service.scan_large_files(
                [path],
                min_size_mb=min_size,
                include_hidden=include_hidden,
            )
        elif scan_type == "old":
            self._scanner_service.scan_old_files(
                [path],
                days_unused=days,
                min_size_mb=min_size,
                include_hidden=include_hidden,
            )
        else:  # duplicate
            self._scanner_service.scan_duplicate_files(
                [path],
                min_size_mb=min_size,
                include_hidden=include_hidden,
            )

    def _cancel_scan(self):
        """Cancel the current scan."""
        if self._scanner_service:
            self._scanner_service.cancel()

    def _on_progress(self, progress: ScanProgress):
        """Handle progress updates."""
        self.after(0, lambda: self._update_progress(progress))

    def _update_progress(self, progress: ScanProgress):
        """Update progress UI."""
        # Update label
        found = progress.large_files_found + progress.old_files_found + progress.duplicates_found
        self._progress_label.configure(
            text=f"Scanned: {progress.files_scanned} files | Found: {found} items"
        )

        # Update current file (truncate if too long)
        current = progress.current_file
        if len(current) > 80:
            current = "..." + current[-77:]
        self._current_file_label.configure(text=current)

    def _on_result(self, item: Union[FileInfo, DuplicateGroup]):
        """Handle individual result."""
        self.after(0, lambda: self._add_result_item(item))

    def _add_result_item(self, item: Union[FileInfo, DuplicateGroup]):
        """Add result item to the list."""
        self._results.append(item)

        # Create result row
        row = ctk.CTkFrame(self._results_frame)
        row.pack(fill="x", pady=2)

        # Checkbox
        var = ctk.BooleanVar(value=False)
        cb = ctk.CTkCheckBox(row, text="", variable=var, width=30)
        cb.pack(side="left", padx=5)
        row._selected_var = var

        if isinstance(item, DuplicateGroup):
            # Duplicate group
            info_text = f"Duplicate: {len(item.files)} copies ({format_bytes(item.size)} each)"
            savings_text = f"Potential savings: {format_bytes(item.potential_savings)}"

            info_label = ctk.CTkLabel(
                row,
                text=info_text,
                font=ctk.CTkFont(weight="bold"),
                anchor="w",
            )
            info_label.pack(side="left", padx=5, fill="x", expand=True)

            savings_label = ctk.CTkLabel(
                row,
                text=savings_text,
                text_color="#22C55E",
            )
            savings_label.pack(side="right", padx=5)

            # Show file paths in expandable section
            for f in item.files[:3]:  # Show first 3
                path_label = ctk.CTkLabel(
                    self._results_frame,
                    text=f"  └ {f.path}",
                    font=ctk.CTkFont(size=11),
                    text_color="gray",
                    anchor="w",
                )
                path_label.pack(fill="x", padx=40)

        else:
            # Single file
            name_label = ctk.CTkLabel(
                row,
                text=item.name,
                font=ctk.CTkFont(weight="bold"),
                anchor="w",
            )
            name_label.pack(side="left", padx=5)

            size_label = ctk.CTkLabel(
                row,
                text=format_bytes(item.size),
                text_color="gray",
            )
            size_label.pack(side="right", padx=5)

            path_label = ctk.CTkLabel(
                self._results_frame,
                text=f"  {item.path}",
                font=ctk.CTkFont(size=11),
                text_color="gray",
                anchor="w",
            )
            path_label.pack(fill="x", padx=40)

    def _on_complete(self, result):
        """Handle scan completion."""
        self.after(0, lambda: self._scan_complete(result))

    def _scan_complete(self, result):
        """Update UI when scan completes."""
        self._start_btn.configure(state="normal")
        self._cancel_btn.configure(state="disabled")
        self._delete_btn.configure(state="normal" if self._results else "disabled")
        self._export_btn.configure(state="normal" if self._results else "disabled")

        status = "Completed" if result.status == ScanStatus.COMPLETED else str(result.status.value)
        self._progress_label.configure(text=f"Scan {status}")
        self._progress_bar.set(1)

        # Update summary
        total_size = 0
        for item in self._results:
            if isinstance(item, DuplicateGroup):
                total_size += item.potential_savings
            else:
                total_size += item.size

        self._results_summary.configure(
            text=f"{len(self._results)} items | Total: {format_bytes(total_size)}"
        )

    def _clear_results(self):
        """Clear results list."""
        self._results.clear()
        for widget in self._results_frame.winfo_children():
            widget.destroy()
        self._results_summary.configure(text="")

    def _delete_selected(self):
        """Delete selected files."""
        # This would need a confirmation dialog and actual file deletion
        # For safety, we'll just show what would be deleted
        pass

    def _export_report(self):
        """Export scan results to file."""
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv")],
            title="Export Report",
        )

        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write("File Scanner Report\n")
                f.write("=" * 50 + "\n\n")

                for item in self._results:
                    if isinstance(item, DuplicateGroup):
                        f.write(f"Duplicate Group ({format_bytes(item.size)}):\n")
                        for file in item.files:
                            f.write(f"  - {file.path}\n")
                        f.write(f"  Potential savings: {format_bytes(item.potential_savings)}\n\n")
                    else:
                        f.write(f"{item.name} - {format_bytes(item.size)}\n")
                        f.write(f"  Path: {item.path}\n\n")

        except Exception as e:
            print(f"Export error: {e}")
