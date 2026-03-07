"""Vision service: sends image to Google Gemini and returns structured JSON vibe description."""

import json
import os
import time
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


MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = [2, 5, 10]

TRANSIENT_ERROR_MARKERS = {"503", "unavailable", "500", "internal", "overloaded", "capacity"}

REQUIRED_FIELDS = {"summary", "moods", "genres", "energy", "valence", "keywords"}


def _parse_response(content: str) -> dict:
    """Strip markdown fences and parse JSON. Raises ValueError on failure."""
    text = content.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    text = text.strip()

    data = json.loads(text)

    missing = REQUIRED_FIELDS - set(data.keys())
    if missing:
        raise ValueError(f"Missing required fields: {missing}")

    return data


def analyze_image(image_path: str) -> dict:
    """
    Sends the image to Google Gemini 2.5 Flash and returns a JSON vibe description.

    Retries up to 3 times if the model returns malformed or incomplete JSON.
    Raises VisionAnalysisError if the API key is missing, the API call fails,
    or all retries produce unparseable output.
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

    image_part = types.Part.from_bytes(data=image_bytes, mime_type=mime)
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[image_part, prompt],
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

            if any(marker in err_msg for marker in TRANSIENT_ERROR_MARKERS):
                last_error = e
                if attempt < MAX_RETRIES:
                    wait = RETRY_BACKOFF_SECONDS[attempt - 1]
                    print(f"  Retry {attempt}/{MAX_RETRIES}: Gemini temporarily unavailable, waiting {wait}s...")
                    time.sleep(wait)
                    continue
                raise VisionAnalysisError(
                    f"Gemini API unavailable after {MAX_RETRIES} attempts: {e}. "
                    "The model is experiencing high demand. Try again in a few minutes."
                ) from e

            raise VisionAnalysisError(f"Gemini API call failed: {e}") from e

        try:
            return _parse_response(response.text)
        except (json.JSONDecodeError, ValueError) as e:
            last_error = e
            if attempt < MAX_RETRIES:
                print(f"  Retry {attempt}/{MAX_RETRIES}: Gemini returned bad JSON, re-prompting...")

    raise VisionAnalysisError(
        f"Gemini returned invalid JSON after {MAX_RETRIES} attempts. "
        f"Last error: {last_error}"
    )
