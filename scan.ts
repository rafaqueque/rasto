// Run local handwriting recognition once for all queries on a single image.
import { mkdtemp, realpath, rm, stat } from "node:fs/promises";
import { tmpdir } from "node:os";
import { basename, dirname, extname, join } from "node:path";

const [input, ...names] = Bun.argv.slice(2);
if (!input || !names.length || names.some(name => !name.trim())) {
  console.error("Usage: bun scan.ts IMAGE QUERY [QUERY ...]");
  process.exit(2);
}
const image = await realpath(input);
const ext = extname(image);
if (!(await stat(image)).isFile() || !/^\.(jpe?g|png|tiff?|webp)$/i.test(ext)) {
  throw new Error("Expected a single JPEG, PNG, TIFF or WebP image.");
}
const reader = Bun.which(process.env.ASSENTO || "assento");
const rasto = join(import.meta.dir, "rasto");
if (!reader || !Bun.which(rasto)) {
  throw new Error("Build Rasto and set ASSENTO to the local reader executable.");
}
const out = await mkdtemp(join(tmpdir(), "rasto-"));
try {
  const ocr = Bun.spawn([reader, "read", "-o", out, image], {
    stdout: "inherit", stderr: "inherit",
  });
  if (await ocr.exited !== 0) throw new Error("Image transcription failed.");
  const text = join(out, basename(dirname(image)), basename(image, ext) + ".txt");
  if (!(await Bun.file(text).text()).trim()) throw new Error("No handwriting recognized.");
  for (const name of names) {
    const result = Bun.spawnSync([rasto, "find", name, text], { stderr: "inherit" });
    if (!result.success) throw new Error("Search failed.");
    console.log(name, result.stdout.toString().trim());
  }
} finally {
  await rm(out, { recursive: true, force: true });
}
