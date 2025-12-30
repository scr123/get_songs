# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""JSON schema for playlist YAML files."""
from typing import Dict, List, TypedDict


class PlaylistItem(TypedDict):
    artist: str
    title: str
    url: str
    album: str
    genre: str
    year: int


# A playlist is an array of PlaylistItem objects
Playlist = List[PlaylistItem]


# JSON schema: typed as a Dict[str, object]
playlist_schema: Dict[str, object] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "Playlist",
    "type": "array",
    "minItems": 1,
    "items": {
        "type": "object",
        "required": [
            "artist",
            "title",
            "url",
            "album",
            "genre",
            "year",
        ],
        "additionalProperties": False,
        "properties": {
            "artist": {"type": "string", "minLength": 1},
            "title": {"type": "string", "minLength": 1},
            "url": {"type": "string", "format": "uri", "minLength": 1},
            "album": {"type": "string", "minLength": 1},
            "genre": {"type": "string", "minLength": 1},
            "year": {"type": "integer", "minimum": 1900, "maximum": 2100},
        },
    },
}
