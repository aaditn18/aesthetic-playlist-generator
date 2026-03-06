"""Tests for vibe profile normalization."""

import pytest

from services.vibe import build_vibe_profile


def test_vibe_profile_creation():
    """Valid input produces correct VibeProfile."""
    raw = {
        "summary": "dreamy",
        "moods": ["dreamy"],
        "genres": ["dream pop"],
        "energy": 0.4,
        "valence": 0.5,
        "keywords": ["night"],
    }
    profile = build_vibe_profile(raw)
    assert profile.summary == "dreamy"
    assert profile.moods == ["dreamy"]
    assert profile.genres == ["dream pop"]
    assert profile.energy == 0.4
    assert profile.valence == 0.5
    assert profile.keywords == ["night"]
    assert profile.energy >= 0
    assert profile.energy <= 1
    assert profile.valence >= 0
    assert profile.valence <= 1


def test_vibe_profile_missing_fields():
    """Missing fields use defaults."""
    raw = {"summary": "chill"}
    profile = build_vibe_profile(raw)
    assert profile.summary == "chill"
    assert profile.moods == []
    assert profile.genres == []
    assert profile.keywords == []
    assert profile.energy == 0.5
    assert profile.valence == 0.5


def test_vibe_profile_clamps_energy_valence():
    """Energy and valence are clamped to [0, 1]."""
    raw = {
        "summary": "extreme",
        "energy": 1.5,
        "valence": -0.2,
    }
    profile = build_vibe_profile(raw)
    assert profile.energy == 1.0
    assert profile.valence == 0.0


def test_vibe_profile_normalizes_lists():
    """Moods, genres, keywords are lowercased and deduplicated."""
    raw = {
        "summary": "mixed",
        "moods": ["Calm", "calm", "DREAMY", ""],
        "genres": ["Indie Folk", "indie folk"],
        "keywords": ["  sunset  ", "SUNSET"],
    }
    profile = build_vibe_profile(raw)
    assert profile.moods == ["calm", "dreamy"]
    assert profile.genres == ["indie folk"]
    assert profile.keywords == ["sunset"]


def test_vibe_profile_empty_summary():
    """Empty summary uses fallback."""
    raw = {"summary": "   ", "energy": 0.3, "valence": 0.7}
    profile = build_vibe_profile(raw)
    assert profile.summary == "unknown vibe"
