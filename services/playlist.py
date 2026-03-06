"""Playlist service: ranks tracks and builds the final playlist object."""

from models.vibe_profile import VibeProfile

PLAYLIST_SIZE = 20


def _score_track(track: dict, vibe_profile: VibeProfile, position: int) -> float:
    """
    Score a track for ranking. Lower is better.

    Uses position in search results as a proxy for relevance --
    tracks from earlier queries (keywords, moods) that matched first
    are scored higher. Tracks with names matching vibe keywords get a bonus.
    """
    name_lower = track.get("name", "").lower()
    keyword_bonus = 0
    for kw in vibe_profile.keywords[:5]:
        if kw in name_lower:
            keyword_bonus -= 0.3
            break
    for mood in vibe_profile.moods[:3]:
        if mood in name_lower:
            keyword_bonus -= 0.2
            break
    return position * 0.01 + keyword_bonus


def _generate_title(vibe_profile: VibeProfile) -> str:
    """Generate playlist title from vibe summary."""
    summary = vibe_profile.summary.strip()
    if not summary or summary == "unknown vibe":
        moods = vibe_profile.moods[:2]
        summary = " ".join(moods) if moods else "Curated Vibes"
    words = summary.split()
    if len(words) <= 3:
        return summary.title()
    return " ".join(words[:3]).title()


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
        (track, _score_track(track, vibe_profile, i))
        for i, track in enumerate(tracks)
    ]
    scored.sort(key=lambda x: x[1])
    selected = [t for t, _ in scored[:PLAYLIST_SIZE]]

    return {
        "title": _generate_title(vibe_profile),
        "description": _generate_description(vibe_profile),
        "tracks": selected,
    }
