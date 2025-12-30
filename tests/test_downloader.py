# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Tests for downloader module."""
import os
import tempfile
from typing import Any

import types

import pytest

from get_songs.downloader import Downloader


class DummyYDL:
    """Dummy yt-dlp YoutubeDL for testing."""
    def __init__(self, opts: dict) -> None:
        self.opts = opts

    def extract_info(self, url: str, download: bool = False) -> dict:
        return {"title": "T", "ext": "mp3"}

    def download(self, urls: list) -> None:
        return None
    
    # support context manager protocol used by code under test
    def __enter__(self) -> "DummyYDL":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> bool:
        return False


class FailingYDL(DummyYDL):
    def extract_info(self, url: str, download: bool = False) -> dict:
        raise Exception("Download failed")


def test_download_single_track_monkeypatch(monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory) -> None:
    """Test downloading single track with monkeypatch."""
    # Monkeypatch yt_dlp.YoutubeDL to our dummy
    import yt_dlp

    monkeypatch.setattr(yt_dlp, "YoutubeDL", lambda opts: DummyYDL(opts))

    out = Downloader.download_single_track("http://x", str(tmp_path), {})
    assert out == "T.mp3"


def test_download_single_track_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: pytest.TempPathFactory) -> None:
    """Test downloading single track failure."""
    import yt_dlp

    monkeypatch.setattr(yt_dlp, "YoutubeDL", lambda opts: FailingYDL(opts))

    # Create a file to be found as fallback (but fallback removed)
    (tmp_path / "fallback.mp3").write_text("x")

    out = Downloader.download_single_track("http://x", str(tmp_path), {})
    assert out is None


def test_download_album_playlist_creates_and_lists(tmp_path: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> None:
    """Test downloading album playlist."""
    # monkeypatch downloader invocation then create sample mp3 files
    import yt_dlp

    monkeypatch.setattr(yt_dlp, "YoutubeDL", lambda opts: DummyYDL(opts))

    # create files to be discovered after download
    (tmp_path / "one.mp3").write_text("x")
    (tmp_path / "two.mp3").write_text("x")

    files = Downloader.download_album_playlist("http://pl", str(tmp_path), {})
    assert "one.mp3" in files
    assert "two.mp3" in files
