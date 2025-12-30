# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Command-line interface for get_songs.

Provides two main commands:
- download: Download songs from a YAML file (album or playlist) and embed metadata
- generate: Generate album or playlist YAML files using AI based on a text description

Supports both subcommand style (download/generate) and legacy compatibility.
"""
import argparse
import asyncio
import logging
import os
import sys
from typing import Optional, List, Any, Dict

from .models import logger, PlaylistYaml, SongMetadata, AlbumYaml
from .schemas.album_schema import album_schema
from .schemas.playlist_schema import playlist_schema
from .parser import YAMLParser
from .metadata import MetadataManager
from .orchestrator import Orchestrator
from .ai_client import AIClient


def get_project_root() -> str:
    """Get the project root directory."""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _parse_log_level(level: Optional[str], verbose: bool, quiet: bool) -> int:
    """Parse logging level from string or flags.

    Args:
        level: Logging level string or None.
        verbose: Verbose flag.
        quiet: Quiet flag.

    Returns:
        Logging level integer.
    """
    import logging

    if level:
        try:
            return int(level)
        except Exception:
            return getattr(logging, level.upper(), logging.INFO)
    if verbose:
        return logging.DEBUG
    if quiet:
        return logging.ERROR
    return logging.INFO


def _handle_generate(args: argparse.Namespace) -> None:
    """Handle the generate command."""
    async def _generate() -> None:
        logger.info("Generating %s YAML using AI", args.type)
        client = AIClient()
        if args.type == 'album':
            yaml_content = await client.generate_album_yaml(args.prompt)
        else:
            yaml_content = await client.generate_playlist_yaml(args.prompt)

        output_file = args.output or os.path.join(get_project_root(), "output", f"generated_{args.type}.yaml")
        client.save_yaml(yaml_content, output_file)
        logger.info("Generated YAML saved to %s", output_file)
    
    asyncio.run(_generate())


def _handle_download(args: argparse.Namespace) -> None:
    """Handle the download command."""
    logger.info("Starting download from %s", args.file)
    data: Any = None
    is_playlist: bool = False
    try:
        data = YAMLParser.parse_yaml(args.file, album_schema)
        is_playlist = False
        logger.debug("Parsed as album YAML")
    except Exception:
        try:
            data = YAMLParser.parse_yaml(args.file, playlist_schema)
            is_playlist = True
            logger.debug("Parsed as playlist YAML")
        except Exception:
            logger.error("Input YAML did not match album or playlist schema. Exiting.")
            sys.exit(1)

    ydl_opts: Dict[str, Any]
    urls: List[str]
    ydl_opts, urls = YAMLParser.gen_opts_and_urls(data, is_playlist, args.output)
    logger.debug("Generated yt-dlp options and %d URLs", len(urls))

    cover_bytes: Optional[bytes] = None
    cover_mime: Optional[str] = None
    if not is_playlist and isinstance(data, dict):
        logger.debug("Fetching cover image for album")
        cover_bytes, cover_mime = MetadataManager.get_image_data_from_url(data.get("cover_url"))  # type: ignore[arg-type]

    if is_playlist:
        logger.info("Processing playlist with %d songs", len(data))
        playlist: PlaylistYaml = data  # type: ignore[assignment]
        songs: List[SongMetadata] = []
        for idx, item in enumerate(playlist):
            songs.append(
                SongMetadata(
                    {
                        "artist": item["artist"],
                        "title": item["title"],
                        "album": item.get("album"),
                        "genre": item.get("genre"),
                        "year": item.get("year"),
                        "track_number": idx + 1,
                        "total_tracks": len(playlist),
                        "url": item.get("url"),
                    }
                )
            )
        Orchestrator.process_playlist(songs, args.output, ydl_opts, args.num_workers)
    else:
        logger.info("Processing album '%s' by '%s'", data.get("album"), data.get("artist"))
        album: AlbumYaml = data  # type: ignore[assignment]
        Orchestrator.process_album(album, args.output, ydl_opts, cover_bytes, cover_mime)

    if not args.skip_cleanup:
        logger.debug("Cleaning up temporary files")
        Orchestrator.cleanup_temp_files(args.output)


def main() -> None:
    """Main entry point for the CLI."""
    parser: argparse.ArgumentParser = argparse.ArgumentParser(description="Download audio with yt-dlp and embed ID3 metadata.")
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Download command
    download_parser = subparsers.add_parser('download', help='Download songs from YAML file')
    download_parser.add_argument("-f", "--file", type=str, default="songs.yaml", help="Input YAML file (album or playlist).")
    download_parser.add_argument("-o", "--output", type=str, default=os.path.join(get_project_root(), "output"), help="Output directory for MP3 files.")
    download_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging (DEBUG).")
    download_parser.add_argument("-q", "--quiet", action="store_true", help="Quiet mode (ERROR).")
    download_parser.add_argument("-n", "--num-workers", type=int, default=4, help="Number of worker processes.")
    download_parser.add_argument("--log-level", type=str, default=None, help="Logging level override (e.g. DEBUG or 10).")
    download_parser.add_argument("--skip-cleanup", action="store_true", help="Skip cleanup of leftover yt-dlp files.")

    # Generate command
    generate_parser = subparsers.add_parser('generate', help='Generate YAML file using AI')
    generate_parser.add_argument("type", choices=['album', 'playlist'], help="Type of YAML to generate")
    generate_parser.add_argument("prompt", help="Description of the album or playlist to generate")
    generate_parser.add_argument("-o", "--output", type=str, default=None, help="Output YAML file (default: output/generated_<type>.yaml in project directory)")
    generate_parser.add_argument("-v", "--verbose", action="store_true", help="Verbose logging (DEBUG).")
    generate_parser.add_argument("-q", "--quiet", action="store_true", help="Quiet mode (ERROR).")
    generate_parser.add_argument("--log-level", type=str, default=None, help="Logging level override (e.g. DEBUG or 10).")

    args: argparse.Namespace = parser.parse_args()

    # Require a subcommand
    if not args.command:
        parser.print_help()
        sys.exit(1)

    logger.setLevel(_parse_log_level(args.log_level, args.verbose, args.quiet))
    logging.getLogger().setLevel(logger.level)

    if args.command == 'generate':
        _handle_generate(args)
    else:
        _handle_download(args)


if __name__ == "__main__":
    main()
