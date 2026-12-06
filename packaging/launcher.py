"""Entry script for the frozen application built by PyInstaller."""

import sys

from refkeeper.cli import main

if __name__ == "__main__":
    sys.exit(main())
