import os
os.environ["HF_HOME"] = "/app/data/huggingface_cache"

import sys
import json
import logging
import math
import argparse
import urllib.request
import subprocess
from pathlib import Path
import re
import threading

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

WORK_DIR = Path("/app/data/temp_extraction")
OUTPUT_DIR = Path("/app/data/extracted_clips")
SURAH_CACHE_DIR = Path("/app/data/surah_cache")
WORK_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SURAH_CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Maximum number of cached surah files to keep on disk
MAX_SURAH_CACHE = 10

# ========== CACHING SINGLETONS ==========

_model_cache = {}
_model_lock = threading.Lock()

def get_whisper_model(size='small'):
    """Load Whisper model once and reuse across requests."""
    if size not in _model_cache:
        with _model_lock:
            if size not in _model_cache:  # Double-check inside lock
                try:
                    import stable_whisper
                except ImportError:
                    logger.info("installing stable_whisper...")
                    subprocess.run([sys.executable, "-m", "pip", "install", "--no-cache-dir", "faster-whisper", "stable-ts", "torch", "torchaudio", "--extra-index-url", "https://download.pytorch.org/whl/cpu"], check=True)
                    import stable_whisper
                
                logger.info(f"Loading faster-whisper model '{size}' (one-time)...")
                try:
                    _model_cache[size] = stable_whisper.load_faster_whisper(size, device="cuda", compute_type="float16")
                    logger.info(f"faster-whisper model '{size}' loaded successfully on CUDA.")
                except Exception as e:
                    logger.warning(f"Failed to load faster-whisper on CUDA: {e}. Falling back to CPU...")
                    _model_cache[size] = stable_whisper.load_faster_whisper(size, device="cpu", compute_type="int8")
    return _model_cache[size]

_text_cache = {}
_text_cache_lock = threading.Lock()

def _enforce_surah_cache_limit():
    """Remove oldest cached surah files if we exceed MAX_SURAH_CACHE."""
    try:
        cached_files = sorted(SURAH_CACHE_DIR.glob("*_full.mp3"), key=lambda f: f.stat().st_atime)
        while len(cached_files) > MAX_SURAH_CACHE:
            oldest = cached_files.pop(0)
            oldest.unlink(missing_ok=True)
            logger.info(f"Evicted old surah cache: {oldest.name}")
    except Exception as e:
        logger.warning(f"Cache eviction error: {e}")

RECITERS_MP3QURAN = {
    "ajmi": "https://server10.mp3quran.net/ajm/{surah:03d}.mp3",
    "maher": "https://server12.mp3quran.net/maher/{surah:03d}.mp3",
    "mishary": "https://server8.mp3quran.net/afs/{surah:03d}.mp3",
    "yasser": "https://server11.mp3quran.net/yasser/{surah:03d}.mp3",
    "mousa": "https://server14.mp3quran.net/mousa/Rewayat-Hafs-A-n-Assem/{surah:03d}.mp3",
    "raad_alkurdi": "https://server6.mp3quran.net/kurdi/{surah:03d}.mp3"
}

RECITERS_TIMING_ID = {
    "ajmi": 5,
    "maher": 133,
    "mishary": 123,
    "yasser": 92,
    "mousa": 243,
    "raad_alkurdi": 221
}

HUROOF_MUQATTAAH = {
    "الم": "ألف لام ميم",
    "المص": "ألف لام ميم صاد",
    "الر": "ألف لام را",
    "المر": "ألف لام ميم را",
    "كهيعص": "كاف ها يا عين صاد",
    "طه": "طا ها",
    "طسم": "طا سين ميم",
    "طس": "طا سين",
    "يس": "يا سين",
    "ص": "صاد",
    "حم": "حا ميم",
    "عسق": "عين سين قاف",
    "ق": "قاف",
    "ن": "نون"
}

def clean_arabic(text):
    # Remove all diacritics and tashkeel for Whisper alignment
    text = re.sub(r'[\u0617-\u061A\u064B-\u0652\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED]', '', text)
    return text.strip()

def download_full_surah(reciter_id, surah_id):
    url = RECITERS_MP3QURAN[reciter_id].format(surah=surah_id)
    # Use persistent cache directory instead of temp
    cache_file = SURAH_CACHE_DIR / f"{reciter_id}_{surah_id:03d}_full.mp3"
    
    if cache_file.exists():
        logger.info(f"Full Surah {surah_id} for {reciter_id} found in cache.")
        # Touch the file to update access time for LRU eviction
        cache_file.touch()
        return cache_file

    logger.info(f"Downloading full Surah {surah_id} from {url}...")
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    
    temp_file = WORK_DIR / f"temp_raw_{reciter_id}_{surah_id:03d}.mp3"
    with urllib.request.urlopen(req, timeout=120) as response:
        with open(temp_file, 'wb') as f:
            f.write(response.read())
            
    logger.info("Sanitizing audio file (stripping cover art and junk data)...")
    try:
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(temp_file),
            "-vn",                  # Strip video (cover art)
            "-map", "0:a",          # Only map audio stream explicitly
            "-c:a", "copy",         # Copy audio stream without re-encoding
            "-map_metadata", "-1",  # Strip metadata (tags, covers)
            str(cache_file)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to sanitize audio: {e.output.decode(errors='ignore')}")
        if temp_file.exists(): temp_file.unlink()
        raise e
        
    if temp_file.exists():
        temp_file.unlink()
    
    # Enforce cache size limit
    _enforce_surah_cache_limit()
    return cache_file

