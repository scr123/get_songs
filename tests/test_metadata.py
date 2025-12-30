# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Tests for metadata module."""
import io
from typing import Any
from PIL import Image
import pytest

from get_songs.metadata import MetadataManager


def make_image_bytes() -> bytes:
    """Create test image bytes."""
    b = io.BytesIO()
    img = Image.new("RGB", (10, 10), color=(255, 0, 0))
    img.save(b, format="JPEG")
    return b.getvalue()


def test_get_image_data_from_url_monkeypatch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test getting image data from URL with monkeypatch."""
    data = make_image_bytes()

    class Resp:
        content = data

        def raise_for_status(self) -> None:
            return None

    def fake_get(url: str, headers: Any = None, stream: Any = None, timeout: Any = None) -> "Resp":
        return Resp()

    import requests

    monkeypatch.setattr(requests, "get", fake_get)

    img_bytes, mime = MetadataManager.get_image_data_from_url("http://x")
    assert img_bytes is not None
    assert mime is not None


def test_get_image_data_from_url_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test getting image data from URL failure."""
    def fake_get(url: str, headers: Any = None, stream: Any = None, timeout: Any = None) -> None:
        raise Exception("Network error")

    import requests

    monkeypatch.setattr(requests, "get", fake_get)

    img_bytes, mime = MetadataManager.get_image_data_from_url("http://x")
    assert img_bytes is None
    assert mime is None


def test_update_mp3_metadata_and_art_missing_file(tmp_path):
    # ensure missing mp3 path is handled gracefully (no exception)
    p = tmp_path / "nope.mp3"
    MetadataManager.update_mp3_metadata_and_art(str(p), None, None, {})
