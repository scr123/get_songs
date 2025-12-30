# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
import logging
import os
import tempfile

import pytest
import yaml
from unittest.mock import AsyncMock, MagicMock, patch

from get_songs.ai_client import AIClient


@pytest.fixture
def config_file(tmp_path):
    """Create a temporary AI config file for testing."""
    mock_config = {
        'model': 'gemini-1.5-flash',
        'prompts': {
            'album': 'Album prompt: {prompt}',
            'playlist': 'Playlist prompt: {prompt}'
        }
    }
    config_path = tmp_path / "ai_config.yaml"
    config_path.write_text(yaml.safe_dump(mock_config))
    return config_path


@pytest.fixture
def env_file(tmp_path):
    """Create a temporary .env file containing the API key."""
    env_path = tmp_path / ".env"
    env_path.write_text("GOOGLE_API_KEY=test-key\n")
    return env_path


@pytest.fixture
def ai_client(env_file, config_file):
    """Fixture to create AIClient instance."""
    with patch('get_songs.ai_client.genai.Client') as mock_client:
        mock_instance = MagicMock()
        mock_client.return_value = mock_instance
        return AIClient(config_path=str(config_file), env_path=str(env_file))


@pytest.mark.asyncio
async def test_generate_album_yaml(ai_client):
    """Test generating album YAML."""
    mock_response = """album: "Test Album"
artist: "Test Artist"
year: 2023
genre: "Rock"
label: "Test Label"
cover_url: "https://example.com/cover.jpg"
playlist_url: "https://youtube.com/playlist"
tracks:
  - "Track 1"
  - "Track 2"
"""

    mock_result = MagicMock()
    mock_result.text = mock_response
    ai_client.client.aio.models.generate_content = AsyncMock(return_value=mock_result)
        
    result = await ai_client.generate_album_yaml("Test album prompt")
        
    assert "album: \"Test Album\"" in result
    assert "tracks:" in result
    ai_client.client.aio.models.generate_content.assert_called_once()
    call_args = ai_client.client.aio.models.generate_content.call_args[1]
    assert call_args['contents'] == 'Album prompt: Test album prompt'
    assert call_args['model'] == 'gemini-1.5-flash'


@pytest.mark.asyncio
async def test_generate_playlist_yaml(ai_client):
    """Test generating playlist YAML."""
    mock_response = """- artist: "Test Artist"
  title: "Test Song"
  url: "https://youtube.com/watch?v=test"
  album: "Test Album"
  genre: "Pop"
  year: 2023
"""

    mock_result = MagicMock()
    mock_result.text = mock_response
    ai_client.client.aio.models.generate_content = AsyncMock(return_value=mock_result)
        
    result = await ai_client.generate_playlist_yaml("Test playlist prompt")
        
    assert "artist: \"Test Artist\"" in result
    assert "title: \"Test Song\"" in result
    ai_client.client.aio.models.generate_content.assert_called_once()
    call_args = ai_client.client.aio.models.generate_content.call_args[1]
    assert call_args['contents'] == 'Playlist prompt: Test playlist prompt'
    assert call_args['model'] == 'gemini-1.5-flash'


def test_save_yaml(ai_client):
    """Test saving YAML to file."""
    test_content = "test: yaml\ncontent: here"
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.yaml') as temp_file:
        temp_filename = temp_file.name
    
    try:
        ai_client.save_yaml(test_content, temp_filename)
        
        with open(temp_filename, 'r') as f:
            saved_content = f.read()
        
        assert saved_content == test_content
    finally:
        os.unlink(temp_filename)


@pytest.mark.asyncio
async def test_ai_client_initialization(env_file, config_file):
    """Test that AIClient initializes correctly."""
    with patch('get_songs.ai_client.genai.Client') as mock_client:
        mock_instance = MagicMock()
        mock_client.return_value = mock_instance
        client = AIClient(config_path=str(config_file), env_path=str(env_file))
        assert hasattr(client, 'client')
        assert hasattr(client, 'generate_album_yaml')
        assert hasattr(client, 'generate_playlist_yaml')
        assert hasattr(client, 'save_yaml')


def test_ai_client_missing_env_file_logs_error(config_file, caplog, monkeypatch):
    """Ensure missing env file logs an error and raises."""
    missing_env = config_file.parent / "missing.env"
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with patch('get_songs.ai_client.genai.Client'):
        with caplog.at_level(logging.ERROR):
            with pytest.raises(ValueError):
                AIClient(config_path=str(config_file), env_path=str(missing_env))

    assert "Environment file not found" in caplog.text


@pytest.mark.asyncio
async def test_generate_album_yaml_with_empty_response(ai_client):
    """Test handling of empty response."""
    mock_result = MagicMock()
    mock_result.text = ""
    ai_client.client.aio.models.generate_content = AsyncMock(return_value=mock_result)
        
    result = await ai_client.generate_album_yaml("prompt")
        
    assert result == ""


@pytest.mark.asyncio
async def test_generate_playlist_yaml_with_whitespace_response(ai_client):
    """Test handling of whitespace-only response."""
    mock_result = MagicMock()
    mock_result.text = "   \n\t  \n"
    ai_client.client.aio.models.generate_content = AsyncMock(return_value=mock_result)
        
    result = await ai_client.generate_playlist_yaml("prompt")
        
    assert result == ""