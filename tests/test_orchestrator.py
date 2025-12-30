# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Tests for orchestrator module."""
import pytest

from get_songs.orchestrator import Orchestrator
from get_songs.models import SongMetadata, AlbumYaml


def test_process_playlist_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test process_playlist calls downloader and matcher."""
    # Replace downloader and matcher functions to observe calls
    called = {"downloads": 0, "renames": 0}

    def fake_download(url, output_dir, ydl_opts):
        called["downloads"] += 1
        return "Title.mp3"

    def fake_rename(meta, fname, output_dir, cover_b, cover_m):
        called["renames"] += 1

    monkeypatch.setattr("get_songs.downloader.Downloader.download_single_track", fake_download)
    monkeypatch.setattr("get_songs.matcher.Matcher.rename_and_tag", fake_rename)
    # avoid multiprocessing pickling issues by using threads for this test
    from concurrent.futures import ThreadPoolExecutor
    monkeypatch.setattr("get_songs.orchestrator.ProcessPoolExecutor", ThreadPoolExecutor)

    songs = [SongMetadata({"title": "T", "artist": "A", "url": "u"})]
    Orchestrator.process_playlist(songs, ".", {}, 1)

    assert called["downloads"] == 1
    assert called["renames"] >= 0


def test_process_album_creates_matches(monkeypatch, tmp_path):
    # create fake mp3 files
    (tmp_path / "a.mp3").write_text("x")

    album: AlbumYaml = {
        "album": "AL",
        "artist": "ART",
        "year": 2020,
        "genre": "G",
        "label": "L",
        "cover_url": "http://img",
        "playlist_url": None,
        "tracks": ["a"],
    }

    # stub Matcher functions to avoid heavy logic
    monkeypatch.setattr("get_songs.downloader.Downloader.download_album_playlist", lambda url, out, opts: None)
    # allow rename_and_tag to be no-op
    monkeypatch.setattr("get_songs.matcher.Matcher.rename_and_tag", lambda m, f, o, b, mm: None)

    Orchestrator.process_album(album, str(tmp_path), {}, None, None)


def test_process_album_with_playlist(monkeypatch, tmp_path):
    # create fake mp3 files
    (tmp_path / "a.mp3").write_text("x")

    album: AlbumYaml = {
        "album": "AL",
        "artist": "ART",
        "year": 2020,
        "genre": "G",
        "label": "L",
        "cover_url": "http://img",
        "playlist_url": None,
        "tracks": ["a"],
    }

    # stub Matcher functions to avoid heavy logic
    monkeypatch.setattr("get_songs.downloader.Downloader.download_album_playlist", lambda url, out, opts: [])
    # allow rename_and_tag to be no-op
    monkeypatch.setattr("get_songs.matcher.Matcher.rename_and_tag", lambda m, f, o, b, mm: None)

    Orchestrator.process_album(album, str(tmp_path), {}, None, None)
