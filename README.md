# get_songs

`get_songs` is a Python 3 command-line tool for downloading audio using **yt-dlp** and embedding rich **ID3 metadata** (album, artist, track number, genre, cover art) into MP3 files.

It supports **album** and **playlist** YAML configurations and can download and process tracks in parallel using multiple worker processes.

## Features

- Download audio via **yt-dlp**
- Embed ID3 metadata using **mutagen**
- Download and embed album artwork
- Album and playlist definitions via **YAML** with JSON schema validation
- Fuzzy matching of downloaded files to metadata
- Parallel processing with configurable workers
- Generate YAML files using Google Gemini API
- **Pyre-strict** type checking for full type safety

## Requirements

- Python 3.11+
- `ffmpeg` on PATH (for yt-dlp transcoding)

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e .
```

This installs the package in editable mode along with all dependencies, allowing you to use the `get-songs` command directly without needing to set `PYTHONPATH`.

Set your Google Gemini API key via an environment file:

Create [.env](.env) in the project root with:

```bash
GOOGLE_API_KEY="your-google-gemini-api-key-here"
```

The AI client reads the key from the environment file and logs an error if it is missing.

## Usage

```bash
get-songs --help
```

Or using the module directly:

```bash
python3 -m get_songs.cli --help
```

### Examples

Download a playlist:

```bash
get-songs download -f examples/playlist_example.yaml -o ./output/Playlist
```

Download an album:

```bash
get-songs download -f examples/album_example.yaml -o ./output/Album
```

Generate a playlist YAML using AI:

```bash
get-songs generate playlist "80s synthwave hits"
```

Generate an album YAML using AI:

```bash
get-songs generate album "Dark Side of the Moon by Pink Floyd"
```

### Programmatic Usage

You can also use the `ai_client.py` module directly to generate YAML files programmatically:

```python
import asyncio
from get_songs.ai_client import AIClient

async def main():
    client = AIClient()
    # Generate album YAML
    album_yaml = await client.generate_album_yaml("Abbey Road by The Beatles")
    client.save_yaml(album_yaml, "my_album.yaml")
    
    # Generate playlist YAML
    playlist_yaml = await client.generate_playlist_yaml("chill electronic tracks")
    client.save_yaml(playlist_yaml, "my_playlist.yaml")

asyncio.run(main())
```

## Testing

Run all tests with pytest:

```bash
python3 -m pytest tests/ -v
```

Run specific test modules:

```bash
python3 -m pytest tests/test_cli.py -v
python3 -m pytest tests/test_downloader.py -v
python3 -m pytest tests/test_ai_client.py -v
```

### Coverage

Test coverage is measured with `coverage`. Current coverage is ~78% with branch coverage.

Run with coverage:

```bash
pip install coverage
coverage run -m pytest tests/
coverage report
```

Note: You can also install `coverage` as a dev dependency with `pip install -e ".[dev]"` and then include it in your dependency checking.

## Development

### Modules

- `models.py`: Data models and schemas
- `parser.py`: YAML parsing and validation
- `downloader.py`: yt-dlp integration
- `matcher.py`: File matching and renaming
- `metadata.py`: ID3 tag embedding
- `orchestrator.py`: High-level processing coordination
- `ai_client.py`: AI-powered YAML generation using Google Gemini API
- `cli.py`: Command-line interface

### Docker

A Docker image can be built from the included `Dockerfile`.

Build:

```bash
docker build -t get-songs .
```

Run:

```bash
docker run --rm -v "$(pwd)/music:/out" -v "$(pwd)/examples:/app/examples" get-songs --file /app/examples/album_example.yaml --output /out
```

## Project Structure

```
get_songs/
├── examples/           # Example YAML configurations
├── output/            # Default output directory for downloads
├── src/
│   └── get_songs/
│       ├── schemas/   # JSON schema definitions for validation
│       ├── cli.py
│       ├── downloader.py
│       ├── matcher.py
│       ├── metadata.py
│       ├── ai_client.py
│       └── ...
├── tests/             # Test suite
├── pyproject.toml
└── requirements.txt
```

## License

MIT License - See [LICENSE](LICENSE) for details.
Copyright (c) 2025 Sean Crutchlow

