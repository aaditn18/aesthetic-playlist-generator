# Aesthetic Playlist Generator

Analyze an image's aesthetic using Google Gemini vision and generate a matching Spotify playlist.

**Pipeline:** Image → Gemini vibe analysis → Spotify search → ranked playlist (20 tracks)

## Setup

1. **Clone and install**

   ```bash
   cd aesthetic-playlist-generator
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Environment variables**

   Copy `.env.example` to `.env` and fill in your keys:

   ```bash
   cp .env.example .env
   ```

   - **GEMINI_API_KEY**: Free from [aistudio.google.com](https://aistudio.google.com/app/apikey) (no credit card needed, 250 requests/day)
   - **SPOTIFY_CLIENT_ID** and **SPOTIFY_CLIENT_SECRET**: From [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) (create an app)

3. **Spotify Redirect URI (for `--create` only)**

   To create playlists on your Spotify account, add a Redirect URI in your Spotify app:

   1. Go to [developer.spotify.com/dashboard](https://developer.spotify.com/dashboard) and select your app
   2. Click **Edit Settings**
   3. Under **Redirect URIs**, add: `http://localhost:8888/callback`
   4. Save

   This is a one-time setup. The first time you use `--create`, your browser will open for Spotify login. After that the token is cached locally.

4. **Sample image**

   Add an image to `sample_images/` (e.g. `sunset.jpg`) or provide any image path when running.

## Usage

```bash
# Use default image (sample_images/sunset.jpg)
python main.py

# Use a specific image
python main.py sample_images/ocean.jpg

# Create the playlist on your Spotify account
python main.py sample_images/sunset.jpg --create
```

## Example Output

```
Playlist: Golden Hour Dreams
Description: Warm nostalgic sunset atmosphere. nostalgic calm dreamy

1. Space Song — Beach House
2. Holocene — Bon Iver
3. Sunset Lover — Petit Biscuit
...
20. Bloom — The Paper Kites
```

## Architecture

- **vision.py**: Sends image to Google Gemini 2.5 Flash, returns JSON vibe description
- **vibe.py**: Normalizes raw output into `VibeProfile` schema
- **spotify.py**: Searches Spotify by genres, moods, keywords; creates playlists on user accounts via OAuth
- **playlist.py**: Ranks tracks by relevance, selects top 20, builds final playlist

## Tests

```bash
pytest tests/
```
