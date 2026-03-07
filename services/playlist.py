"""Playlist service: ranks tracks and builds the final playlist object."""

from models.vibe_profile import VibeProfile

PLAYLIST_SIZE = 20


def _score_track(track: dict, vibe_profile: VibeProfile) -> float:
    """
    Score a track for ranking. Higher is better.

    Primary signal is Spotify popularity (0-100).
    Tracks with names matching vibe keywords/moods get a bonus.
    """
    popularity = track.get("popularity", 0) or 0

    keyword_bonus = 0
    name_lower = track.get("name", "").lower()
    for kw in vibe_profile.keywords[:5]:
        if kw.lower() in name_lower:
            keyword_bonus += 10
            break
    for mood in vibe_profile.moods[:3]:
        if mood.lower() in name_lower:
            keyword_bonus += 5
            break

    return popularity + keyword_bonus


def _generate_title(vibe_profile: VibeProfile) -> str:
    """Use the vision model's playlist title, falling back to summary words."""
    if vibe_profile.playlist_title:
        return vibe_profile.playlist_title
    summary = vibe_profile.summary.strip()
    if not summary or summary == "unknown vibe":
        moods = vibe_profile.moods[:2]
        summary = " ".join(moods) if moods else "Curated Vibes"
    words = summary.split()
    if len(words) <= 4:
        return summary.title()
    return " ".join(words[:4]).title()


def _generate_description(vibe_profile: VibeProfile) -> str:
    """Generate playlist description from vibe."""
    parts = [vibe_profile.summary]
    if vibe_profile.moods:
        parts.append(" ".join(vibe_profile.moods[:3]))
    return ". ".join(parts).strip()


def build_playlist(vibe_profile: VibeProfile, tracks: list) -> dict:
    """
    Ranks tracks and builds final playlist object.

    Returns dict with title, description, and top 20 tracks.
    """
    if not tracks:
        return {
            "title": _generate_title(vibe_profile),
            "description": _generate_description(vibe_profile),
            "tracks": [],
        }

    scored = [
        (track, _score_track(track, vibe_profile))
        for track in tracks
    ]
    scored.sort(key=lambda x: x[1], reverse=True)

    selected = []
    seen_names = set()
    for track, _ in scored:
        if len(selected) >= PLAYLIST_SIZE:
            break
        name_key = track.get("name", "").strip().lower()
        if name_key in seen_names:
            continue
        seen_names.add(name_key)
        selected.append(track)

    return {
        "title": _generate_title(vibe_profile),
        "description": _generate_description(vibe_profile),
        "tracks": selected,
    }
