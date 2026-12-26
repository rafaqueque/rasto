// Run local handwriting recognition once for all queries on a single image.
import { mkdtemp, realpath, rm, stat } from "node:fs/promises";
import { tmpdir } from "node:os";
import { basename, dirname, extname, join } from "node:path";
import { parseArgs } from "node:util";

const { values, positionals: [input, ...names] } = parseArgs({
  args: Bun.argv.slice(2),
  options: { denoise: { type: "boolean" }, crop: { type: "string" } },
  allowPositionals: true,
});
if (!input || !names.length || names.some(name => !name.trim())) {
  console.error("Usage: bun scan.ts [--denoise] [--crop auto|L,T,R,B] IMAGE QUERY [QUERY ...]");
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
  let scan = image;
  if (values.denoise || values.crop !== undefined) {
    scan = join(out, "prepared.png");
    const python = join(dirname(reader), "python3");
    const prep = Bun.spawn([
      python, "-I", join(import.meta.dir, "prepare.py"), image, scan,
      ...(values.denoise ? ["--denoise"] : []),
      ...(values.crop !== undefined ? ["--crop", values.crop] : []),
    ], { stderr: "inherit" });
    if (await prep.exited !== 0) throw new Error("Scan preparation failed.");
  }
  const ocr = Bun.spawn([reader, "read", "-o", out, scan], {
    stdout: "inherit", stderr: "inherit",
  });
  if (await ocr.exited !== 0) throw new Error("Image transcription failed.");
  const text = join(out, basename(dirname(scan)), basename(scan, extname(scan)) + ".txt");
  if (!(await Bun.file(text).text()).trim()) throw new Error("No handwriting recognized.");
  for (const name of names) {
    const result = Bun.spawnSync([rasto, "find", name, text, "--details"], { stderr: "inherit" });
    if (!result.success) throw new Error("Search failed.");
    console.log(name, result.stdout.toString().trim());
  }
} catch (error) {
  console.error(error instanceof Error ? error.message : String(error));
  process.exitCode = 1;
} finally {
  await rm(out, { recursive: true, force: true });
}