def fetch_surah_texts(surah_id):
    # Check in-memory cache first
    with _text_cache_lock:
        if surah_id in _text_cache:
            logger.info(f"Surah {surah_id} texts found in memory cache.")
            return _text_cache[surah_id]

    # Fetch Uthmani text for JSON output
    url_uthmani = f"http://api.alquran.cloud/v1/surah/{surah_id}/quran-uthmani"
    req1 = urllib.request.Request(url_uthmani, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req1, timeout=15) as response:
        data_uthmani = json.loads(response.read().decode())['data']['ayahs']
        
    # Fetch Simple Clean text for Whisper alignment
    url_clean = f"http://api.alquran.cloud/v1/surah/{surah_id}/quran-simple-clean"
    req2 = urllib.request.Request(url_clean, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req2, timeout=15) as response:
        data_clean = json.loads(response.read().decode())['data']['ayahs']
    
    ayahs = {}
    for au, ac in zip(data_uthmani, data_clean):
        ayah_num = au['numberInSurah']
        text_u = au['text']
        text_c = ac['text']
        
        if ayah_num == 1 and text_u.startswith("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ ") and surah_id != 1:
            text_u = text_u.replace("بِسْمِ ٱللَّهِ ٱلرَّحْمَٰنِ ٱلرَّحِيمِ ", "")
            text_c = text_c.replace("بسم الله الرحمن الرحيم ", "")
            
        ayahs[ayah_num] = {
            "uthmani": text_u.split(),
            "clean": text_c.split()
        }
    
    # Store in memory cache
    with _text_cache_lock:
        _text_cache[surah_id] = ayahs
    
    return ayahs

def _build_ayah_word_entries(ayahs_text, ayah_num, word_slice=None):
    uthmani_words = ayahs_text[ayah_num]["uthmani"]
    clean_words = ayahs_text[ayah_num]["clean"]
    min_len = min(len(uthmani_words), len(clean_words))
    indices = range(min_len)
    if word_slice is not None:
        indices = list(indices)[word_slice]

    entries = []
    for i in indices:
        clean_word = clean_words[i]
        uthmani_word = uthmani_words[i]
        phonetic_word = HUROOF_MUQATTAAH.get(clean_word, clean_word)
        entries.append({
            "ayah": ayah_num,
            "w": uthmani_word,
            "clean": clean_word,
            "phonetic": phonetic_word,
        })
    return entries


def _run_forced_alignment(model, clip_path, aligned_words_mapping, start_ayah, end_ayah):
    exact_text_clean = " ".join(w["phonetic"] for w in aligned_words_mapping)
    result = model.align(str(clip_path), exact_text_clean, language="ar", vad=True)

    whisper_words = []
    for segment in result.segments:
        for w in segment.words:
            whisper_words.append(w)

    target_start_time = None
    target_end_time = None
    prev_word_end_time = 0.0
    next_word_start_time = None
    target_ayah_words = []

    w_idx = 0
    for mapped in aligned_words_mapping:
        expected_clean = mapped["phonetic"]
        expected_len = len(expected_clean.replace(" ", ""))
        if expected_len == 0:
            continue

        word_start = None
        word_end = None
        matched_chars = 0

        while w_idx < len(whisper_words) and matched_chars < expected_len:
            curr_w = whisper_words[w_idx]
            curr_text = curr_w.word.strip().replace(" ", "")
            if curr_text:
                if word_start is None:
                    word_start = curr_w.start
                word_end = curr_w.end
                matched_chars += len(curr_text)
            w_idx += 1

        if word_start is None:
            continue

        if mapped["ayah"] < start_ayah:
            prev_word_end_time = word_end
        elif start_ayah <= mapped["ayah"] <= end_ayah:
            if target_start_time is None:
                target_start_time = word_start
            target_end_time = word_end
            target_ayah_words.append({
                "ayah": mapped["ayah"],
                "w": mapped["w"],
                "start": word_start,
                "end": word_end,
            })
        elif mapped["ayah"] > end_ayah:
            if next_word_start_time is None:
                next_word_start_time = word_start

    expected_words = len([w for w in aligned_words_mapping if start_ayah <= w["ayah"] <= end_ayah])
    actual_words = len(target_ayah_words)
    non_zero_words = sum(1 for w in target_ayah_words if w["end"] > w["start"])
    match_ratio = actual_words / max(1, expected_words)
    non_zero_ratio = non_zero_words / max(1, expected_words)
    aligned_span = (
        (target_end_time - target_start_time)
        if (target_start_time is not None and target_end_time is not None)
        else 0.0
    )

    return {
        "target_start_time": target_start_time,
        "target_end_time": target_end_time,
        "prev_word_end_time": prev_word_end_time,
        "next_word_start_time": next_word_start_time,
        "target_ayah_words": target_ayah_words,
        "expected_words": expected_words,
        "actual_words": actual_words,
        "non_zero_words": non_zero_words,
        "match_ratio": match_ratio,
        "non_zero_ratio": non_zero_ratio,
        "aligned_span": aligned_span,
    }


