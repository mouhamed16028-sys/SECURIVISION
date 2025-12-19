#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    """Run administrative tasks."""
    # Use development settings (explicit) to ensure dashboard app & templates are loaded
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
    # Small debug output to help diagnose settings / import issues when running tests/check
    if any(cmd in sys.argv for cmd in ('test', 'check', 'runserver')):
        print('DEBUG: DJANGO_SETTINGS_MODULE=', os.environ.get('DJANGO_SETTINGS_MODULE'))
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
