# voice_input.py
# Voice memo transcription using faster-whisper (local, no API key needed)
# Supports: mp3, wav, m4a, ogg, mp4, webm

import os
import tempfile
from pathlib import Path


SUPPORTED_FORMATS = [".mp3", ".wav", ".m4a", ".ogg", ".mp4", ".webm", ".flac"]
WHISPER_MODEL_SIZE = "base"  # Options: tiny, base, small, medium, large


def transcribe_audio(audio_path: str) -> str:
    """
    Transcribe an audio file to text using faster-whisper.
    Falls back to openai-whisper if faster-whisper is unavailable.

    Args:
        audio_path: Absolute path to the audio file.

    Returns:
        Transcribed text string.

    Raises:
        ImportError: If no Whisper package is installed.
        RuntimeError: If transcription fails.
    """
    try:
        return _transcribe_faster_whisper(audio_path)
    except ImportError:
        pass

    try:
        return _transcribe_openai_whisper(audio_path)
    except ImportError:
        raise ImportError(
            "No Whisper package found.\n"
            "Install with: pip install faster-whisper\n"
            "Or: pip install openai-whisper"
        )


def _transcribe_faster_whisper(audio_path: str) -> str:
    """Transcribe using faster-whisper (recommended — faster, lower memory)."""
    from faster_whisper import WhisperModel  # type: ignore

    model = WhisperModel(
        WHISPER_MODEL_SIZE,
        device="cpu",
        compute_type="int8",  # Most compatible on CPU without GPU
    )
    segments, info = model.transcribe(audio_path, beam_size=5)
    text = " ".join(segment.text.strip() for segment in segments)
    return text.strip()


def _transcribe_openai_whisper(audio_path: str) -> str:
    """Fallback: transcribe using openai-whisper."""
    import whisper  # type: ignore

    model = whisper.load_model(WHISPER_MODEL_SIZE)
    result = model.transcribe(audio_path)
    return result["text"].strip()


def save_uploaded_file(uploaded_file) -> str:
    """
    Save a Streamlit UploadedFile to a temp file and return its path.
    Caller is responsible for deleting the temp file after use.
    """
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported format: {suffix}. "
            f"Supported: {', '.join(SUPPORTED_FORMATS)}"
        )
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getvalue())
        return tmp.name


def cleanup_temp_file(path: str) -> None:
    """Delete a temporary audio file after transcription."""
    try:
        os.unlink(path)
    except OSError:
        pass  # Already deleted or never existed