def extract_clip(reciter_id, surah_id, start_ayah, end_ayah, pad_seconds=0.0):
    if reciter_id not in RECITERS_MP3QURAN:
        logger.error(f"Reciter '{reciter_id}' not found.")
        return

    clip_name = f"{reciter_id}_{surah_id:03d}_{start_ayah}-{end_ayah}"
    final_clip_path = OUTPUT_DIR / f"{clip_name}.mp3"
    final_json_path = OUTPUT_DIR / f"{clip_name}.json"

    if final_json_path.exists():
        logger.info(f"Existing JSON found at {final_json_path}. Deleting to ensure fresh extraction.")
        final_json_path.unlink()
    if final_clip_path.exists():
        final_clip_path.unlink()

    logger.info("=== Phase 1: Preparation ===")
    full_audio_path = None
    align_clip_path = None
    retry_clip_path = None

    try:
        full_audio_path = download_full_surah(reciter_id, surah_id)
        ayahs_text = fetch_surah_texts(surah_id)

        if start_ayah not in ayahs_text or end_ayah not in ayahs_text:
            logger.error("Ayah bounds error.")
            return None

        logger.info("=== Phase 2: Macro-Alignment (Mp3Quran API) ===")
        timing_url = f"https://mp3quran.net/api/v3/ayat_timing?surah={surah_id}&read={RECITERS_TIMING_ID[reciter_id]}"
        req = urllib.request.Request(timing_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15) as response:
            api_data = json.loads(response.read().decode())
            if isinstance(api_data, dict) and "times" in api_data:
                timings = api_data["times"]
            elif isinstance(api_data, dict) and "ayat_timing" in api_data:
                timings = api_data["ayat_timing"]
            elif isinstance(api_data, list):
                timings = api_data
            else:
                timings = next((v for v in api_data.values() if isinstance(v, list)), [])

        if not timings:
            logger.error("Failed to parse timings array from Mp3Quran API")
            return None

        timings_by_ayah = {t["ayah"]: t for t in timings if "ayah" in t}
        target_start_timing = timings_by_ayah.get(start_ayah)
        target_end_timing = timings_by_ayah.get(end_ayah)
        if not target_start_timing or not target_end_timing:
            logger.error("Target timing data not found.")
            return None

        # --- PROPORTIONAL SCALING FIX ---
        api_total_duration = float(timings[-1]["end_time"]) / 1000.0

        actual_duration = api_total_duration
        try:
            probe_cmd = [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", str(full_audio_path),
            ]
            probe_out = subprocess.check_output(probe_cmd, text=True).strip()
            if probe_out:
                actual_duration = float(probe_out)
        except Exception as e:
            logger.warning(f"Could not get actual duration from ffprobe: {e}")

        ratio = 1.0
        if abs(actual_duration - api_total_duration) > (0.05 * api_total_duration):
            ratio = actual_duration / api_total_duration
            logger.info(
                f"Timing mismatch detected. Scaling timings by ratio: {ratio:.4f} "
                f"(Actual: {actual_duration}s, API: {api_total_duration}s)"
            )

        api_start = float(target_start_timing["start_time"]) / 1000.0 * ratio
        api_end = float(target_end_timing["end_time"]) / 1000.0 * ratio
        expected_target_duration = max(0.5, api_end - api_start)

        # Decouple tight alignment window (+/- 3s) from user-requested pad_seconds (e.g. 10s).
        # This prevents long adjacent ayahs (like Al-Baqarah 2:282) from overflowing the aligner.
        align_margin_before = 3.0
        align_margin_after = 6.0 if end_ayah == len(ayahs_text) else 3.0
        align_start = max(0.0, api_start - align_margin_before)
        align_end = min(actual_duration, api_end + align_margin_after)
        align_duration = max(0.5, align_end - align_start)

        align_clip_path = WORK_DIR / f"align_{clip_name}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(full_audio_path),
                "-ss", str(align_start),
                "-t", str(align_duration),
                "-vn",
                "-acodec", "pcm_s16le", "-ar", "44100",
                str(align_clip_path),
            ],
            check=True,
        )

        if not align_clip_path.exists() or align_clip_path.stat().st_size < 1024:
            logger.error("Alignment clip empty after output seeking. Cannot proceed.")
            return None

        logger.info("=== Phase 3: Proportional Context Text for Alignment ===")
        aligned_words_mapping = []

        # Leading context: only include the tail fraction of the previous ayah that actually falls in [align_start, api_start]
        if start_ayah == 1:
            if align_start < 1.0:
                if surah_id == 1:
                    dummy_text = "أعوذ بالله من الشيطان الرجيم"
                else:
                    dummy_text = "أعوذ بالله من الشيطان الرجيم بسم الله الرحمن الرحيم"
                for w in dummy_text.split():
                    aligned_words_mapping.append({"ayah": -1, "w": w, "clean": w, "phonetic": w})
        elif align_start < api_start and (start_ayah - 1) in ayahs_text:
            prev_ayah = start_ayah - 1
            prev_t = timings_by_ayah.get(prev_ayah)
            prev_dur = (
                max(0.5, (float(prev_t["end_time"]) - float(prev_t["start_time"])) / 1000.0 * ratio)
                if prev_t
                else 10.0
            )
            overlap_before = max(0.0, api_start - align_start)
            frac_before = min(1.0, overlap_before / prev_dur)
            prev_total = min(len(ayahs_text[prev_ayah]["uthmani"]), len(ayahs_text[prev_ayah]["clean"]))
            if frac_before >= 0.85 and prev_total <= 25:
                k_prev = prev_total
            else:
                k_prev = min(prev_total, max(3, min(15, math.ceil(prev_total * frac_before) + 2)))
            aligned_words_mapping.extend(_build_ayah_word_entries(ayahs_text, prev_ayah, slice(-k_prev, None)))

        # Target ayahs (full text)
        for a in range(start_ayah, end_ayah + 1):
            aligned_words_mapping.extend(_build_ayah_word_entries(ayahs_text, a))

        # Trailing context: only include the head fraction of the next ayah that actually falls in [api_end, align_end]
        if end_ayah == len(ayahs_text):
            for w in "صدق الله العظيم".split():
                aligned_words_mapping.append({"ayah": 999, "w": w, "clean": w, "phonetic": w})
        elif align_end > api_end and (end_ayah + 1) in ayahs_text:
            next_ayah = end_ayah + 1
            next_t = timings_by_ayah.get(next_ayah)
            next_dur = (
                max(0.5, (float(next_t["end_time"]) - float(next_t["start_time"])) / 1000.0 * ratio)
                if next_t
                else 10.0
            )
            overlap_after = max(0.0, align_end - api_end)
            frac_after = min(1.0, overlap_after / next_dur)
            next_total = min(len(ayahs_text[next_ayah]["uthmani"]), len(ayahs_text[next_ayah]["clean"]))
            if frac_after >= 0.85 and next_total <= 25:
                k_next = next_total
            else:
                k_next = min(next_total, max(3, min(15, math.ceil(next_total * frac_after) + 2)))
            aligned_words_mapping.extend(_build_ayah_word_entries(ayahs_text, next_ayah, slice(0, k_next)))

        logger.info(
            f"Target verses: {start_ayah}-{end_ayah} (API {api_start:.2f}s-{api_end:.2f}s, "
            f"align window {align_start:.2f}s-{align_end:.2f}s, total align words={len(aligned_words_mapping)})."
        )

        logger.info("=== Phase 4: Micro-Alignment (Stable Whisper) ===")
        model = get_whisper_model('large-v3')
        try:
            align_info = _run_forced_alignment(model, align_clip_path, aligned_words_mapping, start_ayah, end_ayah)
        except Exception as e:
            import traceback
            logger.error(f"Alignment crashed: {e}")
            logger.error(traceback.format_exc())
            raise e

        logger.info(
            f"Alignment matched {align_info['actual_words']}/{align_info['expected_words']} words "
            f"({align_info['match_ratio']*100:.1f}%), non-zero={align_info['non_zero_words']} "
            f"({align_info['non_zero_ratio']*100:.1f}%), span={align_info['aligned_span']:.2f}s "
            f"(expected ~{expected_target_duration:.2f}s)"
        )

        def _is_alignment_healthy(info):
            return (
                info["target_start_time"] is not None
                and info["match_ratio"] >= 0.7
                and info["non_zero_ratio"] >= 0.6
                and info["aligned_span"] >= expected_target_duration * 0.45
                and info["aligned_span"] <= expected_target_duration * 1.85
            )

        active_align_start = align_start
        if not _is_alignment_healthy(align_info):
            logger.warning(
                "Context alignment quality check failed (collapsed words or span drift). "
                "Retrying on tight target-only window..."
            )
            retry_start = max(0.0, api_start - 1.5)
            retry_end = min(actual_duration, api_end + 1.5)
            retry_duration = max(0.5, retry_end - retry_start)
            retry_clip_path = WORK_DIR / f"align_retry_{clip_name}.wav"
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", str(full_audio_path),
                    "-ss", str(retry_start),
                    "-t", str(retry_duration),
                    "-vn",
                    "-acodec", "pcm_s16le", "-ar", "44100",
                    str(retry_clip_path),
                ],
                check=True,
            )
            target_only_mapping = []
            for a in range(start_ayah, end_ayah + 1):
                target_only_mapping.extend(_build_ayah_word_entries(ayahs_text, a))
            retry_info = _run_forced_alignment(model, retry_clip_path, target_only_mapping, start_ayah, end_ayah)
            logger.info(
                f"Retry alignment matched {retry_info['actual_words']}/{retry_info['expected_words']} words, "
                f"non-zero={retry_info['non_zero_words']} ({retry_info['non_zero_ratio']*100:.1f}%), "
                f"span={retry_info['aligned_span']:.2f}s"
            )
            if _is_alignment_healthy(retry_info):
                align_info = retry_info
                active_align_start = retry_start
            else:
                logger.warning(
                    "Retry alignment also failed quality check; falling back to exact Mp3Quran API ayah boundaries."
                )
                fallback_words = []
                for a in range(start_ayah, end_ayah + 1):
                    t_a = timings_by_ayah.get(a)
                    a_start = float(t_a["start_time"]) / 1000.0 * ratio if t_a else api_start
                    a_end = float(t_a["end_time"]) / 1000.0 * ratio if t_a else api_end
                    entries = _build_ayah_word_entries(ayahs_text, a)
                    per_w = max(0.05, (a_end - a_start) / max(1, len(entries)))
                    for idx_w, entry in enumerate(entries):
                        fallback_words.append({
                            "ayah": a,
                            "w": entry["w"],
                            "start": (a_start - api_start) + idx_w * per_w,
                            "end": (a_start - api_start) + (idx_w + 1) * per_w,
                        })
                align_info = {
                    "target_start_time": 0.0,
                    "target_end_time": expected_target_duration,
                    "prev_word_end_time": 0.0,
                    "next_word_start_time": None,
                    "target_ayah_words": fallback_words,
                }
                active_align_start = api_start

        # Convert aligned boundaries to absolute timestamps in full_audio_path
        abs_target_start = active_align_start + align_info["target_start_time"]
        abs_target_end = active_align_start + align_info["target_end_time"]
        abs_prev_end = (
            active_align_start + align_info["prev_word_end_time"]
            if align_info["prev_word_end_time"] > 0
            else 0.0
        )
        abs_next_start = (
            active_align_start + align_info["next_word_start_time"]
            if align_info["next_word_start_time"] is not None
            else None
        )

        # Dynamic micro-padding around exact speech boundaries
        pad_start_val = 0.250
        if abs_prev_end > 0 and abs_prev_end < abs_target_start:
            silence_gap = abs_target_start - abs_prev_end
            pad_start_val = min(0.300, silence_gap * 0.9)

        if abs_next_start is not None and abs_next_start > abs_target_end:
            next_gap = abs_next_start - abs_target_end - 0.050
            pad_end_val = min(2.0, max(0.250, next_gap))
        else:
            remaining = actual_duration - abs_target_end
            pad_end_val = min(2.0, max(0.500, remaining * 0.5))

        final_slice_start = max(0.0, abs_target_start - pad_start_val - pad_seconds)
        final_slice_end = min(actual_duration, abs_target_end + pad_end_val + pad_seconds)
        if final_slice_end <= final_slice_start:
            final_slice_end = min(actual_duration, abs_target_end + 0.5)

        clip_duration = final_slice_end - final_slice_start

        logger.info(f"[TIMING] abs_target={abs_target_start:.3f}s -> {abs_target_end:.3f}s (span={abs_target_end - abs_target_start:.3f}s)")
        logger.info(f"[TIMING] final_slice={final_slice_start:.3f}s -> {final_slice_end:.3f}s (duration={clip_duration:.3f}s, pad_seconds={pad_seconds:.1f}s)")

        # Fade in/out 150ms
        fade_in_dur = min(0.150, pad_start_val + pad_seconds)
        fade_out_dur = min(0.150, pad_end_val + pad_seconds)
        fade_out_start = max(0.0, clip_duration - fade_out_dur)
        audio_filter = f"afade=t=in:st=0:d={fade_in_dur:.3f},afade=t=out:st={fade_out_start:.3f}:d={fade_out_dur:.3f}"

        logger.info("=== Phase 5: Micro-Slicing Audio (Accurate Output Seek) ===")
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(full_audio_path),
                "-ss", str(final_slice_start),
                "-t", str(clip_duration),
                "-vn",
                "-af", audio_filter,
                "-b:a", "192k",
                str(final_clip_path),
            ],
            check=True,
        )

        logger.info("=== Phase 6: JSON Generation ===")
        verses = {}
        for word_data in align_info["target_ayah_words"]:
            a_id = str(word_data["ayah"])
            if a_id not in verses:
                verses[a_id] = {"words": []}

            # Convert to absolute surah timeline, then shift relative to final_slice_start
            abs_w_start = active_align_start + word_data["start"]
            abs_w_end = active_align_start + word_data["end"]
            shifted_start = abs_w_start - final_slice_start
            shifted_end = abs_w_end - final_slice_start

            verses[a_id]["words"].append({
                "w": word_data["w"],
                "start": int(max(0.0, shifted_start) * 1000),
                "end": int(max(0.0, shifted_end) * 1000),
            })

        # Post-process to smooth tiny silence gaps
        for a_id, v_data in verses.items():
            words = v_data["words"]
            for i in range(1, len(words)):
                gap = words[i]["start"] - words[i - 1]["end"]
                if 0 < gap < 800:
                    words[i - 1]["end"] = words[i]["start"]

        final_json = {
            "surah": surah_id,
            "start_ayah": start_ayah,
            "end_ayah": end_ayah,
            "reciter": reciter_id,
            "verses": verses,
        }

        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(final_json, f, ensure_ascii=False, indent=2)
        logger.info(f"JSON written successfully to {final_json_path}")

        logger.info(f"Done. Extracted: {final_clip_path}")
        return str(final_clip_path), str(final_json_path)

    finally:
        logger.info("=== Phase 7: Cleanup ===")
        try:
            if align_clip_path and align_clip_path.exists():
                align_clip_path.unlink()
            if retry_clip_path and retry_clip_path.exists():
                retry_clip_path.unlink()
            if full_audio_path and full_audio_path.exists():
                full_audio_path.unlink()
        except Exception as e:
            logger.warning(f"Cleanup error: {e}")

