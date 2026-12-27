// Run local handwriting recognition once for all queries on a single image.
import { mkdtemp, realpath, rm, stat } from "node:fs/promises";
import { tmpdir } from "node:os";
import { basename, dirname, extname, join } from "node:path";
import { parseArgs } from "node:util";

const { values, positionals: [input, ...names] } = parseArgs({
  args: Bun.argv.slice(2),
  options: { retry: { type: "boolean" }, denoise: { type: "boolean" }, crop: { type: "string" } },
  allowPositionals: true,
});
if (!input || !names.length || names.some(name => !name.trim())) {
  console.error("Usage: bun scan.ts [--retry] [--denoise] [--crop auto|L,T,R,B] IMAGE QUERY [QUERY ...]");
  process.exit(2);
}
const image = await realpath(input);
const ext = extname(image);
if (!(await stat(image)).isFile() || !/^\.(jpe?g|png|tiff?|webp)$/i.test(ext)) {
  throw new Error("Expected a single JPEG, PNG, TIFF or WebP image.");
}
const reader = process.env.RASTO_READER ? Bun.which(process.env.RASTO_READER) : undefined;
const local = join(import.meta.dir, "rasto");
const rasto = process.env.RASTO || (Bun.which(local) ? local : Bun.which("rasto"));
if (!reader || !rasto) {
  throw new Error("Set RASTO_READER to the local OCR reader executable and install rasto (or set RASTO).");
}
const out = await mkdtemp(join(tmpdir(), "rasto-"));
try {
  let scan = image;
  const retry = join(out, "enlarged.png");
  if (values.retry || values.denoise || values.crop !== undefined) {
    scan = join(out, "prepared.png");
    const python = join(dirname(reader), "python3");
    const prep = Bun.spawn([
      python, "-I", join(import.meta.dir, "prepare.py"), image, scan,
      ...(values.retry ? ["--retry", retry] : []),
      ...(values.denoise ? ["--denoise"] : []),
      ...(values.crop !== undefined ? ["--crop", values.crop] : []),
    ], { stderr: "inherit" });
    if (await prep.exited !== 0) throw new Error("Scan preparation failed.");
  }
  const scans = values.retry ? [scan, retry] : [scan];
  const ocr = Bun.spawn([reader, "read", "-o", out, ...scans], {
    stdout: "inherit", stderr: "inherit",
  });
  if (await ocr.exited !== 0) throw new Error("Image transcription failed.");
  const transcripts = scans.map(path =>
    join(out, basename(dirname(path)), basename(path, extname(path)) + ".txt")
  );
  const readings = await Promise.all(transcripts.map(path => Bun.file(path).text()));
  if (readings.every(text => !text.trim())) throw new Error("No handwriting recognized.");
  for (const name of names) {
    const results = transcripts.map((text, i) => {
      if (!readings[i].trim()) return "No handwriting recognized";
      const result = Bun.spawnSync([rasto, "find", name, text, "--details"], { stderr: "inherit" });
      if (!result.success) throw new Error("Search failed.");
      return result.stdout.toString().trim();
    });
    console.log(name, results[0]);
    if (values.retry && results[1] !== results[0]) console.log("  2×", results[1]);
  }
} catch (error) {
  console.error(error instanceof Error ? error.message : String(error));
  process.exitCode = 1;
} finally {
  await rm(out, { recursive: true, force: true });
}
