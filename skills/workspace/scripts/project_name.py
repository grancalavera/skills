"""The project-name rule that add and remove share.

A project name becomes a folder under <root>/projects/, so it may hold only
letters, digits, '-' and '_': no separators, no '..', no absolute paths.
"""

import re
import sys

NAME = re.compile(r"[A-Za-z0-9_-]+")


def check_name(name: str) -> None:
    """Exit with a message unless name is a valid project name."""
    if not NAME.fullmatch(name):
        sys.exit(f"'{name}' isn't a valid project name. Use letters, digits, '-' and '_'.")
