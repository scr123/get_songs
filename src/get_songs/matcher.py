# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""Matching, renaming and title extraction utilities.

This module provides fuzzy matching and normalization for:
- Matching song metadata to downloaded files
- Extracting titles from video files with confidence scoring
- Normalizing text for better fuzzy matching (removes noise like '(official video)', etc.)
- Safely renaming files with collision detection
"""
import os
import re
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process, utils  # pyre-ignore[21]

from .models import logger, SongMetadata
from .metadata import MetadataManager


class Matcher:
    @staticmethod
    def _normalize_text_for_matching(s: str) -> str:
        """Normalize text for fuzzy matching by removing noise.

        Args:
            s: Input string.

        Returns:
            Normalized string.
        """
        if not s:
            return ""
        out = s.lower()
        out = re.sub(r"\.(mp3|wav|m4a|flac|aac)$", "", out, flags=re.IGNORECASE)
        # Common noise patterns in YouTube video titles that should be removed for better matching
        noise_patterns = [
            r"\(official video\)",
            r"\(official music video\)",
            r"\(official audio\)",
            r"\(audio\)",
            r"\[official video\]",
            r"\[official music video\]",
            r"\[official audio\]",
            r"\[audio\]",
            r"\(lyrics\)",
            r"\[lyrics\]",
            r"\(hd\)",
            r"\[hd\]",
            r"feat\.",
            r"ft\.",
        ]
        for pat in noise_patterns:
            out = re.sub(pat, "", out)
        out = re.sub(r"^[0-9]{1,2}\s*[-_.]\s*", "", out)
        out = re.sub(r"^[0-9]{1,2}\s+", "", out)
        out = re.sub(r"[\-_/\\]+", " ", out)
        out = re.sub(r"\([^)]*\)", "", out)
        out = re.sub(r"\[[^]]*\]", "", out)
        out = re.sub(r"[^0-9a-z\s]", "", out)
        out = re.sub(r"\s+", " ", out).strip()
        return out

    @staticmethod
    def extract_title(directory_path: str, metadata: SongMetadata, ext: str = ".mp3") -> Optional[str]:
        """Extract the best matching title from files in directory.

        Args:
            directory_path: Directory to search.
            metadata: Song metadata.
            ext: File extension.

        Returns:
            Best matching filename without extension.
        """
        try:
            files = [f for f in os.listdir(directory_path) if f.lower().endswith(ext.lower())]
        except FileNotFoundError:
            logger.error("Directory not found when extracting title: %s", directory_path)
            return None

        if not files:
            logger.debug("No files with extension %s found in %s", ext, directory_path)
            return None

        target = metadata.get("title") or ""
        if not target:
            files.sort(key=lambda fn: os.path.getmtime(os.path.join(directory_path, fn)), reverse=True)
            chosen = files[0]
            logger.debug("No metadata title; defaulting to newest file: %s", chosen)
            return chosen[: -len(ext)] if chosen.lower().endswith(ext.lower()) else chosen

        normalized_map: Dict[str, str] = {}
        for fn in files:
            base = fn[: -len(ext)] if fn.lower().endswith(ext.lower()) else fn
            normalized_map[base] = Matcher._normalize_text_for_matching(base)

        norm_target = Matcher._normalize_text_for_matching(target)

        exact_matches: List[str] = [base for base, norm in normalized_map.items() if norm == norm_target]
        if exact_matches:
            if len(exact_matches) == 1:
                logger.debug("Exact normalized match found: %s -> %s", exact_matches[0], target)
                return exact_matches[0]
            else:
                best = process.extractOne(query=target, choices=exact_matches, scorer=fuzz.WRatio, processor=utils.default_process)
                if best:
                    logger.debug("Multiple exact normalized matches; picked %s for target %s (score=%s)", best[0], target, best[1])
                    return best[0]

        try:
            choices = list(normalized_map.keys())
            scored: List[Tuple[str, float]] = []
            # Calculate fuzzy similarity scores between normalized target and each candidate
            for candidate in choices:
                cand_norm = normalized_map[candidate]
                if cand_norm and norm_target:
                    score = fuzz.WRatio(norm_target, cand_norm)
                else:
                    score = fuzz.WRatio(target, candidate)
                scored.append((candidate, float(score)))

            scored.sort(key=lambda t: t[1], reverse=True)
            best_candidate, best_score = scored[0]
            logger.debug("extract_title best candidate=%s score=%.2f for target=%s", best_candidate, best_score, target)

            if best_score < 50.0:
                logger.warning("Low confidence match (%.2f) for title '%s' — returning best candidate '%s' anyway", best_score, target, best_candidate)

            return best_candidate
        except Exception as exc:
            logger.error("Exception during extract_title matching: %s", exc)
            return None

    @staticmethod
    def match_files_to_metadata(songs: List[SongMetadata], filenames: List[str], output_dir: str) -> List[Tuple[SongMetadata, str]]:
        """Match songs to downloaded files.

        Args:
            songs: List of song metadata.
            filenames: List of filenames.
            output_dir: Output directory.

        Returns:
            List of (metadata, filename) tuples.
        """
        logger.debug("Starting file matching for %d songs and %d files", len(songs), len(filenames))
        matches: List[Tuple[SongMetadata, str]] = []
        used: set[str] = set()
        norm_map: Dict[str, str] = {}
        for fn in filenames:
            base = fn[:-4] if fn.lower().endswith(".mp3") else fn
            norm_map[base] = Matcher._normalize_text_for_matching(base)

        for meta in songs:
            title = meta.get("title") or ""
            if not title:
                logger.warning("Skipping metadata with no title: %s", meta)
                continue
            norm_target = Matcher._normalize_text_for_matching(title)
            exacts = [b for b, n in norm_map.items() if n == norm_target and (b + ".mp3") not in used]
            if exacts:
                chosen = exacts[0]
                logger.debug("Exact normalized match for '%s' -> '%s'", title, chosen)
                matches.append((meta, f"{chosen}.mp3"))
                used.add(chosen + ".mp3")
                continue

            candidates = [b for b in norm_map.keys() if (b + ".mp3") not in used]
            if not candidates:
                logger.error("No unused candidate files left to match for title '%s'", title)
                continue

            scored: List[Tuple[str, float]] = []
            for c in candidates:
                s = fuzz.WRatio(norm_target, norm_map[c]) if norm_map[c] and norm_target else fuzz.WRatio(title, c)
                scored.append((c, float(s)))
            scored.sort(key=lambda t: t[1], reverse=True)
            best_c, best_score = scored[0]
            logger.debug("Matched '%s' -> '%s' (score=%.2f)", title, best_c, best_score)
            matches.append((meta, f"{best_c}.mp3"))
            used.add(best_c + ".mp3")

        logger.debug("File matching completed, %d matches found", len(matches))
        return matches

    @staticmethod
    def _safe_two_phase_rename(src: str, dst: str) -> bool:
        """Safely rename file using temporary intermediate.

        Args:
            src: Source path.
            dst: Destination path.

        Returns:
            True if successful.
        """
        try:
            if not os.path.exists(src):
                logger.error("Source file missing for rename: %s", src)
                return False
            tmp = os.path.join(os.path.dirname(src), f".tmp.{os.getpid()}.{os.path.basename(src)}")
            os.rename(src, tmp)
            if os.path.exists(dst):
                logger.warning("Destination already exists, will not overwrite: %s", dst)
                os.rename(tmp, src)
                return False
            os.rename(tmp, dst)
            return True
        except Exception as exc:
            logger.exception("Two-phase rename failed %s -> %s: %s", src, dst, exc)
            return False

    @staticmethod
    def rename_and_tag(
        metadata: SongMetadata,
        input_filename: str,
        output_dir: str,
        cover_bytes: Optional[bytes],
        cover_mime: Optional[str],
    ) -> None:
        """Rename file and embed metadata.

        Args:
            metadata: Song metadata.
            input_filename: Current filename.
            output_dir: Output directory.
            cover_bytes: Cover image bytes.
            cover_mime: MIME type of cover.
        """
        logger.debug("Renaming and tagging %s", input_filename)
        artist = metadata.get("artist", "Unknown Artist")
        title = metadata.get("title", "Unknown Title")
        src = os.path.join(output_dir, input_filename)
        dst = os.path.join(output_dir, f"{artist} - {title}.mp3")

        if not Matcher._safe_two_phase_rename(src, dst):
            logger.error("Rename failed for %s -> %s", src, dst)
            return

        MetadataManager.update_mp3_metadata_and_art(dst, cover_bytes, cover_mime, metadata)
