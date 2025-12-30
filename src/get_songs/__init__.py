# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""get_songs: Download audio with yt-dlp and embed rich ID3 metadata.

This package provides tools for downloading audio from various sources using yt-dlp
and embedding rich metadata (ID3 tags, cover art) into MP3 files.

Main entry point:
    main() - CLI entry point for download and generate commands
"""
from .cli import main

__all__ = ["main"]

