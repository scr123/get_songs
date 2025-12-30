# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Download helpers using yt-dlp.

This module provides:
- Single track downloading
- Album playlist downloading
- Automatic format conversion to MP3
- Thumbnail extraction for cover art
"""
from typing import Dict, List, Optional, Any
import os

import yt_dlp  # pyre-ignore[21]

from .models import logger


class Downloader:
    @staticmethod
    def download_single_track(url: str, output_dir: str, ydl_opts: Dict[str, Any]) -> Optional[str]:
        """Download a single track from URL.

        Args:
            url: URL to download.
            output_dir: Directory to save file.
            ydl_opts: yt-dlp options.

        Returns:
            Filename of downloaded file or None if failed.
        """
        logger.debug("Starting download of single track from %s", url)
        opts: Dict[str, Any] = dict(ydl_opts)
        opts["outtmpl"] = f"{output_dir}/%(title)s.%(ext)s"
        opts["noplaylist"] = True

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info: Any = ydl.extract_info(url, download=True)
                title: Optional[str] = info.get("title")
                if title:
                    filename: str = f"{title}.mp3"  # yt-dlp extracts to mp3
                    logger.debug("Downloaded single track %s -> %s", url, filename)
                    return filename
        except Exception as exc:
            logger.error("Failed to download single track %s: %s", url, exc)
            return None

    @staticmethod
    def download_album_playlist(url: str, output_dir: str, ydl_opts: Dict[str, Any]) -> List[str]:
        """Download an album playlist from URL.

        Args:
            url: Playlist URL.
            output_dir: Directory to save files.
            ydl_opts: yt-dlp options.

        Returns:
            List of downloaded filenames.
        """
        logger.debug("Starting download of album playlist from %s", url)
        opts: Dict[str, Any] = dict(ydl_opts)
        opts["outtmpl"] = f"{output_dir}/%(title)s.%(ext)s"
        opts.pop("noplaylist", None)

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
        except Exception as exc:
            logger.error("Failed to download album playlist %s: %s", url, exc)
            return []

        try:
            files: List[str] = [f for f in os.listdir(output_dir) if f.lower().endswith(".mp3")]
            logger.debug("download_album_playlist discovered %d mp3 files", len(files))
            return files
        except Exception as exc:
            logger.error("Failed to list output_dir %s: %s", output_dir, exc)
            return []
