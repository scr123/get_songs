# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""YAML parsing and yt-dlp options generation.

This module provides utilities for:
- Parsing and validating YAML files against JSON schemas for albums and playlists
- Generating yt-dlp configuration options based on the parsed data
"""
import os
from typing import Dict, List, Tuple
import yaml
from jsonschema import validate  # pyre-ignore[21]

from .models import ParsedYaml, AlbumYaml, logger


class YAMLParser:
    @staticmethod
    def parse_yaml(filepath: str, schema_type: Dict[str, object]) -> ParsedYaml:
        """Parse YAML file and validate against schema.

        Args:
            filepath: Path to YAML file.
            schema_type: JSON schema for validation.

        Returns:
            Parsed YAML data.
        """
        with open(filepath, mode="r", encoding="utf-8") as fh:
            loaded = yaml.safe_load(fh)
        validate(instance=loaded, schema=schema_type)
        return loaded

    @staticmethod
    def gen_opts_and_urls(data: ParsedYaml, is_playlist: bool, output_dir: str) -> Tuple[Dict[str, object], List[str]]:
        """Generate yt-dlp options and URLs from parsed data.

        Args:
            data: Parsed YAML data.
            is_playlist: Whether data is playlist.
            output_dir: Output directory.

        Returns:
            Tuple of (options dict, urls list).
        """
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        base_opts: Dict[str, object] = {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "320",
                }
            ],
            "outtmpl": f"{output_dir}/%(title)s.%(ext)s",
            "logger": logger,
        }

        if is_playlist:
            urls = [item["url"] for item in data]  # type: ignore[misc]
            base_opts.update({"noplaylist": True, "writethumbnail": True})
            return base_opts, urls
        else:
            album: AlbumYaml = data  # type: ignore[assignment]
            playlist_url = album.get("playlist_url")
            urls = [playlist_url] if playlist_url else []
            base_opts.update({"noplaylist": False, "writethumbnail": True})
            return base_opts, urls
