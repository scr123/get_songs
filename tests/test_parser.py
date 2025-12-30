# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Tests for parser module."""
import os
from get_songs.parser import YAMLParser
from get_songs.models import album_schema, playlist_schema, AlbumYaml


def test_parse_yaml_playlist() -> None:
    """Test parsing playlist YAML."""
    filepath = os.path.join(os.path.dirname(__file__), "..", "examples", "playlist_example.yaml")
    data = YAMLParser.parse_yaml(filepath, playlist_schema)
    assert isinstance(data, list)
    assert len(data) > 0


def test_parse_yaml_album() -> None:
    """Test parsing album YAML."""
    filepath = os.path.join(os.path.dirname(__file__), "..", "examples", "album_example.yaml")
    data = YAMLParser.parse_yaml(filepath, album_schema)
    assert isinstance(data, dict)
    assert "album" in data


def test_gen_opts_and_urls_playlist() -> None:
    """Test generating options and URLs for playlist."""
    data = [
        {"title": "A", "artist": "X", "url": "http://u/1"},
        {"title": "B", "artist": "Y", "url": "http://u/2"},
    ]
    opts, urls = YAMLParser.gen_opts_and_urls(data, True, ".")
    assert isinstance(opts, dict)
    assert urls == ["http://u/1", "http://u/2"]


def test_gen_opts_and_urls_album():
    album: AlbumYaml = {
        "album": "AL",
        "artist": "ART",
        "year": 2020,
        "genre": "G",
        "label": "L",
        "cover_url": "http://img",
        "playlist_url": "http://pl",
        "tracks": ["t1", "t2"],
    }
    opts, urls = YAMLParser.gen_opts_and_urls(album, False, ".")
    assert isinstance(opts, dict)
    assert urls == ["http://pl"]
