# pyre-strict
# Copyright (c) 2025 Sean Crutchlow
# SPDX-License-Identifier: MIT
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
import sys
from get_songs.cli import _parse_log_level, main, get_project_root
import os


def test_parse_log_level_default():
    assert _parse_log_level(None, False, False) == 20  # INFO


def test_parse_log_level_verbose():
    assert _parse_log_level(None, True, False) == 10  # DEBUG


def test_parse_log_level_quiet():
    assert _parse_log_level(None, False, True) == 40  # ERROR


def test_parse_log_level_string():
    assert _parse_log_level("DEBUG", False, False) == 10


def test_parse_log_level_int():
    assert _parse_log_level("30", False, False) == 30


def test_parse_log_level_invalid():
    assert _parse_log_level("invalid", False, False) == 20  # INFO


@patch('get_songs.cli.YAMLParser.parse_yaml')
@patch('get_songs.cli.YAMLParser.gen_opts_and_urls')
@patch('get_songs.cli.MetadataManager.get_image_data_from_url')
@patch('get_songs.cli.Orchestrator.process_playlist')
@patch('get_songs.cli.Orchestrator.process_album')
@patch('get_songs.cli.Orchestrator.cleanup_temp_files')
@patch('sys.exit')
def test_main_playlist(mock_exit, mock_cleanup, mock_process_album, mock_process_playlist, mock_get_image, mock_gen_opts, mock_parse_yaml):
    playlist_data = [{"artist": "A", "title": "T", "url": "u"}]
    mock_parse_yaml.side_effect = [Exception("not album"), playlist_data]
    mock_gen_opts.return_value = ({}, ["u"])
    mock_get_image.return_value = (None, None)

    with patch('sys.argv', ['get-songs', 'download', '-f', 'test.yaml']):
        main()

    mock_process_playlist.assert_called_once()
    mock_cleanup.assert_called_once()


@patch('get_songs.cli.YAMLParser.parse_yaml')
@patch('get_songs.cli.YAMLParser.gen_opts_and_urls')
@patch('get_songs.cli.MetadataManager.get_image_data_from_url')
@patch('get_songs.cli.Orchestrator.process_playlist')
@patch('get_songs.cli.Orchestrator.process_album')
@patch('get_songs.cli.Orchestrator.cleanup_temp_files')
@patch('sys.exit')
def test_main_album(mock_exit, mock_cleanup, mock_process_album, mock_process_playlist, mock_get_image, mock_gen_opts, mock_parse_yaml):
    album_data = {"title": "Album", "artist": "Art", "playlist_url": "url", "cover_url": "cover"}
    mock_parse_yaml.side_effect = [album_data, Exception("not playlist")]
    mock_gen_opts.return_value = ({}, ["url"])
    mock_get_image.return_value = (b'cover', 'image/jpeg')

    with patch('sys.argv', ['get-songs', 'download', '-f', 'test.yaml']):
        main()

    mock_process_album.assert_called_once()
    mock_cleanup.assert_called_once()


@patch('get_songs.cli.YAMLParser.parse_yaml')
def test_main_invalid_yaml(mock_parse_yaml):
    mock_parse_yaml.side_effect = [Exception("not album"), Exception("not playlist")]

    with patch('sys.argv', ['get-songs', 'download', '-f', 'test.yaml']):
        with pytest.raises(SystemExit) as excinfo:
            main()
        assert excinfo.value.code == 1


@patch('get_songs.cli.YAMLParser.parse_yaml')
@patch('get_songs.cli.YAMLParser.gen_opts_and_urls')
@patch('get_songs.cli.MetadataManager.get_image_data_from_url')
@patch('get_songs.cli.Orchestrator.process_playlist')
@patch('get_songs.cli.Orchestrator.process_album')
@patch('get_songs.cli.Orchestrator.cleanup_temp_files')
def test_main_skip_cleanup(mock_cleanup, mock_process_album, mock_process_playlist, mock_get_image, mock_gen_opts, mock_parse_yaml):
    playlist_data = [{"artist": "A", "title": "T", "url": "u"}]
    mock_parse_yaml.side_effect = [Exception("not album"), playlist_data]
    mock_gen_opts.return_value = ({}, ["u"])

    with patch('sys.argv', ['get-songs', 'download', '-f', 'test.yaml', '--skip-cleanup']):
        main()

    mock_cleanup.assert_not_called()


@patch('get_songs.cli.AIClient')
def test_generate_album(mock_ai_client_class):
    """Test generate album command."""
    mock_client = MagicMock()
    mock_ai_client_class.return_value = mock_client
    mock_client.generate_album_yaml = AsyncMock(return_value="album yaml content")
    
    with patch('sys.argv', ['get-songs', 'generate', 'album', 'Test Album']):
        main()
    
    expected_output = os.path.join(get_project_root(), "output", "generated_album.yaml")
    mock_client.generate_album_yaml.assert_called_once_with('Test Album')
    mock_client.save_yaml.assert_called_once_with('album yaml content', expected_output)


@patch('get_songs.cli.AIClient')
def test_generate_playlist(mock_ai_client_class):
    """Test generate playlist command."""
    mock_client = MagicMock()
    mock_ai_client_class.return_value = mock_client
    mock_client.generate_playlist_yaml = AsyncMock(return_value="playlist yaml content")
    
    with patch('sys.argv', ['get-songs', 'generate', 'playlist', 'Test Playlist']):
        main()
    
    expected_output = os.path.join(get_project_root(), "output", "generated_playlist.yaml")
    mock_client.generate_playlist_yaml.assert_called_once_with('Test Playlist')
    mock_client.save_yaml.assert_called_once_with('playlist yaml content', expected_output)


@patch('get_songs.cli.AIClient')
def test_generate_with_custom_output(mock_ai_client_class):
    """Test generate command with custom output file."""
    mock_client = MagicMock()
    mock_ai_client_class.return_value = mock_client
    mock_client.generate_album_yaml = AsyncMock(return_value="content")
    
    with patch('sys.argv', ['get-songs', 'generate', 'album', 'prompt', '-o', 'custom.yaml']):
        main()
    
    mock_client.save_yaml.assert_called_once_with('content', 'custom.yaml')