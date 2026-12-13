#!/usr/bin/python3
"""Launcher installed as /usr/games/tuxotorpedo (and /usr/bin/tuxotorpedo) by the Debian package."""
import sys

sys.path.insert(0, "/usr/share/tuxotorpedo")

from tuxotorpedo.app import main  # noqa: E402

sys.exit(main())
