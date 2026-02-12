"""
Custom Prompt Library for SoulX-Singer.

Manages a collection of reusable voice prompts organized by language and genre/style
(e.g., en_rock, zh_pop, en_jazz). Each prompt consists of:
  - A reference audio file (WAV/MP3)
  - A metadata JSON file (phonemes, pitch, duration, etc.)
  - A manifest entry with tags (language, genre, description)

Prompts are stored in: custom_prompts/<prompt_id>/
"""

import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Dict, List, Optional


ROOT = Path(__file__).parent
PROMPTS_DIR = ROOT / "custom_prompts"


@dataclass
class PromptPreset:
    """A single custom prompt preset."""
    id: str
    name: str                    # e.g., "en_rock"
    language: str                # e.g., "English", "Mandarin", "Cantonese"
    genre: str                   # e.g., "rock", "pop", "jazz", "ballad"
    description: str = ""
    audio_file: str = ""         # filename relative to prompt dir
    metadata_file: str = ""      # filename relative to prompt dir
    created_at: float = 0.0
    tags: List[str] = field(default_factory=list)

    @property
    def display_name(self) -> str:
        return f"{self.name} ({self.language} / {self.genre})"

    @property
    def dir_path(self) -> Path:
        return PROMPTS_DIR / self.id

    @property
    def audio_path(self) -> Optional[Path]:
        if self.audio_file:
            return self.dir_path / self.audio_file
        return None

    @property
    def metadata_path(self) -> Optional[Path]:
        if self.metadata_file:
            return self.dir_path / self.metadata_file
        return None

    def is_valid(self) -> bool:
        """Check that both audio and metadata files exist."""
        ap = self.audio_path
        mp = self.metadata_path
        return (
            ap is not None and ap.exists()
            and mp is not None and mp.exists()
        )


# Language code to full name mapping
LANG_CODES = {
    "en": "English",
    "zh": "Mandarin",
    "yue": "Cantonese",
}
LANG_NAMES_TO_CODES = {v: k for k, v in LANG_CODES.items()}

# Predefined genre/style options
GENRES = [
    "rock", "pop", "jazz", "ballad", "rnb", "classical",
    "folk", "metal", "hiphop", "electronic", "country", "blues",
    "opera", "indie", "soul", "funk", "reggae", "other",
]


def _ensure_prompts_dir():
    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)


def _manifest_path() -> Path:
    return PROMPTS_DIR / "manifest.json"


def load_manifest() -> Dict[str, PromptPreset]:
    """Load all prompt presets from manifest."""
    _ensure_prompts_dir()
    mp = _manifest_path()
    if not mp.exists():
        return {}
    with open(mp, "r", encoding="utf-8") as f:
        data = json.load(f)
    presets = {}
    for entry in data:
        preset = PromptPreset(**entry)
        presets[preset.id] = preset
    return presets


def save_manifest(presets: Dict[str, PromptPreset]):
    """Save all prompt presets to manifest."""
    _ensure_prompts_dir()
    data = [asdict(p) for p in presets.values()]
    with open(_manifest_path(), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def create_prompt(
    name: str,
    language: str,
    genre: str,
    audio_src_path: str,
    metadata_src_path: str,
    description: str = "",
    tags: Optional[List[str]] = None,
) -> PromptPreset:
    """
    Create a new custom prompt preset.

    Args:
        name: Short identifier, e.g. "en_rock" or "my_rock_voice"
        language: "English", "Mandarin", or "Cantonese"
        genre: Genre/style tag, e.g. "rock", "pop", "jazz"
        audio_src_path: Path to the source audio file (will be copied)
        metadata_src_path: Path to the source metadata JSON (will be copied)
        description: Optional description
        tags: Optional additional tags

    Returns:
        The created PromptPreset.
    """
    presets = load_manifest()

    preset_id = f"{name}_{uuid.uuid4().hex[:8]}"
    preset_dir = PROMPTS_DIR / preset_id
    preset_dir.mkdir(parents=True, exist_ok=True)

    # Copy audio
    audio_ext = Path(audio_src_path).suffix or ".wav"
    audio_filename = f"prompt{audio_ext}"
    shutil.copy2(audio_src_path, preset_dir / audio_filename)

    # Copy metadata
    metadata_filename = "prompt_metadata.json"
    shutil.copy2(metadata_src_path, preset_dir / metadata_filename)

    preset = PromptPreset(
        id=preset_id,
        name=name,
        language=language,
        genre=genre,
        description=description,
        audio_file=audio_filename,
        metadata_file=metadata_filename,
        created_at=time.time(),
        tags=tags or [],
    )

    presets[preset.id] = preset
    save_manifest(presets)
    return preset


def delete_prompt(preset_id: str) -> bool:
    """Delete a prompt preset by ID."""
    presets = load_manifest()
    if preset_id not in presets:
        return False
    preset = presets.pop(preset_id)
    # Remove files
    if preset.dir_path.exists():
        shutil.rmtree(preset.dir_path)
    save_manifest(presets)
    return True


def list_prompts(
    language: Optional[str] = None,
    genre: Optional[str] = None,
) -> List[PromptPreset]:
    """List prompt presets, optionally filtered by language and/or genre."""
    presets = load_manifest()
    results = list(presets.values())
    if language:
        results = [p for p in results if p.language == language]
    if genre:
        results = [p for p in results if p.genre == genre]
    results.sort(key=lambda p: p.created_at, reverse=True)
    return results


def get_prompt(preset_id: str) -> Optional[PromptPreset]:
    """Get a single prompt preset by ID."""
    presets = load_manifest()
    return presets.get(preset_id)


def build_prompt_name(language: str, genre: str) -> str:
    """Build a conventional prompt name like 'en_rock' from language + genre."""
    lang_code = LANG_NAMES_TO_CODES.get(language, language[:2].lower())
    return f"{lang_code}_{genre.lower().replace(' ', '_')}"
