"""Pure audio format validation, PCM16 conversion, resampling, and chunking utilities."""

from __future__ import annotations

import base64
import binascii
import struct

from app.voice.config import (
    DEFAULT_CHUNK_MS,
    MAX_AUDIO_CHUNK_BYTES,
    PCM16_BYTES_PER_SAMPLE,
    TARGET_SAMPLE_RATE,
)


class AudioFormatError(ValueError):
    """Raised when an audio payload is malformed, misaligned, or exceeds size caps."""


def float32_to_int16_pcm(samples: list[float] | tuple[float, ...]) -> bytes:
    """Convert normalized float32 samples [-1.0, 1.0] into signed 16-bit LE PCM bytes."""
    if not samples:
        return b""
    out = bytearray(len(samples) * PCM16_BYTES_PER_SAMPLE)
    for idx, sample in enumerate(samples):
        clamped = max(-1.0, min(1.0, float(sample)))
        int_val = int(round(clamped * 32767.0)) if clamped >= 0 else int(round(clamped * 32768.0))
        struct.pack_into("<h", out, idx * PCM16_BYTES_PER_SAMPLE, max(-32768, min(32767, int_val)))
    return bytes(out)


def int16_pcm_to_samples(pcm_bytes: bytes) -> list[int]:
    """Decode signed 16-bit little-endian PCM bytes into integer sample values."""
    validate_pcm16_chunk(pcm_bytes, allow_empty=True)
    if not pcm_bytes:
        return []
    count = len(pcm_bytes) // PCM16_BYTES_PER_SAMPLE
    return list(struct.unpack(f"<{count}h", pcm_bytes))


def resample_int16_pcm(
    pcm_bytes: bytes,
    src_rate: int,
    dst_rate: int = TARGET_SAMPLE_RATE,
) -> bytes:
    """Resample mono signed 16-bit LE PCM from `src_rate` to `dst_rate`.

    Uses boxcar averaging across source spans when downsampling (anti-aliasing for
    common 48 kHz -> 16 kHz and 44.1 kHz -> 16 kHz microphone captures) and linear
    interpolation when upsampling.
    """
    if src_rate <= 0 or dst_rate <= 0:
        raise AudioFormatError("Sample rates must be positive integers.")
    validate_pcm16_chunk(pcm_bytes, allow_empty=True)
    if not pcm_bytes or src_rate == dst_rate:
        return pcm_bytes

    samples = int16_pcm_to_samples(pcm_bytes)
    in_len = len(samples)
    out_len = max(1, int(round(in_len * dst_rate / src_rate)))
    out = bytearray(out_len * PCM16_BYTES_PER_SAMPLE)

    if src_rate > dst_rate:
        ratio = src_rate / dst_rate
        for i in range(out_len):
            start = int(i * ratio)
            end = min(in_len, max(start + 1, int((i + 1) * ratio)))
            avg = sum(samples[start:end]) / (end - start)
            val = max(-32768, min(32767, int(round(avg))))
            struct.pack_into("<h", out, i * PCM16_BYTES_PER_SAMPLE, val)
    else:
        scale = (in_len - 1) / max(1, out_len - 1) if out_len > 1 else 0.0
        for i in range(out_len):
            pos = i * scale
            left = int(pos)
            right = min(in_len - 1, left + 1)
            frac = pos - left
            interpolated = samples[left] * (1.0 - frac) + samples[right] * frac
            val = max(-32768, min(32767, int(round(interpolated))))
            struct.pack_into("<h", out, i * PCM16_BYTES_PER_SAMPLE, val)

    return bytes(out)


def chunk_pcm_bytes(
    pcm_bytes: bytes,
    sample_rate: int = TARGET_SAMPLE_RATE,
    chunk_ms: int = DEFAULT_CHUNK_MS,
) -> list[bytes]:
    """Slice mono PCM16 bytes into fixed-duration chunks (~100 ms = 3200 B at 16 kHz)."""
    if sample_rate <= 0 or chunk_ms <= 0:
        raise AudioFormatError("sample_rate and chunk_ms must be positive.")
    validate_pcm16_chunk(pcm_bytes, allow_empty=True)
    if not pcm_bytes:
        return []
    bytes_per_chunk = max(
        PCM16_BYTES_PER_SAMPLE,
        (sample_rate * PCM16_BYTES_PER_SAMPLE * chunk_ms) // 1000,
    )
    if bytes_per_chunk % PCM16_BYTES_PER_SAMPLE != 0:
        bytes_per_chunk += 1
    return [pcm_bytes[i : i + bytes_per_chunk] for i in range(0, len(pcm_bytes), bytes_per_chunk)]


def validate_pcm16_chunk(
    pcm_bytes: bytes,
    *,
    max_bytes: int = MAX_AUDIO_CHUNK_BYTES,
    allow_empty: bool = False,
) -> None:
    """Validate PCM16 buffer alignment and byte-size cap."""
    if not pcm_bytes:
        if allow_empty:
            return
        raise AudioFormatError("Audio chunk is empty.")
    if len(pcm_bytes) > max_bytes:
        raise AudioFormatError(
            f"Audio chunk ({len(pcm_bytes)} bytes) exceeds maximum allowed size ({max_bytes})."
        )
    if len(pcm_bytes) % PCM16_BYTES_PER_SAMPLE != 0:
        raise AudioFormatError(
            "Audio chunk length must be a multiple of 2 bytes for signed 16-bit PCM."
        )


def decode_base64_pcm(b64_audio: str, *, max_bytes: int = MAX_AUDIO_CHUNK_BYTES) -> bytes:
    """Decode and validate a base64-encoded PCM16 audio chunk."""
    if not b64_audio or not b64_audio.strip():
        raise AudioFormatError("Base64 audio payload is empty.")
    try:
        raw = base64.b64decode(b64_audio, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AudioFormatError("Invalid base64 encoding in audio chunk.") from exc
    validate_pcm16_chunk(raw, max_bytes=max_bytes, allow_empty=False)
    return raw
