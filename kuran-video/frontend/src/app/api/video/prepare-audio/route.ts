import { NextResponse } from "next/server";
import fs from "fs/promises";
import fsSync from "fs";
import os from "os";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";
import axios from "axios";

const execFileAsync = promisify(execFile);
const TIMESTAMP_PATTERN = /^\d{1,3}(:\d{1,2}){0,2}(\.\d+)?$/;

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

async function downloadAudioToPublic(audioUrl: string, audioPath: string) {
  const absolutePath = path.join(process.cwd(), "public", audioPath);

  // Removed fileExists check to ensure we always fetch the latest audio 
  // (e.g. if padSeconds changed, the backend generates a new file with the same name)

  await fs.mkdir(path.dirname(absolutePath), { recursive: true });

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 30000);

  try {
    const response = await fetch(audioUrl, {
      cache: "no-store",
      signal: controller.signal,
      headers: {
        "User-Agent": "KuranNuruVideoRenderer/1.0",
      },
    });

    if (!response.ok) {
      throw new Error(`Failed to download audio ${audioUrl}: HTTP ${response.status}`);
    }

    const buffer = Buffer.from(await response.arrayBuffer());
    await fs.writeFile(absolutePath, buffer);
    return absolutePath;
  } finally {
    clearTimeout(timeout);
  }
}

