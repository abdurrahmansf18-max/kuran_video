import { NextResponse } from "next/server";
import fs from "fs";
import path from "path";

const RENDERS_DIR = path.resolve(process.cwd(), "public", "renders");

export async function GET(
  req: Request,
  { params }: { params: { filename: string } }
) {
  try {
    const filename = path.basename(params.filename);
    const filePath = path.resolve(RENDERS_DIR, filename);

    if (!filePath.startsWith(RENDERS_DIR + path.sep) || !fs.existsSync(filePath)) {
      return NextResponse.json({ error: "Video not found" }, { status: 404 });
    }

    const stat = fs.statSync(filePath);
    if (!stat.isFile()) {
      return NextResponse.json({ error: "Video not found" }, { status: 404 });
    }
    const total = stat.size;

    const range = req.headers.get("range");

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
      const fd = fs.openSync(filePath, "r");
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
          "Content-Type": "video/mp4",
          "Cache-Control": "no-store, max-age=0",
        },
      });
    } else {
      const buffer = fs.readFileSync(filePath);
      return new NextResponse(buffer, {
        status: 200,
        headers: {
          "Content-Type": "video/mp4",
          "Content-Length": total.toString(),
          "Accept-Ranges": "bytes",
          "Cache-Control": "no-store, max-age=0",
        },
      });
    }
  } catch (error) {
    console.error("Error serving video:", error);
    return NextResponse.json({ error: "Video not found" }, { status: 404 });
  }
}
