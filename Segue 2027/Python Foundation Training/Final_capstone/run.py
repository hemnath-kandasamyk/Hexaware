#!/usr/bin/env python3
"""Entry point for the Data Privacy and Consent Management System."""

from main.main_module import MainModule


def main() -> None:
    app = MainModule.create()
    app.run()


if __name__ == "__main__":
    main()
