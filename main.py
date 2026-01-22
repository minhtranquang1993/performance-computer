#!/usr/bin/env python3
"""
Performance Monitor - Cross-platform system monitoring application.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.gui.app import PerformanceMonitorApp


def main():
    """Application entry point."""
    app = PerformanceMonitorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
