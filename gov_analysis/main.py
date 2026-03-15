import sys
import argparse
from typing import Optional


def main():
    parser = argparse.ArgumentParser(description="GovAnalysis - Congressional Data Platform")
    parser.add_argument(
        "interface",
        nargs="?",
        choices=["gui", "tui", "cli"],
        default="gui",
        help="Interface to run: gui (default), tui, or cli",
    )
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")

    args = parser.parse_args()

    if args.interface == "gui":
        print("Starting GUI...")
        from gov_analysis.interface.gui import run_gui

        run_gui()
    elif args.interface == "tui":
        print("Starting TUI...")
        from gov_analysis.interface.tui import GovAnalysisTUI

        app = GovAnalysisTUI()
        app.run()
    else:
        print("Use CLI commands via: python -m gov_analysis.cli")
        print("Available commands:")
        print("  init-db          - Initialize database")
        print("  sync-trades      - Sync stock trades")
        print("  sync-donations   - Sync donations")
        print("  build-graph      - Build knowledge graph")
        print("  vectorize        - Vectorize data")
        print("  search           - Search data")


if __name__ == "__main__":
    main()
