import { NextRequest, NextResponse } from "next/server";
import fs from "fs";
import path from "path";

const PUBLIC_DIR = path.resolve(process.cwd(), "public");

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url);
  const file = searchParams.get("file");

  if (!file) {
    return NextResponse.json({ error: "No file provided" }, { status: 400 });
  }

  // Strictly restrict reads to the public directory
  const normalizedRel = file.replace(/^[/\\]+/, "");
  const absolutePath = path.resolve(PUBLIC_DIR, normalizedRel);
  if (!absolutePath.startsWith(PUBLIC_DIR + path.sep)) {
    return NextResponse.json({ error: "Invalid file path" }, { status: 400 });
  }

  try {
    if (!fs.existsSync(absolutePath)) {
      return NextResponse.json({ error: "File not found" }, { status: 404 });
    }

    const stat = fs.statSync(absolutePath);
    if (!stat.isFile()) {
      return NextResponse.json({ error: "File not found" }, { status: 404 });
    }
    const total = stat.size;

    const ext = path.extname(absolutePath).toLowerCase();
    let contentType = "application/octet-stream";
    if (ext === ".mp3") contentType = "audio/mpeg";
    else if (ext === ".wav") contentType = "audio/wav";
    else if (ext === ".png") contentType = "image/png";
    else if (ext === ".jpg" || ext === ".jpeg") contentType = "image/jpeg";
    else if (ext === ".webp") contentType = "image/webp";
    else if (ext === ".mp4") contentType = "video/mp4";
    else if (ext === ".webm") contentType = "video/webm";
    else if (ext === ".mov") contentType = "video/quicktime";
    else if (ext === ".m4v") contentType = "video/x-m4v";
    else if (ext === ".mkv") contentType = "video/x-matroska";

    const range = request.headers.get("range");

    if (range && total > 0) {
      const match = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
      if (!match) {
        return new NextResponse(null, {
          status: 416,
          headers: { "Content-Range": `bytes */${total}` },
        });
      }

      const start = match[1] ? parseInt(match[1], 10) : 0;
      const requestedEnd = match[2] ? parseInt(match[2], 10) : total - 1;
      const end = Math.min(requestedEnd, total - 1);

      if (Number.isNaN(start) || Number.isNaN(end) || start < 0 || start >= total || end < start) {
        return new NextResponse(null, {
          status: 416,
          headers: { "Content-Range": `bytes */${total}` },
        });
      }

      const chunksize = end - start + 1;
      const chunk = Buffer.alloc(chunksize);
      const fd = fs.openSync(absolutePath, "r");
      try {
        fs.readSync(fd, chunk, 0, chunksize, start);
      } finally {
        fs.closeSync(fd);
      }

      return new NextResponse(chunk, {
        status: 206,
        headers: {
          "Content-Range": `bytes ${start}-${end}/${total}`,
          "Accept-Ranges": "bytes",
          "Content-Length": chunksize.toString(),
          "Content-Type": contentType,
          "Cache-Control": "no-store, max-age=0",
        },
      });
    } else {
      const buffer = fs.readFileSync(absolutePath);
      return new NextResponse(buffer, {
        status: 200,
        headers: {
          "Content-Length": total.toString(),
          "Accept-Ranges": "bytes",
          "Content-Type": contentType,
          "Cache-Control": "no-store, max-age=0",
        },
      });
    }
  } catch (error) {
    console.error("Error serving audio:", error);
    return NextResponse.json({ error: "Internal server error" }, { status: 500 });
  }
}
