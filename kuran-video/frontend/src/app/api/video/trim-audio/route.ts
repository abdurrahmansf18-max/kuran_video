import { NextResponse } from "next/server";
import fs from "fs/promises";
import path from "path";
import { execFile } from "child_process";
import { promisify } from "util";

const execFileAsync = promisify(execFile);
const PUBLIC_DIR = path.resolve(process.cwd(), "public");

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  try {
    const body = await req.json();
    const { audioPath, trimStart, trimEnd, wordTimingsData } = body;

    if (!audioPath || typeof audioPath !== "string" || trimStart === undefined || trimEnd === undefined) {
      return NextResponse.json({ error: "Missing required fields" }, { status: 400 });
    }

    const startNum = Number(trimStart);
    const endNum = Number(trimEnd);
    if (!Number.isFinite(startNum) || !Number.isFinite(endNum) || startNum < 0 || endNum <= startNum) {
      return NextResponse.json({ error: "Invalid trim range" }, { status: 400 });
    }

    // Resolve and restrict the audio path strictly within the public directory
    const absoluteAudioPath = path.isAbsolute(audioPath)
      ? path.resolve(audioPath)
      : path.resolve(PUBLIC_DIR, audioPath.replace(/^[/\\]+/, ""));

    if (!absoluteAudioPath.startsWith(PUBLIC_DIR + path.sep)) {
      return NextResponse.json({ error: "Invalid audio path" }, { status: 400 });
    }

    // Verify audio file exists
    try {
      await fs.access(absoluteAudioPath);
    } catch {
      return NextResponse.json({ error: "Audio file not found" }, { status: 404 });
    }

    const uploadsDir = path.join(PUBLIC_DIR, "render-assets", "trimmed-audio");
    await fs.mkdir(uploadsDir, { recursive: true });

    const trimmedFilename = `trimmed-${Date.now()}-${Math.random().toString(36).slice(2)}.mp3`;
    const trimmedAbsolutePath = path.join(uploadsDir, trimmedFilename);

    const duration = endNum - startNum;
    await execFileAsync("ffmpeg", [
      "-y",
      "-i",
      absoluteAudioPath,
      "-ss",
      String(startNum),
      "-t",
      String(duration),
      "-c:a",
      "libmp3lame",
      "-q:a",
      "2",
      trimmedAbsolutePath,
    ]);

    // Shift word timings by trimStart
    let updatedWordTimings = null;
    if (wordTimingsData) {
      updatedWordTimings = JSON.parse(JSON.stringify(wordTimingsData));
      if (updatedWordTimings.verses) {
        const trimStartMs = startNum * 1000;
        for (const ayah in updatedWordTimings.verses) {
          const words = updatedWordTimings.verses[ayah].words || [];
          for (const word of words) {
            word.start = Math.max(0, word.start - trimStartMs);
            word.end = Math.max(0, word.end - trimStartMs);
          }
        }
      }
    }

    const serveUrl = `/api/serve-audio?file=render-assets/trimmed-audio/${trimmedFilename}&t=${Date.now()}`;

    return NextResponse.json({
      success: true,
      audioUrl: serveUrl,
      localAudioPath: trimmedAbsolutePath,
      wordTimingsData: updatedWordTimings,
    });
  } catch (error: any) {
    console.error("[Trim Audio] Error:", error);
    return NextResponse.json({ error: error.message || "Trim failed" }, { status: 500 });
  }
}
