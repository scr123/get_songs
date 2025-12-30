# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""ID3 metadata and image utilities for MP3 files.

This module handles:
- Embedding ID3 tags (title, artist, album, track number, genre, year)
- Embedding album artwork as APIC frames
- Downloading and validating cover images from URLs
- MIME type detection and conversion
"""
from typing import Optional, Tuple, Any
from PIL import Image  # pyre-ignore[21]
import requests

from mutagen.id3 import (  # pyre-ignore[21]
    ID3,
    APIC,
    TALB,
    TCON,
    TDRC,
    TIT2,
    TRCK,
    TPE1,
)
from mutagen.mp3 import MP3  # pyre-ignore[21]

from .models import logger, SongMetadata


class MetadataManager:
    @staticmethod
    def update_mp3_metadata_and_art(
        mp3_file_path: str,
        image_bytes: Optional[bytes],
        mime_type: Optional[str],
        metadata: SongMetadata,
    ) -> None:
        """Update MP3 file with ID3 metadata and cover art.

        Args:
            mp3_file_path: Path to MP3 file.
            image_bytes: Cover image bytes.
            mime_type: MIME type of image.
            metadata: Song metadata.
        """
        try:
            audio: Any = MP3(mp3_file_path, ID3=ID3)
        except Exception as exc:
            logger.exception("Failed to open MP3 file '%s': %s", mp3_file_path, exc)
            return

        try:
            if audio.tags is None:
                audio.add_tags()
        except Exception:
            pass
        except Exception as exc:
            logger.exception("Error ensuring ID3 tags for '%s': %s", mp3_file_path, exc)
            return

        tags = audio.tags
        if tags is None:
            logger.error("audio.tags is None after add_tags() for '%s'", mp3_file_path)
            return

        try:
            title = metadata.get("title")
            if title:
                tags.setall("TIT2", [TIT2(encoding=3, text=[title])])

            artist = metadata.get("artist")
            if artist:
                tags.setall("TPE1", [TPE1(encoding=3, text=[artist])])

            album = metadata.get("album")
            if album:
                tags.setall("TALB", [TALB(encoding=3, text=[album])])

            tn = metadata.get("track_number")
            tt = metadata.get("total_tracks")
            if tn is not None:
                if tt is not None:
                    tags.setall("TRCK", [TRCK(encoding=3, text=[f"{tn}/{tt}"])])
                else:
                    tags.setall("TRCK", [TRCK(encoding=3, text=[str(tn)])])

            year = metadata.get("year")
            if year is not None:
                tags.setall("TDRC", [TDRC(encoding=3, text=[str(year)])])

            genre = metadata.get("genre")
            if genre:
                tags.setall("TCON", [TCON(encoding=3, text=[str(genre)])])
        except Exception as exc:
            logger.exception("Failed to set textual ID3 frames for '%s': %s", mp3_file_path, exc)

        try:
            tags.delall("APIC")
            if image_bytes and mime_type:
                tags.add(APIC(encoding=3, mime=mime_type, type=3, desc="Cover", data=image_bytes))
        except Exception as exc:
            logger.exception("Failed to set APIC frame for '%s': %s", mp3_file_path, exc)

        try:
            audio.save(v2_version=3)
            logger.info("Saved ID3 tags for '%s'", mp3_file_path)
        except Exception as exc:
            logger.exception("Failed to save MP3 '%s': %s", mp3_file_path, exc)

    @staticmethod
    def get_image_data_from_url(image_url: Optional[str]) -> Tuple[Optional[bytes], Optional[str]]:
        """Download and validate image from URL.

        Args:
            image_url: URL of image.

        Returns:
            Tuple of (image bytes, mime type).
        """
        if not image_url:
            return None, None

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.36'
        }
        try:
            r = requests.get(image_url, headers=headers, stream=True, timeout=15.0)
            r.raise_for_status()
            data = r.content
            try:
                import io
                with Image.open(io.BytesIO(data)) as img:
                    fmt = (img.format or "").lower()
                    if not fmt:
                        logger.warning("Pillow could not determine format for %s", image_url)
                        return None, None
                    mime = Image.MIME.get(img.format)
                    if not mime:
                        mime = "image/jpeg" if fmt == "jpeg" else f"image/{fmt}"
                    return data, mime
            except Exception:
                logger.warning("Failed to identify image format for %s", image_url)
                return None, None
        except requests.exceptions.RequestException as exc:
            logger.exception("Failed to download image %s: %s", image_url, exc)
            return None, None
        except Exception as exc:
            logger.exception("Failed to open image from %s: %s", image_url, exc)
            return None, None
