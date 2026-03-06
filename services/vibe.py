"""Vibe service: normalizes vision output into a VibeProfile schema."""

from models.vibe_profile import VibeProfile


def build_vibe_profile(raw_output: dict) -> VibeProfile:
    """
    Normalizes model output into a VibeProfile object.

    - Trims and lowercases strings
    - Deduplicates and normalizes list fields
    - Clamps energy and valence to [0, 1]
    - Provides defaults for missing fields
    """
    playlist_title = str(raw_output.get("playlist_title", "")).strip()
    summary = str(raw_output.get("summary", "")).strip() or "unknown vibe"
    moods = _normalize_list(raw_output.get("moods"))
    genres = _normalize_list(raw_output.get("genres"))
    keywords = _normalize_list(raw_output.get("keywords"))
    energy = _clamp(float(raw_output.get("energy", 0.5)), 0, 1)
    valence = _clamp(float(raw_output.get("valence", 0.5)), 0, 1)

    return VibeProfile(
        playlist_title=playlist_title,
        summary=summary,
        moods=moods,
        genres=genres,
        energy=energy,
        valence=valence,
        keywords=keywords,
    )


def _normalize_list(items) -> list:
    """Lowercase, strip, deduplicate, filter empty."""
    if not items or not isinstance(items, list):
        return []
    seen = set()
    result = []
    for item in items:
        s = str(item).strip().lower()
        if s and s not in seen:
            seen.add(s)
            result.append(s)
    return result


def _clamp(value: float, lo: float, hi: float) -> float:
    """Clamp value to [lo, hi]."""
    try:
        v = float(value)
        return max(lo, min(hi, v))
    except (TypeError, ValueError):
        return (lo + hi) / 2