export async function POST(req: Request) {
  try {
    const formData = await req.formData();
    const surahId = Number(formData.get("surahId"));
    const startVerse = Number(formData.get("startVerse"));
    const endVerse = Number(formData.get("endVerse"));
    const reciterId = formData.get("reciterId") as string || "mishary_alafasy";
    const customAudio = formData.get("customAudio") as File | null;
    const audioFilename = formData.get("audioFilename") as string | null;
    const trimStartParam = formData.get("trimStart") as string | null;
    const trimEndParam = formData.get("trimEnd") as string | null;
    let preTrimStartStr = formData.get("preTrimStart") as string | null;
    let preTrimEndStr = formData.get("preTrimEnd") as string | null;
    
    // Auto-correct common user mistake: using dot instead of colon for mm:ss
    // If they write "11.15" and there is no colon, convert it to "11:15"
    if (preTrimStartStr && preTrimStartStr.includes('.') && !preTrimStartStr.includes(':')) {
        preTrimStartStr = preTrimStartStr.replace('.', ':');
    }
    if (preTrimEndStr && preTrimEndStr.includes('.') && !preTrimEndStr.includes(':')) {
        preTrimEndStr = preTrimEndStr.replace('.', ':');
    }
    const padSeconds = Number(formData.get("padSeconds")) || 2.0;

    if (!Number.isInteger(surahId) || !Number.isInteger(startVerse) || !Number.isInteger(endVerse)) {
      return NextResponse.json({ error: "Invalid video options" }, { status: 400 });
    }

    const RECITER_KEYS: Record<string, string> = {
      mishary_alafasy: "mishary",
      maher_muaiqly: "maher",
      ahmed_ajmi: "ajmi",
      yasser_dosari: "yasser",
      abdullah_mousa: "mousa",
      raad_alkurdi: "raad_alkurdi"
    };
    const shortReciterKey = RECITER_KEYS[reciterId] || "mishary";

    const baseUrl = process.env.INTERNAL_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://backend:8000";
    let wordTimingsData: any = null;
    let globalAudioPath: string | null = null;
    let localMp3Path: string | null = null;

    if (audioFilename || (customAudio && customAudio.size > 0)) {
      const backendFormData = new FormData();
      backendFormData.append("surah", surahId.toString());
      backendFormData.append("start", startVerse.toString());
      backendFormData.append("end", endVerse.toString());
      backendFormData.append("pad_seconds", padSeconds.toString());
      if (trimStartParam) backendFormData.append("trim_start", trimStartParam);
      if (trimEndParam) backendFormData.append("trim_end", trimEndParam);

      if (audioFilename) {
        backendFormData.append("filename", audioFilename);
      } else if (customAudio) {
      
      let finalAudioBlob: Blob = customAudio;
      let finalAudioName = customAudio.name;
      
      const isVideo = customAudio.type.startsWith("video/") || 
                      /\.(mp4|webm|mkv|mov|avi|flv)$/i.test(customAudio.name);
      const shouldProcessAudio = Boolean(preTrimStartStr || preTrimEndStr || isVideo);

      // If pre-trimming is requested or file is a video, process using ffmpeg before sending to backend
      if (shouldProcessAudio) {
        if (preTrimStartStr && !TIMESTAMP_PATTERN.test(preTrimStartStr.trim())) {
          return NextResponse.json(
            { error: "Ön kesim başlangıç zaman formatı geçersiz (örn: 01:45 veya 11:15)." },
            { status: 400 }
          );
        }
        if (preTrimEndStr && !TIMESTAMP_PATTERN.test(preTrimEndStr.trim())) {
          return NextResponse.json(
            { error: "Ön kesim bitiş zaman formatı geçersiz (örn: 01:45 veya 11:15)." },
            { status: 400 }
          );
        }

        const tempId = Date.now() + Math.random().toString(36).slice(2);
        const inputPath = path.join(os.tmpdir(), `input_${tempId}.tmp`);
        const outputPath = path.join(os.tmpdir(), `output_${tempId}.mp3`);

        try {
          const buffer = Buffer.from(await customAudio.arrayBuffer());
          await fs.writeFile(inputPath, buffer);

          const ffmpegArgs = ["-y", "-i", inputPath];
          if (preTrimStartStr) ffmpegArgs.push("-ss", preTrimStartStr.trim());
          if (preTrimEndStr) ffmpegArgs.push("-to", preTrimEndStr.trim());
          ffmpegArgs.push("-vn", "-c:a", "libmp3lame", "-q:a", "2", outputPath);

          console.log("[Audio-Prep] Running ffmpeg:", ffmpegArgs.join(" "));
          await execFileAsync("ffmpeg", ffmpegArgs);

          const trimmedBuffer = await fs.readFile(outputPath);
          finalAudioBlob = new Blob([trimmedBuffer], { type: "audio/mpeg" });
          finalAudioName = customAudio.name.replace(/\.[^/.]+$/, "") + ".mp3";
          console.log("[Audio-Prep] Success. Original size:", customAudio.size, "Output size:", finalAudioBlob.size);
        } catch (err: any) {
          console.error("[Audio-Prep] FFmpeg error:", err);
          const stderr = (err?.stderr || err?.message || "").toString();
          let userError = "Ses hazırlama işlemi başarısız oldu.";
          if (
            stderr.includes("does not contain any stream") ||
            stderr.includes("matches no streams") ||
            stderr.includes("Output file #0 does not contain any stream")
          ) {
            userError = "Yüklenen video dosyasında ses kaydı (audio track) bulunamadı. Lütfen ses içeren bir dosya veya doğrudan MP3/M4A/WAV ses dosyası yükleyin.";
          } else if (
            stderr.includes("Invalid duration") ||
            stderr.includes("time") ||
            stderr.includes("position") ||
            stderr.includes("Invalid argument")
          ) {
            userError = "Ön kesim zaman formatı geçersiz. Lütfen saat:dakika formatını kontrol edin (örn: 01:45 veya 11:15).";
          } else {
            userError = `Ses işlenirken hata oluştu: ${stderr.slice(0, 150)}`;
          }
          return NextResponse.json({ error: userError }, { status: 400 });
        } finally {
          try { if (fsSync.existsSync(inputPath)) await fs.rm(inputPath); } catch {}
          try { if (fsSync.existsSync(outputPath)) await fs.rm(outputPath); } catch {}
        }
      }

        backendFormData.append("audio_file", finalAudioBlob, finalAudioName);
      }

      const extractRes = await axios.post(`${baseUrl}/api/extraction/custom`, backendFormData, {
        timeout: 1800000, // 30 minutes timeout for heavy Whisper processing
        validateStatus: () => true, // Don't throw on non-200
      });

      if (extractRes.status === 200) {
        const extractionData = extractRes.data;
        if (extractionData.success) {
          if (extractionData.mp3_filename) {
            const mp3Url = `${baseUrl}/api/extraction/download/${extractionData.mp3_filename}`;
            const mp3RelPath = `renders/temp_audio/${extractionData.mp3_filename}`;
            localMp3Path = await downloadAudioToPublic(mp3Url, mp3RelPath);
            globalAudioPath = `/api/serve-audio?file=${mp3RelPath}&t=${Date.now()}`;
          }
          const jsonUrl = `${baseUrl}/api/extraction/download/${extractionData.json_filename}`;
          const jsonRes = await axios.get(jsonUrl, { timeout: 30000, validateStatus: () => true });
          if (jsonRes.status === 200) {
            wordTimingsData = jsonRes.data;
          }
        }
      } else {
        const errorDetail = extractRes.data?.detail || "Özel ses hizalaması başarısız oldu (Ayetler seste bulunamadı veya süre uyuşmadı).";
        return NextResponse.json({ error: errorDetail }, { status: 400 });
      }
    } else {
      const extractRes = await axios.post(`${baseUrl}/api/extraction/`, {
        surah: surahId,
        start: startVerse,
        end: endVerse,
        reciter: shortReciterKey,
        pad_seconds: padSeconds
      }, {
        timeout: 900000, // 15 minutes
        validateStatus: () => true
      });

      if (extractRes.status === 200) {
        const extractionData = extractRes.data;
        if (extractionData.success) {
          const mp3Url = `${baseUrl}/api/extraction/download/${extractionData.mp3_filename}`;
          const mp3RelPath = `renders/temp_audio/${extractionData.mp3_filename}`;
          localMp3Path = await downloadAudioToPublic(mp3Url, mp3RelPath);
          globalAudioPath = `/api/serve-audio?file=${mp3RelPath}&t=${Date.now()}`;

          const jsonUrl = `${baseUrl}/api/extraction/download/${extractionData.json_filename}`;
          const jsonRes = await axios.get(jsonUrl, { timeout: 30000, validateStatus: () => true });
          if (jsonRes.status === 200) {
            wordTimingsData = jsonRes.data;
          }
        }
      } else {
        console.error("Backend extraction failed:", extractRes.status, extractRes.statusText);
        return NextResponse.json({ error: `فشل تجهيز الصوت: الخادم استغرق وقتاً طويلاً أو حدث خطأ. حاول مجدداً. (${extractRes.status})` }, { status: 400 });
      }
    }

    if (!globalAudioPath || !wordTimingsData) {
      return NextResponse.json({ error: "Extraction failed" }, { status: 500 });
    }

    return NextResponse.json({
      success: true,
      audioUrl: globalAudioPath,
      localAudioPath: localMp3Path,
      wordTimingsData,
      padSeconds
    });

  } catch (error: any) {
    console.error("[Prepare Audio] Error:", error);
    return NextResponse.json({ error: error.message }, { status: 500 });
  }
}
