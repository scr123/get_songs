# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
"""AI client for generating album and playlist YAML files using Google Gemini API.

This module provides functionality to:
- Generate album YAML files with metadata using AI
- Generate playlist YAML files with metadata using AI
- Load configuration and API keys from environment files
- Save generated YAML content to files
"""
import os
import yaml
from typing import Dict, Any, Optional
from google import genai  # pyre-ignore[21]

from .models import logger


class AIClient:
    def __init__(self, config_path: Optional[str] = None, env_path: Optional[str] = None) -> None:
        if config_path is None:
            config_path = os.path.join(os.path.dirname(__file__), 'ai_config.yaml')
        if env_path is None:
            env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))

        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        api_key = self._load_api_key(env_path)
        self.client: Any = genai.Client(api_key=api_key)
        self.model: str = config.get('model', 'gemini-1.5-flash')
        self.prompts: Dict[str, str] = config['prompts']

    async def generate_album_yaml(self, prompt: str) -> str:
        """Generate an album YAML file based on a user prompt."""
        full_prompt = self.prompts['album'].format(prompt=prompt)
        try:
            logger.info("Generating album YAML using AI for prompt: %s", prompt[:50] + "..." if len(prompt) > 50 else prompt)
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=full_prompt
            )
            logger.debug("AI generated album YAML successfully")
            return response.text.strip()
        except Exception as e:
            logger.error("Failed to generate album YAML using AI: %s", e)
            raise

    async def generate_playlist_yaml(self, prompt: str) -> str:
        """Generate a playlist YAML file based on a user prompt."""
        full_prompt = self.prompts['playlist'].format(prompt=prompt)
        try:
            logger.info("Generating playlist YAML using AI for prompt: %s", prompt[:50] + "..." if len(prompt) > 50 else prompt)
            response = await self.client.aio.models.generate_content(
                model=self.model,
                contents=full_prompt
            )
            logger.debug("AI generated playlist YAML successfully")
            return response.text.strip()
        except Exception as e:
            logger.error("Failed to generate playlist YAML using AI: %s", e)
            raise

    def save_yaml(self, content: str, filename: str) -> None:
        """Save the YAML content to a file."""
        with open(filename, 'w') as f:
            f.write(content)

    def _load_api_key(self, env_path: str) -> str:
        """Load API key from a .env file; log and raise if missing."""
        env_path = os.path.abspath(env_path)
        if not os.path.exists(env_path):
            logger.error("Environment file not found at %s", env_path)
            raise ValueError("Environment file missing. Create a .env with GOOGLE_API_KEY.")

        try:
            with open(env_path, 'r') as env_file:
                for line in env_file:
                    stripped = line.strip()
                    if not stripped or stripped.startswith('#') or '=' not in stripped:
                        continue
                    key, value = stripped.split('=', 1)
                    os.environ[key.strip()] = value.strip().strip('"').strip("'")
        except Exception as e:  # pragma: no cover - unexpected I/O errors
            logger.error("Failed to read environment file at %s: %s", env_path, e)
            raise

        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            logger.error("GOOGLE_API_KEY not set in environment file %s", env_path)
            raise ValueError("GOOGLE_API_KEY must be set in the environment file.")

        return api_key


