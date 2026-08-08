"""Filename conventions for translated subtitles."""

from pathlib import Path


_WHISPERJAV_TRANSCRIPTION_SUFFIXES = (
    ".ja.merged.whisperjav",
    ".en.merged.whisperjav",
    ".zh.merged.whisperjav",
    ".ko.merged.whisperjav",
    ".ja.whisperjav",
    ".en.whisperjav",
    ".zh.whisperjav",
    ".ko.whisperjav",
)

_TARGET_FILENAME_CODES = {
    "chinese": "chi",
}


def generate_translated_output_path(input_path: str | Path, target_lang: str) -> Path:
    """Return the standard output path for a translated subtitle file."""
    input_file = Path(input_path)
    stem = input_file.stem

    for suffix in _WHISPERJAV_TRANSCRIPTION_SUFFIXES:
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
            break
    else:
        parts = stem.split(".")
        if len(parts) > 1 and parts[-1] in {
            "japanese", "english", "ja", "en", "jp", "chinese", "indonesian", "spanish",
        }:
            stem = ".".join(parts[:-1])

    target_code = _TARGET_FILENAME_CODES.get(target_lang, target_lang)
    return input_file.parent / f"{stem}.{target_code}.whisperjav.srt"
