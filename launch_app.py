#!/usr/bin/env python3
"""
Enhanced Time Series Analysis Desktop Application Launcher.

This script verifies the presence of required Python packages and launches
the Tkinter-based enhanced_desktop_app.py application.

Usage:
    python launch_app.py
"""

import sys
import os
import subprocess
from pathlib import Path


def check_requirements() -> bool:
    """
    Verify that required dependencies are installed in the current environment.

    Returns:
        bool: True if all requirements are present; False otherwise.
    """
    required_packages = [
        'pandas', 'numpy', 'matplotlib', 'yfinance', 'statsmodels'
    ]

    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        print("❌ Missing required packages:")
        for package in missing_packages:
            print(f" - {package}")
        print("\n📦 Install missing packages with:")
        print(" pip install -r requirements_enhanced.txt")
        return False

    return True


def main():
    """
    Main launcher routine:
        - Validates that the application file exists.
        - Checks Python dependencies.
        - Launches the desktop application using the current interpreter.
    """
    print("🚀 Starting Enhanced Time Series Analysis Desktop Application...")

    # Ensure we're in the application directory
    app_file = Path("enhanced_desktop_app.py")
    if not app_file.exists():
        print("❌ Error: enhanced_desktop_app.py not found!")
        print(" Please run this script from the application directory.")
        return

    # Validate dependencies before launching
    if not check_requirements():
        return

    # Launch application
    try:
        print("✅ All requirements satisfied. Launching application...")
        os.system(f"{sys.executable} enhanced_desktop_app.py")
    except KeyboardInterrupt:
        print("\n👋 Application closed by user")
    except Exception as e:
        print(f"❌ Error launching application: {e}")


if __name__ == "__main__":
    main()
