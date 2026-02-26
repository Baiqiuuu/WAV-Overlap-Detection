"""
Detect overlapping (both non-silent) time segments between two WAV files.
Output: table of segments as MM:SS.X - MM:SS.X, rounded up to 1 decimal.
"""
import math
import numpy as np
from scipy.io import wavfile


def load_wav_mono(path: str):
    """Load WAV and return (sample_rate, mono_audio_array)."""
    sr, data = wavfile.read(path)
    if data.ndim == 2:
        data = data.mean(axis=1)
    if data.dtype != np.float64:
        data = data.astype(np.float64) / (np.iinfo(data.dtype).max if np.issubdtype(data.dtype, np.integer) else 1.0)
    return sr, data


def round_to_decimals(x: float, decimals: int, direction: str) -> float:
    """Round x to `decimals` places. direction: 'up' or 'down'."""
    if decimals < 1 or decimals > 3:
        decimals = 1
    scale = 10**decimals
    if direction == "up":
        return math.ceil(x * scale) / scale
    return math.floor(x * scale) / scale


def seconds_to_mmss(seconds: float, decimals: int = 1, round_direction: str = "up") -> str:
    """Format seconds as MM:SS.XXX. decimals in 1..3; round_direction 'up' or 'down'."""
    s = round_to_decimals(seconds, decimals, round_direction)
    m = int(s // 60)
    s_frac = s - m * 60
    # width for seconds: 1 decimal -> "27.4" (4), 2 -> "27.45" (5), 3 -> "27.456" (6)
    w = 3 + decimals
    return f"{m:02d}:{s_frac:0{w}.{decimals}f}"


def compute_energy_frames(samples: np.ndarray, sr: int, frame_sec: float = 0.01) -> np.ndarray:
    """Return RMS energy per frame (time steps)."""
    n = len(samples)
    frame_len = int(sr * frame_sec)
    n_frames = (n + frame_len - 1) // frame_len
    pad = n_frames * frame_len - n
    if pad > 0:
        samples = np.pad(samples, (0, pad), mode="constant", constant_values=0)
    frames = samples.reshape(-1, frame_len)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    return rms


# 仅低于此 RMS 视为静音（归一化振幅下），其余都算“有声音”
TRUE_SILENCE_RMS = 1e-6


def find_active_mask(energy: np.ndarray, silence_rms: float = TRUE_SILENCE_RMS) -> np.ndarray:
    """Boolean mask: True where energy > silence_rms (only true silence excluded)."""
    return energy > silence_rms


def align_to_time_grid(n_frames: int, frame_sec: float) -> np.ndarray:
    """Time in seconds for each frame center."""
    return (np.arange(n_frames) + 0.5) * frame_sec


def find_overlap_segments(
    path1: str,
    path2: str,
    frame_sec: float = 0.01,
    silence_rms: float = TRUE_SILENCE_RMS,
    merge_gap_sec: float = 0.3,
) -> list[tuple[float, float]]:
    """
    Return list of (start_sec, end_sec) where both WAVs have non-silent audio.
    Segments whose gap is <= merge_gap_sec (grace period) are merged into one.
    """
    sr1, s1 = load_wav_mono(path1)
    sr2, s2 = load_wav_mono(path2)

    # Work in common time duration (min of both lengths)
    t1 = len(s1) / sr1
    t2 = len(s2) / sr2
    t_common = min(t1, t2)

    # Number of frames in common duration
    n_frames = int(round(t_common / frame_sec))
    if n_frames <= 0:
        return []

    # Resample both to same number of samples for common duration
    n_samp1 = int(t_common * sr1)
    n_samp2 = int(t_common * sr2)
    s1_crop = s1[:n_samp1]
    s2_crop = s2[:n_samp2]

    e1 = compute_energy_frames(s1_crop, sr1, frame_sec)
    e2 = compute_energy_frames(s2_crop, sr2, frame_sec)

    # Trim to same number of frames (in case of rounding)
    n = min(len(e1), len(e2), n_frames)
    e1, e2 = e1[:n], e2[:n]

    active1 = find_active_mask(e1, silence_rms)
    active2 = find_active_mask(e2, silence_rms)
    overlap = active1 & active2

    # Convert to segments: (start_sec, end_sec) per contiguous overlap
    segments = []
    i = 0
    while i < n:
        if not overlap[i]:
            i += 1
            continue
        start_sec = i * frame_sec
        while i < n and overlap[i]:
            i += 1
        end_sec = i * frame_sec
        segments.append((start_sec, end_sec))

    # Merge segments that are close (gap <= merge_gap_sec)
    merged = []
    for s, e in segments:
        if merged and (s - merged[-1][1]) <= merge_gap_sec:
            merged[-1] = (merged[-1][0], e)
        else:
            merged.append((s, e))

    return merged


def _round_mode_directions(round_mode: str) -> tuple[str, str]:
    """Return (start_direction, end_direction). 'up' or 'down'."""
    if round_mode == "round_up":
        return "up", "up"
    if round_mode == "round_down":
        return "down", "down"
    # default: start_down_end_up
    return "down", "up"


def format_table(
    segments: list[tuple[float, float]],
    decimals: int = 1,
    round_mode: str = "start_down_end_up",
) -> str:
    """Format segments as numbered table: index    MM:SS.X - MM:SS.X"""
    start_dir, end_dir = _round_mode_directions(round_mode)
    lines = []
    for i, (start, end) in enumerate(segments, start=1):
        a = seconds_to_mmss(start, decimals, start_dir)
        b = seconds_to_mmss(end, decimals, end_dir)
        lines.append(f"{i}    {a} - {b}")
    return "\n".join(lines)


def get_overlap_table(
    path1: str,
    path2: str,
    decimals: int = 1,
    round_mode: str = "start_down_end_up",
    grace_period_sec: float = 0.3,
) -> tuple[list[dict], str]:
    """
    Returns (list of {index, start_str, end_str, start_sec, end_sec}, table_text).
    decimals: 1, 2, or 3. round_mode: 'start_down_end_up', 'round_up', or 'round_down'.
    grace_period_sec: merge two segments into one if the gap between them is <= this (default 0.3s).
    """
    if decimals < 1 or decimals > 3:
        decimals = 1
    segments = find_overlap_segments(path1, path2, merge_gap_sec=grace_period_sec)
    start_dir, end_dir = _round_mode_directions(round_mode)
    rows = []
    for i, (start, end) in enumerate(segments, start=1):
        start_str = seconds_to_mmss(start, decimals, start_dir)
        end_str = seconds_to_mmss(end, decimals, end_dir)
        rows.append({
            "index": i,
            "start": start_str,
            "end": end_str,
            "start_sec": round_to_decimals(start, decimals, start_dir),
            "end_sec": round_to_decimals(end, decimals, end_dir),
        })
    table_text = format_table(segments, decimals, round_mode)
    return rows, table_text
