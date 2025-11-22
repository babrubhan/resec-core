#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    # Resolve absolute project root (directory containing manage.py)
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    # Ensure project root is added to Python path
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)

    # Ensure backend directory is on PYTHONPATH (core/backend)
    BACKEND_DIR = os.path.join(BASE_DIR, 'resec')
    if os.path.exists(BACKEND_DIR) and BACKEND_DIR not in sys.path:
        sys.path.insert(0, BACKEND_DIR)

    # Set correct Django settings module
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'resec.settings')

    # Display ASCII art if available
    ART_PATH = os.path.join(BASE_DIR, 'static', 'art', 'resec.txt')
    if os.path.exists(ART_PATH):
        try:
            with open(ART_PATH, 'r') as f:
                print(f.read())
        except Exception:
            pass  # Never block startup due to banner failure

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django could not be imported. Ensure it is installed and "
            "available on your PYTHONPATH. If using a virtual "
            "environment, make sure it is activated."
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
