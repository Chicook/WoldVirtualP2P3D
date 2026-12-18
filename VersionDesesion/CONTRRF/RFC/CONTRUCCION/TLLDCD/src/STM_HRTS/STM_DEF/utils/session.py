"""Inert compatibility module for legacy imports.

This module performs no implicit network access, subprocess execution, or
dynamic code loading. Callers must use an explicitly configured, reviewed
session client when network access is required.
"""
from __future__ import annotations

# Retained for compatibility with code that imported this constant.
DEFAULT_TIMEOUT = 20

__all__ = ["DEFAULT_TIMEOUT"]
