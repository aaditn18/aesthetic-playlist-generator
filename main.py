"""Pipeline runner: image → vibe analysis → Spotify playlist."""

import argparse
import sys
import webbrowser
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from services.vision import analyze_image, VisionAnalysisError
from services.vibe import build_vibe_profile
from services.spotify import search_tracks, create_spotify_playlist, SpotifyAuthError
from services.playlist import build_playlist


def main():
    parser = argparse.ArgumentParser(
        description="Analyze an image's aesthetic and generate a matching Spotify playlist."
    )
    parser.add_argument(
        "image",
        nargs="?",
        default="sample_images/sunset.jpg",
        help="Path to image file (default: sample_images/sunset.jpg)",
    )
    parser.add_argument(
        "--create",
        action="store_true",
        help="Create the playlist on your Spotify account (opens browser for login)",
    )
    args = parser.parse_args()
    image_path = args.image

    if not Path(image_path).exists():
        print(f"Error: Image not found: {image_path}", file=sys.stderr)
        print("Add an image file or provide a valid path.", file=sys.stderr)
        return 1

    try:
        vision_output = analyze_image(image_path)
    except VisionAnalysisError as e:
        print(f"Error [Vision]: {e}", file=sys.stderr)
        return 1

    vibe_profile = build_vibe_profile(vision_output)

    try:
        tracks = search_tracks(vibe_profile)
    except (SpotifyAuthError, ValueError) as e:
        print(f"Error [Spotify]: {e}", file=sys.stderr)
        return 1

    if not tracks:
        print(
            "Error [Spotify]: No tracks found. The search queries may be too specific "
            "or Spotify returned no results for this vibe.",
            file=sys.stderr,
        )
        return 1

    playlist = build_playlist(vibe_profile, tracks)

    print(f"\nPlaylist: {playlist['title']}")
    print(f"Description: {playlist['description']}\n")
    for i, t in enumerate(playlist["tracks"], 1):
        print(f"{i}. {t['name']} — {t['artists']}")
    print()

    if args.create:
        try:
            url = create_spotify_playlist(playlist)
            print(f"Playlist created on Spotify: {url}")
            webbrowser.open(url)
        except (SpotifyAuthError, ValueError) as e:
            print(f"Error [Spotify Create]: {e}", file=sys.stderr)
            return 1
        except Exception as e:
            print(f"Error [Spotify Create]: {e}", file=sys.stderr)
            print(
                "Make sure you added http://localhost:8888/callback as a "
                "Redirect URI in your Spotify app dashboard.",
                file=sys.stderr,
            )
            return 1

    return 0


if __name__ == "__main__":
    exit(main())