def extract_custom_clip(audio_path_str, surah_id, start_ayah, end_ayah, pad_seconds=0.0, is_pretrimmed=False):
    import difflib
    import re
    audio_path = Path(audio_path_str)
    if not audio_path.exists():
        logger.error(f"Custom audio file not found: {audio_path}")
        return None
        
    clip_name = f"custom_{surah_id:03d}_{start_ayah}-{end_ayah}"
    final_clip_path = OUTPUT_DIR / f"{clip_name}.mp3"
    final_json_path = OUTPUT_DIR / f"{clip_name}.json"
    
    logger.info("=== Phase 1: Preparation (Custom Audio) ===")
    ayahs_text = fetch_surah_texts(surah_id)
    
    if start_ayah not in ayahs_text or end_ayah not in ayahs_text:
        logger.error(f"Ayah bounds error.")
        return None

    aligned_words_mapping = []
    text_for_whisper = []
    for a in range(start_ayah, end_ayah + 1):
        uthmani_words = ayahs_text[a]["uthmani"]
        clean_words = ayahs_text[a]["clean"]
        min_len = min(len(uthmani_words), len(clean_words))
        for i in range(min_len):
            clean_word = clean_words[i]
            uthmani_word = uthmani_words[i]
            phonetic_word = HUROOF_MUQATTAAH.get(clean_word, clean_word)
            text_for_whisper.append(phonetic_word)
            aligned_words_mapping.append({
                "ayah": a, "w": uthmani_word, "clean": clean_word, "phonetic": phonetic_word
            })
            
    exact_text_clean = " ".join(text_for_whisper)
    model = get_whisper_model('OdyAsh/faster-whisper-base-ar-quran')

    # If audio is already pre-trimmed by the user, preserve its EXACT duration and cut!
    if is_pretrimmed:
        logger.info("Audio was pre-trimmed by user. Preserving exact cut duration and aligning text...")
        try:
            align_result = model.align(str(audio_path), exact_text_clean, language='ar', vad=True)
            align_words = []
            for segment in align_result.segments:
                for w in segment.words:
                    align_words.append(w)
        except Exception as e:
            logger.warning(f"VAD alignment failed on pretrimmed audio: {e}. Trying fallback without VAD...")
            try:
                align_result = model.align(str(audio_path), exact_text_clean, language='ar')
                align_words = []
                for segment in align_result.segments:
                    for w in segment.words:
                        align_words.append(w)
            except Exception as e2:
                logger.error(f"Fallback alignment failed: {e2}")
                align_words = []

        target_ayah_words = []
        w_idx = 0
        for mapped in aligned_words_mapping:
            expected_len = len(mapped["phonetic"].replace(" ", ""))
            if expected_len == 0: continue
            word_start = None
            word_end = None
            matched_chars = 0
            while w_idx < len(align_words) and matched_chars < expected_len:
                curr_w = align_words[w_idx]
                curr_text = curr_w.word.strip().replace(" ", "")
                if curr_text:
                    if word_start is None: word_start = curr_w.start
                    word_end = curr_w.end
                    matched_chars += len(curr_text)
                w_idx += 1
            if word_start is not None:
                target_ayah_words.append({
                    "ayah": mapped["ayah"], "w": mapped["w"], "start": word_start, "end": word_end
                })

        # Ensure final audio matches the pre-trimmed file exactly
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(audio_path),
            "-vn",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(final_clip_path)
        ], check=True)

        # Fallback if alignment matched too few words
        if len(target_ayah_words) == 0:
            probe_cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(final_clip_path)]
            try:
                dur = float(subprocess.check_output(probe_cmd, text=True).strip())
            except Exception:
                dur = 10.0
            total_w = len(aligned_words_mapping) or 1
            per_w = (dur * 1000) / total_w
            for idx, mapped in enumerate(aligned_words_mapping):
                target_ayah_words.append({
                    "ayah": mapped["ayah"],
                    "w": mapped["w"],
                    "start": (idx * per_w) / 1000,
                    "end": ((idx + 1) * per_w) / 1000
                })

        verses = {}
        for word_data in target_ayah_words:
            a_id = str(word_data["ayah"])
            if a_id not in verses:
                verses[a_id] = {"words": []}
            verses[a_id]["words"].append({
                "w": word_data["w"],
                "start": int(max(0, word_data["start"]) * 1000),
                "end": int(word_data["end"] * 1000)
            })

        for a_id, v_data in verses.items():
            words = v_data["words"]
            for i in range(1, len(words)):
                gap = words[i]["start"] - words[i-1]["end"]
                if gap > 0 and gap < 800:
                    words[i-1]["end"] = words[i]["start"]

        final_json = {
            "surah": surah_id,
            "start_ayah": start_ayah,
            "end_ayah": end_ayah,
            "reciter": "custom",
            "verses": verses
        }
        with open(final_json_path, "w", encoding="utf-8") as f:
            json.dump(final_json, f, ensure_ascii=False, indent=2)

        logger.info(f"Pre-trimmed clip preserved successfully: {final_clip_path}")
        return str(final_clip_path), str(final_json_path)
        
    logger.info("=== Phase 2: Transcribing Custom Audio ===")
    # Use fine-tuned Quran model for better accuracy
    model = get_whisper_model('OdyAsh/faster-whisper-base-ar-quran')
    transcribe_result = model.transcribe(str(audio_path), language='ar', word_timestamps=True)
    
    whisper_words = []
    for segment in transcribe_result.segments:
        for w in segment.words:
            whisper_words.append(w)
            
    def norm(t):
        t = re.sub(r'[^\w\s]', '', t)
        t = re.sub(r'[\u0617-\u061A\u064B-\u0652\u06D6-\u06DC\u06DF-\u06E8\u06EA-\u06ED]', '', t)
        t = t.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ة', 'ه').replace('ى', 'ي')
        return t.strip()

    T_words_original = [w for w in whisper_words if norm(w.word)]
    T_words = [norm(w.word) for w in T_words_original]
    
    target_clean = []
    for a in range(start_ayah, end_ayah + 1):
        for cw in ayahs_text[a]["clean"]:
            target_clean.append(norm(cw))
            
    P_words = [w for w in target_clean if w]
    
    logger.info("=== Phase 3: Searching for Target Verses ===")
    best_ratio = -1
    best_start_idx = 0
    best_end_idx = 0
    target_len = len(P_words)
    
    for i in range(len(T_words)):
        for j in range(i + int(target_len * 0.5), min(len(T_words), i + int(target_len * 1.5) + 1)):
            window = T_words[i:j]
            sm = difflib.SequenceMatcher(None, window, P_words)
            ratio = sm.ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_start_idx = i
                best_end_idx = j - 1

    if best_ratio < 0.15 or target_len == 0:
        logger.error(f"Could not locate target verses in custom audio. Best match ratio: {best_ratio}")
        return None
        
    strict_start = T_words_original[best_start_idx].start
    strict_end = T_words_original[best_end_idx].end
    
    logger.info(f"Target found at approx {strict_start:.2f}s to {strict_end:.2f}s (Ratio: {best_ratio:.2f})")
    
    logger.info("=== Phase 4: Strict-Slice Custom Audio ===")
    macro_start = max(0, strict_start - pad_seconds - 5.0)
    macro_duration = (strict_end - strict_start) + (pad_seconds + 5.0) * 2

    strict_clip_path = OUTPUT_DIR / f"strict_{clip_name}.mp3"
    subprocess.run([
        "ffmpeg", "-y",
        "-ss", str(macro_start),
        "-i", str(audio_path),
        "-t", str(macro_duration),
        "-vn",
        "-b:a", "192k", str(strict_clip_path)
    ], check=True)
    
    logger.info("=== Phase 5: Micro-Alignment on Target ===")
    aligned_words_mapping = []
    text_for_whisper = []
    
    for a in range(start_ayah, end_ayah + 1):
        uthmani_words = ayahs_text[a]["uthmani"]
        clean_words = ayahs_text[a]["clean"]
        min_len = min(len(uthmani_words), len(clean_words))
        for i in range(min_len):
            clean_word = clean_words[i]
            uthmani_word = uthmani_words[i]
            phonetic_word = HUROOF_MUQATTAAH.get(clean_word, clean_word)
            text_for_whisper.append(phonetic_word)
            aligned_words_mapping.append({
                "ayah": a, "w": uthmani_word, "clean": clean_word, "phonetic": phonetic_word
            })
            
    exact_text_clean = " ".join(text_for_whisper)
    
    # Align the exact text to the ZERO-PADDING strict clip.
    # Enable VAD (Voice Activity Detection) so Whisper correctly tracks acoustic energy,
    # Tajweed elongations (Madds) and Waqf pauses instead of cutting off early.
    align_result = model.align(str(strict_clip_path), exact_text_clean, language='ar', vad=True)
    align_words = []
    for segment in align_result.segments:
        for w in segment.words:
            align_words.append(w)
            
    logger.info("=== Phase 6: Extracting Target Timings ===")
    target_start_time = None
    target_end_time = None
    target_ayah_words = []
    
    w_idx = 0
    for mapped in aligned_words_mapping:
        expected_len = len(mapped["phonetic"].replace(" ", ""))
        if expected_len == 0: continue
            
        word_start = None
        word_end = None
        matched_chars = 0
        
        while w_idx < len(align_words) and matched_chars < expected_len:
            curr_w = align_words[w_idx]
            curr_text = curr_w.word.strip().replace(" ", "")
            if curr_text:
                if word_start is None: word_start = curr_w.start
                word_end = curr_w.end
                matched_chars += len(curr_text)
            w_idx += 1
            
        if word_start is None: continue

        target_start_time = word_start if target_start_time is None else target_start_time
        target_end_time = word_end
        
        # We must shift the aligned word timestamps (which are relative to strict_clip) 
        # back to absolute timestamps in the ORIGINAL audio file!
        abs_start = macro_start + word_start
        abs_end = macro_start + word_end
        
        target_ayah_words.append({
            "ayah": mapped["ayah"], "w": mapped["w"], "start": abs_start, "end": abs_end
        })

    if target_start_time is None:
        logger.error("Failed to find target Ayahs in micro-alignment.")
        return None

    # Get duration of ORIGINAL audio
    try:
        probe_result = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                                       "format=duration", "-of",
                                       "default=noprint_wrappers=1:nokey=1", str(audio_path)],
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
        original_duration = float(probe_result.stdout.strip())
    except Exception:
        original_duration = strict_end + pad_seconds + 5.0

    # The absolute bounds of the target text in the ORIGINAL audio
    abs_target_start = macro_start + target_start_time
    abs_target_end = macro_start + target_end_time

    pad_start_val = 0.250
    # Final slice start relative to original audio
    final_slice_start = max(0, abs_target_start - pad_start_val - pad_seconds)
    
    remaining = original_duration - abs_target_end
    safe_padding = min(1.0, max(0.5, remaining * 0.5))
    final_slice_end = abs_target_end + safe_padding + pad_seconds
    final_slice_end = min(original_duration, final_slice_end)
    
    clip_duration = final_slice_end - final_slice_start
    fade_in_dur = min(0.150, pad_start_val)
    fade_out_dur = min(0.150, original_duration - final_slice_end if original_duration - final_slice_end > 0 else 0.150)
    fade_out_start = clip_duration - fade_out_dur
    
    audio_filter = f"afade=t=in:st=0:d={fade_in_dur:.3f},afade=t=out:st={fade_out_start:.3f}:d={fade_out_dur:.3f}"
    
    logger.info("=== Phase 7: Micro-Slicing Custom Audio ===")
    subprocess.run([
        "ffmpeg", "-y",
        "-ss", str(final_slice_start),
        "-i", str(audio_path), 
        "-t", str(clip_duration), 
        "-vn",
        "-af", audio_filter,
        "-b:a", "192k", str(final_clip_path)
    ])
    
    logger.info("=== Phase 8: JSON Generation (Custom Audio) ===")
    verses = {}
    for word_data in target_ayah_words:
        a_id = str(word_data["ayah"])
        if a_id not in verses:
            verses[a_id] = {"words": []}
            
        # Shift absolute timestamps to be relative to the new final_clip
        shifted_start = word_data["start"] - final_slice_start
        shifted_end = word_data["end"] - final_slice_start
        
        verses[a_id]["words"].append({
            "w": word_data["w"],
            "start": int(max(0, shifted_start) * 1000),
            "end": int(shifted_end * 1000)
        })

    for a_id, v_data in verses.items():
        words = v_data["words"]
        for i in range(1, len(words)):
            gap = words[i]["start"] - words[i-1]["end"]
            # Smooth minor gaps so word highlights don't flicker, while preserving legitimate long Madds
            if gap > 0 and gap < 800:
                words[i-1]["end"] = words[i]["start"]

    final_json = {
        "surah": surah_id,
        "start_ayah": start_ayah,
        "end_ayah": end_ayah,
        "reciter": "custom",
        "verses": verses
    }
    
    with open(final_json_path, "w", encoding="utf-8") as f:
        json.dump(final_json, f, ensure_ascii=False, indent=2)
        
    # Cleanup strict clip
    try:
        strict_clip_path.unlink(missing_ok=True)
    except:
        pass
        
    logger.info(f"JSON written successfully to {final_json_path}")
    return str(final_clip_path), str(final_json_path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reciter", required=True)
    parser.add_argument("--surah", required=True, type=int)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--end", required=True, type=int)
    args = parser.parse_args()
    extract_clip(args.reciter, args.surah, args.start, args.end)
