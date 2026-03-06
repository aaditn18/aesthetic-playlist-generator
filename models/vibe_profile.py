from pydantic import BaseModel, Field
from typing import List


class VibeProfile(BaseModel):
    """Schema for the vibe profile derived from image analysis."""

    playlist_title: str = Field(default="", description="Creative playlist name from the vision model")
    summary: str = Field(..., description="Brief summary of the aesthetic vibe")
    moods: List[str] = Field(default_factory=list, description="Mood descriptors")
    genres: List[str] = Field(default_factory=list, description="Music genres that match the vibe")
    energy: float = Field(ge=0, le=1, description="Energy level 0-1")
    valence: float = Field(ge=0, le=1, description="Valence/mood positivity 0-1")
    keywords: List[str] = Field(default_factory=list, description="Search keywords for track discovery")
