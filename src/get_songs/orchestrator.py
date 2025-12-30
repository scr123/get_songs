# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""High-level orchestrators for album and playlist processing.

This module coordinates the overall workflow for downloading and tagging music:
- Processing playlists with parallel worker pools
- Processing albums with metadata and cover art
- Matching downloaded files to metadata
- Cleaning up temporary files generated during processing
"""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from typing import List, Optional, Dict, Any
import os
import sys

from .models import SongMetadata, AlbumYaml, logger
from .downloader import Downloader
from .matcher import Matcher


def _rename_and_tag_task(
    task: tuple[SongMetadata, str, Optional[bytes], Optional[str]],
    output_dir: str,
) -> None:
    """Helper function to rename and tag a single track task."""
    meta, fname, cover_bytes, cover_mime = task
    Matcher.rename_and_tag(meta, fname, output_dir, cover_bytes, cover_mime)


class Orchestrator:
    @staticmethod
    def process_playlist(
        songs: List[SongMetadata],
        output_dir: str,
        ydl_opts: Dict[str, Any],
        num_workers: int,
    ) -> None:
        """Process a playlist by downloading and tagging songs.

        Args:
            songs: List of song metadata.
            output_dir: Directory to save downloaded files.
            ydl_opts: Options for yt-dlp downloader.
            num_workers: Number of parallel workers.
        """
        logger.info("Starting playlist processing with %d songs using %d workers", len(songs), num_workers)
        urls: List[str] = [s.get("url") or "" for s in songs]
        worker = partial(Downloader.download_single_track, output_dir=output_dir, ydl_opts=ydl_opts)
        with ProcessPoolExecutor(max_workers=max(1, num_workers)) as ex:
            filenames: List[Optional[str]] = list(ex.map(worker, urls))

        logger.debug("Download phase completed, %d files downloaded", len([f for f in filenames if f]))

        tasks: List[tuple[SongMetadata, str, Optional[bytes], Optional[str]]] = []
        failed_downloads = []
        for meta, fname in zip(songs, filenames):
            if not fname:
                logger.error("Download failed for '%s'", meta.get("title"))
                failed_downloads.append(meta.get("title") or "Unknown")
                continue
            # yt-dlp downloads thumbnails alongside videos; try to find and load one for embedding
            base = fname[:-4]  # remove .mp3
            thumb_path = None
            for ext in ['.jpg', '.jpeg', '.webp', '.png']:
                candidate = os.path.join(output_dir, base + ext)
                if os.path.exists(candidate):
                    thumb_path = candidate
                    break
            cover_bytes_task = None
            cover_mime_task = None
            if thumb_path:
                try:
                    with open(thumb_path, 'rb') as f:
                        cover_bytes_task = f.read()
                    # Simple mime detection
                    if thumb_path.lower().endswith('.jpg') or thumb_path.lower().endswith('.jpeg'):
                        cover_mime_task = 'image/jpeg'
                    elif thumb_path.lower().endswith('.png'):
                        cover_mime_task = 'image/png'
                    elif thumb_path.lower().endswith('.webp'):
                        cover_mime_task = 'image/webp'
                    os.remove(thumb_path)  # Clean up thumbnail file
                    logger.debug("Loaded thumbnail for %s", fname)
                except Exception as exc:
                    logger.warning("Failed to read thumbnail %s: %s", thumb_path, exc)
            tasks.append((meta, fname, cover_bytes_task, cover_mime_task))

        if failed_downloads:
            logger.error("Exiting due to failed downloads: %s", ", ".join(failed_downloads))
            sys.exit(1)

        logger.debug("Prepared %d tagging tasks", len(tasks))
        with ProcessPoolExecutor(max_workers=max(1, num_workers)) as ex:
            list(ex.map(partial(_rename_and_tag_task, output_dir=output_dir), tasks))
        logger.info("Playlist processing completed")

    @staticmethod
    def process_album(
        album: AlbumYaml,
        output_dir: str,
        ydl_opts: Dict[str, Any],
        cover_bytes: Optional[bytes],
        cover_mime: Optional[str],
    ) -> None:
        """Process an album by downloading playlist and tagging tracks.

        Args:
            album: Album metadata.
            output_dir: Directory to save downloaded files.
            ydl_opts: Options for yt-dlp downloader.
            cover_bytes: Cover image bytes.
            cover_mime: MIME type of cover image.
        """
        logger.info("Starting album processing for '%s' by '%s'", album.get("album"), album.get("artist"))
        playlist_url: Optional[str] = album.get("playlist_url")
        if playlist_url:
            logger.debug("Downloading album playlist from %s", playlist_url)
            downloaded_files = Downloader.download_album_playlist(playlist_url, output_dir, ydl_opts)
            if not downloaded_files:
                logger.error("Failed to download any files from album playlist %s", playlist_url)
                sys.exit(1)

        files: List[str] = [f for f in os.listdir(output_dir) if f.lower().endswith(".mp3")]
        logger.debug("Found %d MP3 files in output directory", len(files))
        if not files:
            logger.error("No MP3 files found in output directory after download")
            sys.exit(1)
        
        tracks: List[str] = album.get("tracks", [])
        songs: List[SongMetadata] = []
        total: int = len(tracks)
        for idx, t in enumerate(tracks):
            songs.append(
                SongMetadata(
                    {
                        "artist": album["artist"],
                        "title": t,
                        "album": album["album"],
                        "genre": album.get("genre"),
                        "year": album.get("year"),
                        "track_number": idx + 1,
                        "total_tracks": total,
                    }
                )
            )

        matches: List[tuple[SongMetadata, str]] = Matcher.match_files_to_metadata(songs, files, output_dir)
        logger.debug("Matched %d songs to files", len(matches))

        for meta, fname in matches:
            Matcher.rename_and_tag(meta, fname, output_dir, cover_bytes, cover_mime)
        logger.info("Album processing completed")

    @staticmethod
    def cleanup_temp_files(output_dir: str) -> None:
        """Clean up temporary files left by the download process.

        Args:
            output_dir: Directory to clean up.
        """
        logger.debug(f"cleanup_temp_files: scanning '{output_dir}'")

        leftover_exts: set[str] = {".webp", ".jpg", ".info.json", ".part", ".ytdl", ".temp"}

        try:
            for f in os.listdir(output_dir):
                p: str = os.path.join(output_dir, f)
                _, ext = os.path.splitext(f)
                if ext.lower() in leftover_exts and os.path.isfile(p):
                    logger.debug(f"cleanup_temp_files: removing '{p}'")
                    os.remove(p)
        except Exception as exc:
            logger.exception("cleanup_temp_files failed in '%s': %s", output_dir, exc)
