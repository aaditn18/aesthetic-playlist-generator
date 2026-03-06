"""Spotify service: searches for tracks matching a vibe profile."""

import os
from typing import Any

from models.vibe_profile import VibeProfile

TARGET_TRACK_COUNT = 50
# Spotify Search API limit range is 0-10 (per official docs)
TRACKS_PER_SEARCH = 10


class SpotifyAuthError(Exception):
    """Raised when Spotify authentication fails."""

    pass


def _get_spotify_client():
    """Create Spotipy client with Client Credentials auth."""
    try:
        from config import SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET
    except ImportError:
        SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
        SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")

    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        raise ValueError(
            "SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET must be set in .env"
        )

    from spotipy import Spotify
    from spotipy.oauth2 import SpotifyClientCredentials

    auth = SpotifyClientCredentials(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
    )
    return Spotify(auth_manager=auth)


def _track_to_dict(track: Any) -> dict:
    """Convert Spotipy track object to a simple dict."""
    if not track or not getattr(track, "get", None):
        return None
    t = track if isinstance(track, dict) else track
    if "track" in t:
        t = t["track"]
    if not t:
        return None
    name = t.get("name", "")
    artists = t.get("artists", [])
    artist_names = ", ".join(a.get("name", "") for a in artists)
    return {
        "id": t.get("id"),
        "name": name,
        "artists": artist_names,
        "uri": t.get("uri"),
        "popularity": t.get("popularity", 0),
    }


def search_tracks(vibe_profile: VibeProfile) -> list:
    """
    Uses genres, moods, and keywords to retrieve candidate tracks from Spotify.

    Returns up to ~50 deduplicated tracks.
    """
    sp = _get_spotify_client()
    seen_ids = set()
    tracks = []

    # Build search queries: plain keywords first (search track/artist/album), then genre
    queries = []
    # Plain keyword search - most reliable, searches track/artist names
    for keyword in vibe_profile.keywords[:4]:
        queries.append(keyword)
    for mood in vibe_profile.moods[:2]:
        queries.append(mood)
    if vibe_profile.summary and vibe_profile.summary != "unknown vibe":
        # Use first few words of summary
        words = vibe_profile.summary.split()[:3]
        if words:
            queries.append(" ".join(words))
    # Genre filter - quote multi-word genres for Spotify
    for genre in vibe_profile.genres[:3]:
        if " " in genre:
            queries.append(f'genre:"{genre}"')
        else:
            queries.append(f"genre:{genre}")

    for q in queries:
        if len(tracks) >= TARGET_TRACK_COUNT:
            break
        if not q or len(q) < 2:
            continue
        try:
            result = sp.search(
                q=q,
                type="track",
                limit=TRACKS_PER_SEARCH,
                market="US",
            )
            items = result.get("tracks", {}).get("items", [])
            for item in items:
                track = _track_to_dict(item)
                if track and track.get("id") and track["id"] not in seen_ids:
                    seen_ids.add(track["id"])
                    tracks.append(track)
        except Exception as e:
            err_str = str(e).lower()
            if "invalid_client" in err_str or "401" in err_str or "unauthorized" in err_str:
                raise SpotifyAuthError(
                    f"Spotify authentication failed: {e}. "
                    "Check SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET in .env. "
                    "Get them from https://developer.spotify.com/dashboard"
                ) from e
            continue

    return tracks[:TARGET_TRACK_COUNT]


def _get_user_spotify_client():
    """Create Spotipy client with Authorization Code flow for user-scoped actions."""
    try:
        from config import SPOTIFY_CLIENT_ID, SPOTIFY_CLIENT_SECRET, SPOTIFY_REDIRECT_URI
    except ImportError:
        SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
        SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
        SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI", "http://127.0.0.1:8888/callback")

    if not SPOTIFY_CLIENT_ID or not SPOTIFY_CLIENT_SECRET:
        raise ValueError(
            "SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET must be set in .env"
        )

    from spotipy import Spotify
    from spotipy.oauth2 import SpotifyOAuth

    auth = SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope="playlist-modify-public",
        show_dialog=True,
    )
    return Spotify(auth_manager=auth)


def create_spotify_playlist(playlist: dict) -> str:
    """
    Create the playlist on the user's Spotify account.

    On first run this opens a browser for Spotify login.
    Subsequent runs reuse the cached token in .cache.

    Returns the URL of the created playlist.
    """
    track_uris = [t["uri"] for t in playlist.get("tracks", []) if t.get("uri")]
    if not track_uris:
        raise ValueError("No track URIs to add — playlist is empty.")

    sp = _get_user_spotify_client()

    created = sp._post(
        "me/playlists",
        payload={
            "name": playlist["title"],
            "public": True,
            "description": playlist.get("description", ""),
        },
    )
    playlist_id = created["id"]
    playlist_url = created["external_urls"]["spotify"]

    sp._post(
        f"playlists/{playlist_id}/items",
        payload={"uris": track_uris},
    )

    return playlist_url
