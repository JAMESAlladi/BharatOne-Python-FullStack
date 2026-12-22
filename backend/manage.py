#!/usr/bin/env python

"""
BharatOne - Enterprise Python Full-Stack Application

Django command-line utility for administrative tasks.
"""

import os
import sys


def main():
    """Run Django administrative tasks."""

    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE",
        "config.settings"
    )

    try:
        from django.core.management import (
            execute_from_command_line
        )

    except ImportError as exc:
        raise ImportError(
            "Django is not installed. "
            "Please install the required dependencies "
            "and activate your virtual environment."
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
