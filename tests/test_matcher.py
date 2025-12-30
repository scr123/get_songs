# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Tests for matcher module."""
import os
import tempfile

import pytest

from get_songs.matcher import Matcher
from get_songs.models import SongMetadata


def test_normalize_basic() -> None:
    """Test basic text normalization."""
    s = "Song (Official Video)"
    out = Matcher._normalize_text_for_matching(s)
    assert "song" in out
    assert "official" not in out


def test_normalize_empty() -> None:
    """Test normalization with empty string."""
    out = Matcher._normalize_text_for_matching("")
    assert out == ""


def test_extract_title_prefers_exact(tmp_path) -> None:
    """Test extracting title with exact match."""
    d = tmp_path
    (d / "Song.mp3").write_text("x")
    (d / "Another.mp3").write_text("x")

    meta: SongMetadata = SongMetadata({"title": "Song"})
    res = Matcher.extract_title(str(d), meta)
    assert res == "Song"


def test_extract_title_no_dir(tmp_path) -> None:
    """Test extracting title with non-existent directory."""
    meta: SongMetadata = SongMetadata({"title": "Song"})
    res = Matcher.extract_title(str(tmp_path / "nonexistent"), meta)
    assert res is None


def test_extract_title_empty_dir(tmp_path) -> None:
    """Test extracting title with empty directory."""
    meta: SongMetadata = SongMetadata({"title": "Song"})
    res = Matcher.extract_title(str(tmp_path), meta)
    assert res is None


def test_extract_title_no_title(tmp_path) -> None:
    """Test extracting title with no title in metadata."""
    d = tmp_path
    (d / "Song.mp3").write_text("x")

    meta: SongMetadata = SongMetadata({})
    res = Matcher.extract_title(str(d), meta)
    assert res == "Song"


def test_extract_title_multiple_exact(tmp_path) -> None:
    """Test extracting title with multiple exact normalized matches."""
    d = tmp_path
    (d / "Song (Official).mp3").write_text("x")
    (d / "Song (Live).mp3").write_text("x")

    meta: SongMetadata = SongMetadata({"title": "Song"})
    res = Matcher.extract_title(str(d), meta)
    assert res is not None


def test_match_files_to_metadata():
    files = ["One.mp3", "Two.mp3", "Three.mp3"]
    songs = [SongMetadata({"title": "One"}), SongMetadata({"title": "Two"})]
    matches = Matcher.match_files_to_metadata(songs, files, ".")
    assert len(matches) == 2
    assert matches[0][1].endswith("One.mp3")
    assert matches[1][1].endswith("Two.mp3")


def test_match_files_to_metadata_no_title():
    files = ["One.mp3"]
    songs = [SongMetadata({})]
    matches = Matcher.match_files_to_metadata(songs, files, ".")
    assert len(matches) == 0


def test_safe_two_phase_rename(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("hello")
    dst = tmp_path / "b.txt"
    ok = Matcher._safe_two_phase_rename(str(src), str(dst))
    assert ok is True
    assert not src.exists()
    assert dst.exists()


def test_safe_two_phase_rename_src_missing(tmp_path):
    src = tmp_path / "missing.txt"
    dst = tmp_path / "b.txt"
    ok = Matcher._safe_two_phase_rename(str(src), str(dst))
    assert ok is False


def test_safe_two_phase_rename_dst_exists(tmp_path):
    src = tmp_path / "a.txt"
    src.write_text("hello")
    dst = tmp_path / "b.txt"
    dst.write_text("existing")
    ok = Matcher._safe_two_phase_rename(str(src), str(dst))
    assert ok is False
    assert src.exists()  # should be restored
    assert dst.exists()
