"""Vision service: sends image to Google Gemini and returns structured JSON vibe description."""

import json
import os
from pathlib import Path


class VisionAnalysisError(Exception):
    """Raised when image analysis fails."""

    pass


def _get_prompt_path() -> Path:
    """Get the path to the vision prompt file."""
    return Path(__file__).resolve().parent.parent / "prompts" / "vision_prompt.txt"


def _load_prompt() -> str:
    """Load the vision analysis prompt from file."""
    prompt_path = _get_prompt_path()
    if not prompt_path.exists():
        raise VisionAnalysisError(
            f"Prompt file not found: {prompt_path}. "
            "Ensure prompts/vision_prompt.txt exists in the project root."
        )
    with open(prompt_path, "r") as f:
        return f.read()


def _get_mime_type(image_path: str) -> str:
    """Determine MIME type from file extension."""
    ext = Path(image_path).suffix.lower()
    mime_map = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".heic": "image/heic",
        ".heif": "image/heif",
    }
    return mime_map.get(ext, "image/jpeg")


def analyze_image(image_path: str) -> dict:
    """
    Sends the image to Google Gemini 2.5 Flash and returns a JSON vibe description.

    Raises VisionAnalysisError if the API key is missing, the API call fails,
    or the response cannot be parsed.
    """
    try:
        from config import GEMINI_API_KEY
    except ImportError:
        GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    if not GEMINI_API_KEY:
        raise VisionAnalysisError(
            "GEMINI_API_KEY is not set. Add it to .env. "
            "Get a free key at https://aistudio.google.com/app/apikey"
        )

    if not Path(image_path).exists():
        raise VisionAnalysisError(f"Image file not found: {image_path}")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = _load_prompt()
    mime = _get_mime_type(image_path)

    with open(image_path, "rb") as f:
        image_bytes = f.read()

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[
                types.Part.from_bytes(data=image_bytes, mime_type=mime),
                prompt,
            ],
        )
    except Exception as e:
        err_msg = str(e).lower()
        if "429" in err_msg or "resource_exhausted" in err_msg or "quota" in err_msg:
            raise VisionAnalysisError(
                f"Gemini API quota exceeded: {e}. "
                "Free tier allows 250 requests/day (resets midnight PT). "
                "Wait or upgrade at https://ai.google.dev/pricing"
            ) from e
        if "401" in err_msg or "403" in err_msg or "invalid" in err_msg or "api_key" in err_msg:
            raise VisionAnalysisError(
                f"Gemini API key is invalid: {e}. "
                "Check GEMINI_API_KEY in .env. "
                "Get a free key at https://aistudio.google.com/app/apikey"
            ) from e
        raise VisionAnalysisError(f"Gemini API call failed: {e}") from e

    content = response.text.strip()
    # Handle potential markdown code block wrapping
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    content = content.strip()

    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise VisionAnalysisError(
            f"Gemini returned invalid JSON: {content[:300]}. Parse error: {e}"
        ) from e
