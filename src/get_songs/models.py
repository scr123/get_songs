# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Common models, types, and logger for the get_songs package.

Provides:
- Shared logger configuration used across all modules
- TypedDict definitions for YAML structures (albums, playlists)
- Type aliases for parsed YAML data
- SongMetadata type for track information
"""
from typing import Any, List, Optional, TypedDict
import logging

# ---------------------------
# Logger configuration
# ---------------------------
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()],
)
logger: logging.Logger = logging.getLogger(__name__)


# ---------------------------
# TypedDict models
# ---------------------------
class PlaylistItem(TypedDict):
    artist: str
    title: str
    url: str
    album: str
    genre: str
    year: int


PlaylistYaml = List[PlaylistItem]


class AlbumYaml(TypedDict):
    album: str
    artist: str
    year: int
    genre: str
    label: str
    cover_url: str
    playlist_url: str
    tracks: List[str]


class SongMetadata(TypedDict, total=False):
    artist: str
    title: str
    album: Optional[str]
    genre: Optional[str]
    year: Optional[int]
    track_number: Optional[int]
    total_tracks: Optional[int]
    url: Optional[str]


ParsedYaml = Any


# Import JSON schema constants (schemas live in the package schemas/)
try:
    from .schemas.album_schema import album_schema  # type: ignore
except Exception:
    album_schema = {}

try:
    from .schemas.playlist_schema import playlist_schema  # type: ignore
except Exception:
    playlist_schema = {}
