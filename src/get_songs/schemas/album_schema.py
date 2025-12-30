# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""JSON schema for album YAML files."""
from typing import Dict, List, TypedDict


class AlbumSchema(TypedDict):
    album: str
    artist: str
    year: int
    genre: str
    label: str
    cover_url: str
    playlist_url: str
    tracks: List[str]


album_schema: Dict[str, object] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "Album",
    "type": "object",
    "required": [
        "album",
        "artist",
        "year",
        "genre",
        "label",
        "cover_url",
        "playlist_url",
        "tracks",
    ],
    "additionalProperties": False,
    "properties": {
        "album": {
            "type": "string",
            "minLength": 1,
            "description": "Album title",
        },
        "artist": {
            "type": "string",
            "minLength": 1,
            "description": "Artist name",
        },
        "year": {
            "type": "integer",
            "minimum": 1900,
            "maximum": 2100,
            "description": "Release year",
        },
        "genre": {
            "type": "string",
            "minLength": 1,
            "description": "Genre or genres",
        },
        "label": {
            "type": "string",
            "minLength": 1,
            "description": "Record label",
        },
        "cover_url": {
            "type": "string",
            "format": "uri",
            "minLength": 1,
            "description": "URL to album cover image",
        },
        "playlist_url": {
            "type": "string",
            "format": "uri",
            "minLength": 1,
            "description": "URL to a playlist or track",
        },
        "tracks": {
            "type": "array",
            "minItems": 1,
            "uniqueItems": True,
            "description": "Ordered list of track titles",
            "items": {"type": "string", "minLength": 1},
        },
    },
}
