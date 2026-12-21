#!/usr/bin/env python
"""Ponto de entrada: python scripts/ugc.py <comando> --help"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ugc.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
