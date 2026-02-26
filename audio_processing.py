import io
from typing import List, Tuple

import librosa
import numpy as np
import soundfile as sf


def detect_silence_segments(
    audio: np.ndarray,
    sr: int,
    silence_threshold: float = 0.01,
    min_silence_duration: float = 0.3,
    min_speech_duration: float = 0.2,
) -> List[Tuple[int, int]]:
    """Detect speech segments by finding silence gaps."""
    hop_length = 512
    frame_length = 2048
    rms = librosa.feature.rms(
        y=audio, frame_length=frame_length, hop_length=hop_length
    )[0]
    if len(rms) >= 5:
        kernel = np.ones(5) / 5.0
        rms = np.convolve(rms, kernel, mode="same")
    times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop_length)
    is_silence = rms < silence_threshold
    min_silence_frames = max(1, int(min_silence_duration * sr / hop_length))
    if min_silence_frames > 1 and is_silence.any():
        padded = np.pad(is_silence.astype(int), (1, 1), mode="constant")
        diff = np.diff(padded)
        starts = np.where(diff == 1)[0]
        ends = np.where(diff == -1)[0]
        for s, e in zip(starts, ends):
            if (e - s) < min_silence_frames:
                is_silence[s:e] = False
    silence_changes = np.diff(is_silence.astype(int))
    speech_starts = np.where(silence_changes == -1)[0]
    speech_ends = np.where(silence_changes == 1)[0]

    if not is_silence[0]:
        speech_starts = np.concatenate([[0], speech_starts])
    if not is_silence[-1]:
        speech_ends = np.concatenate([speech_ends, [len(is_silence) - 1]])

    segments: List[Tuple[int, int]] = []
    min_speech_samples = int(min_speech_duration * sr)
    for start_idx, end_idx in zip(speech_starts, speech_ends):
        start_sample = int(times[start_idx] * sr)
        end_sample = int(times[end_idx] * sr)
        if end_sample - start_sample >= min_speech_samples:
            segments.append((start_sample, end_sample))
    return segments


def write_segment_to_bytes(audio: np.ndarray, sr: int) -> bytes:
    buffer = io.BytesIO()
    sf.write(buffer, audio, sr, format="WAV")
    buffer.seek(0)
    return buffer.read()


def trim_leading_silence(
    audio: np.ndarray,
    sr: int,
    silence_threshold: float = 0.01,
    min_silence_duration: float = 0.05,
) -> np.ndarray:
    """Trim leading silence from audio while preserving a small buffer.

    Args:
        audio: Audio samples as numpy array
        sr: Sample rate
        silence_threshold: RMS threshold below which audio is considered silence
        min_silence_duration: Keep this much silence before speech starts (seconds)

    Returns:
        Audio with leading silence trimmed (keeping min_silence_duration buffer)
    """
    hop_length = 512
    frame_length = 2048

    # Calculate RMS energy per frame
    rms = librosa.feature.rms(
        y=audio, frame_length=frame_length, hop_length=hop_length
    )[0]

    # Find first frame above threshold
    speech_frames = np.where(rms > silence_threshold)[0]

    if len(speech_frames) == 0:
        # No speech detected, return original
        return audio

    first_speech_frame = speech_frames[0]

    # Convert frame to sample position
    first_speech_sample = first_speech_frame * hop_length

    # Calculate buffer samples to keep before speech
    buffer_samples = int(min_silence_duration * sr)

    # Calculate trim point (keep buffer before speech)
    trim_start = max(0, first_speech_sample - buffer_samples)

    return audio[trim_start:]


def convert_to_wav(audio_bytes: bytes) -> bytes:
    """Convert any audio format (webm, mp3, etc.) to WAV format

    Args:
        audio_bytes: Raw audio bytes in any format librosa can read

    Returns:
        WAV format audio bytes
    """
    import os
    import tempfile

    # Write to temporary file since librosa needs a file path for webm format
    try:
        # Create a temporary file
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as temp_input:
            temp_input.write(audio_bytes)
            temp_input_path = temp_input.name

        try:
            # Load audio using librosa from the temp file
            audio, sr = librosa.load(temp_input_path, sr=None, mono=True)

            # Convert to WAV format
            wav_bytes = write_segment_to_bytes(audio, sr)
            return wav_bytes
        finally:
            # Clean up temp file
            if os.path.exists(temp_input_path):
                os.unlink(temp_input_path)
    except Exception as e:
        raise ValueError(f"Failed to convert audio to WAV: {e}")
