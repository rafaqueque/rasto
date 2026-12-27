# Rasto

Search Portuguese genealogy transcriptions for names that changed spelling or were misread by OCR. Rasto means “trail” in Portuguese.

- Folds Portuguese accents, historical spellings and repeated letters.
- Matches names split across lines and, for structured pages, across consecutive pages.
- Searches plain-text transcripts, Assento JSON pages, or scans through an optional local OCR step.
- Runs offline; your documents and reports stay on your machine.

## Install

### Prebuilt binary

Download the archive for your platform from [Releases](https://github.com/rafaqueque/rasto/releases), extract it, and put `rasto` on your `PATH`:

```sh
tar -xzf rasto-v0.1.0-*.tar.gz
cd rasto-v0.1.0-*/
./rasto --help
```

The release archive also contains the optional OCR scripts and examples.

### Build from source

Rasto is written in [Blood](https://github.com/anomalyco/blood) and pins version 0.0.24 in `package.blood`. Blood needs Clang 16+ and supports macOS 15+ on Apple Silicon, Linux x86-64/arm64, and experimental Windows 10/11 x86-64.

```sh
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/dde82c4e636376f0f1210494b7983d23983888a7/tools/install/install.sh -o install.sh
echo "274a4dcb8b763c0f565110f77aa764f26b1d46dd071cbed569ecf195ede8adb3  install.sh" | shasum -a 256 -c -
sh install.sh --version 0.0.24
export PATH="$HOME/.blood/bin:$PATH"

git clone https://github.com/rafaqueque/rasto.git
cd rasto
blood check
blood test
blood build --release
./rasto --help
```

On Linux, use `sha256sum -c -` instead of `shasum -a 256 -c -` to verify the installer. Blood downloads the pinned compiler when missing. In CI or agent environments set `BLOOD_TOOLCHAIN_AUTO=1` to allow that without a prompt. For older CPUs, build with `BLOOD_CPU=generic blood build --release`.

## Quick start

```sh
./rasto --version
./rasto --help

./rasto find Teresa examples/sample.txt
./rasto find Albuquerque examples/sample.txt
./rasto find Carvalho examples/sample.txt
./rasto find Teresa examples/sample.txt --details

./rasto batch examples Teresa Albuquerque "Ana Rita" 001122
./rasto pages examples/pages Teresa Albuquerque "Ana Rita"
```

The synthetic sample spells Teresa as `Thereza` and splits Albuquerque across two lines. The first two `find` searches print `Match`; the third prints `No match`. Both outcomes exit successfully. `examples/pages` shows a name split across consecutive structured pages.

## Commands

```
rasto find NAME FILE.txt [--details]
rasto batch DIRECTORY NAME [NAME ...]
rasto pages DIRECTORY NAME [NAME ...]
rasto --help
rasto --version
```

`--details` makes `find` print the matched words and line numbers instead of `Match`. Give all names to one `batch` or `pages` process so each file is read and tokenized once. Exit status is 0 on success, 2 for bad usage, and 1 for an unreadable file or malformed page.

## Matching rules

Rasto normalizes text before comparing words with edit distance:

- Case and accents are ignored, along with punctuation between words.
- Repeated letters collapse (`Anna` → `ana`).
- Historical spellings map to modern forms: `ph` → `f`, `th` → `t`, `rh` → `r`, `ch` → `c`, `x` → `c`, `y` → `i`, `z` → `s`, `ct`/`pt` → `t`, `mn` → `n`, `k` → `c`, `w` → `v`, and `g` → `j` before `e`/`i`.
- Initial `I`/`Y` before a vowel becomes `J` (`Ioão`, `Yose`), and initial `U` before a vowel becomes `V` (`Uaz`).
- Older spellings in `-am` become `-ao` (`Joam`, `Fernam`, `Sebastiam`).

Comparison uses normalized Levenshtein similarity at an **80% threshold**. A single word of eight or more letters uses **77%**, allowing one more edit without letting a long phrase hide errors in a short word. Up to two extra tokens are allowed for broken words.

Queries containing an ASCII digit require an exact sequence of normalized tokens. Case and accents are ignored, but repeated digits, leading zeros and token boundaries matter. Fuzzy matching applies only to queries without digits.

### Match labels

- **Token match** means the words agree after ignoring case, accents and punctuation between words.
- **Spelling variant** means historical spelling rules or joining words made the strings identical.
- **Possible match** includes a similarity percentage based on edit distance after spelling normalization. It measures text similarity and says nothing about whether the OCR read the handwriting correctly.

Rasto prefers a token match over a spelling variant, then the highest similarity. Ties use the first candidate encountered. Line numbers start at one in the transcript. The displayed words retain their spelling and accents, with punctuation and line breaks between them replaced by spaces. Verify important findings against the scan.

Treat matches as leads for manual review. Adjacent words can join across unrelated entries, and unsupported letters can break a name. Plain text search cannot distinguish margin notes from body text.

## Search a collection

```sh
mkdir -p private
./rasto batch transcripts Teresa Albuquerque "Ana Rita" > private/results.tsv
```

`batch` searches regular UTF-8 `.txt` files recursively, skipping symlink entries. It searches files in sorted order before descending into sorted subdirectories. Standard output contains one tab-separated line per matching file and query, with the path, query and strongest match including line numbers. Avoid tabs or newlines in filenames and queries. The transcript count goes to standard error. Check for a successful exit before relying on a redirected report since an unreadable page can interrupt the run.

Each file is independent. A name split across two files will be missed. This command searches existing transcripts and does not run OCR.

## Search structured OCR pages

```sh
mkdir -p private
./rasto pages transcripts Albuquerque "Ana Rita" > private/pages.tsv
```

Use a folder of [Assento](https://github.com/anomalyco/assento) JSON transcripts. This mode reads only `.json` files, including subfolders. Each file must have a `columns` array of arrays of line objects with a `text` string. Keep unrelated JSON elsewhere. A malformed page stops the search and may leave a partial report.

The output has four tab-separated fields — page path, query, column type and number, and the strongest match in that column. Column and line numbers start at one. As in Assento, the column with the most text is treated as the body. Other columns are searched separately as margins. This heuristic can mislabel two-page spreads.

For consecutive pages in the same folder and book, body searches include the first two lines of the next body column. A split name is attributed to the starting page and shows both paths and line numbers. Filenames must share a prefix ending in `m` or `p` followed by a page number, optionally with a numeric archive suffix, such as `book_m9_210.json` and `book_m10_304.json`. Gaps break the sequence. Unnumbered files are searched independently. Check fuzzy candidates against the scans.

## Search a scan

The optional Bun command uses a local `assento read` installation with Kraken and Fête. Install the reader and its model separately. It also needs Python with Pillow and NumPy. `scan.ts` runs the `python3` found beside the `assento` executable, so install the dependencies into that environment:

```sh
/path/to/assento-dir/python3 -m pip install -r requirements-ocr.txt
```

Set `ASSENTO` to the reader executable path or put `assento` on `PATH`. Build Rasto first, or set `RASTO` to its path.

```sh
ASSENTO=/path/to/assento bun scan.ts private/page.jpg "Teresa" "Albuquerque" "001122"
```

By default this runs OCR once per image, searches every query with the Rasto binary, and removes temporary transcripts on completion. It accepts JPEG, PNG, TIFF and WebP files. Use the original scan when possible. A reduced preview can lose enough detail to hide entire names. A negative result only means the transcription lacked a match.

### Noisy or crowded scans

Try the original first. For a noisy scan, `--denoise` applies a 3×3 median filter that can also erase fine strokes. Use `--crop` to isolate a column. Either option works alone. When combined, filtering happens before cropping.

```sh
bun scan.ts --denoise --crop 20,40,520,760 private/page.jpg "Teresa" "001122"
```

Choose the coordinates for your own scan. They are left, top, right and bottom in pixels from the top left after orientation correction. Right and bottom are exclusive. This example requires an image at least 520 pixels wide and 760 high.

Preparation uses Pillow from the Python environment alongside the configured reader. It writes a temporary PNG and leaves the source untouched. Run the synthetic tests with that environment’s `python3 -B -m unittest test_prepare`.

### Detect a ruled text column

```sh
bun scan.ts --crop auto --denoise private/page.jpg "Teresa" "001122"
```

Use `--crop auto` for the main body of a register with a narrow side column. It uses NumPy in the reader environment to look for a consistent vertical divider, allowing a slight tilt. It can skip a heading above a clear gap. If it cannot identify a dominant column, it keeps the full frame. Denoising is independent and optional.

The crop can omit margin notes, headings or letters touching a tilted rule. Search the original too when those matter. Use manual coordinates for unruled pages or equally wide columns.

### Retry a low-resolution scan

```sh
bun scan.ts --retry private/page.jpg "Teresa" "Albuquerque"
```

This optional mode sends two versions to the same local reader in one invocation. The first uses your usual crop and denoise settings. The second doubles both dimensions with Lanczos resampling after those steps. The first result stays visible. A second line marked `2×` appears when the result or line number differs. Line numbers belong to each version’s own transcript.

Use this for small scans when you cannot get the original. It runs recognition twice and limits the prepared input to four megapixels before enlargement. A second reading can introduce errors as well as recover words. Compare both against the handwriting before accepting a name.

## Privacy

Keep personal scans, transcriptions and reports out of Git. The repository ignores `private/`, `.tools/`, model weights and build outputs. Tests and examples are synthetic; use invented names and pages when contributing.

## Development

```sh
blood check
blood test
blood build --release
python3 -B -m unittest test_prepare
```

`blood test` covers matching, spelling rules, numeric identifiers, page sequencing, chunk boundaries, malformed pages, parallel ordering and CLI help/version. The Python tests cover image preparation. GitHub Actions rejects tracked private or generated files, runs the Blood tests, builds the binary, smoke-tests the examples, runs the Python tests and checks `scan.ts` with Bun.

Project layout:

- `main.blood` — normalization, matching, `find`, `batch`, CLI.
- `pages.blood` — Assento JSON page search, column handling and cross-page continuation.
- `scan.ts` — optional Bun wrapper for local OCR.
- `prepare.py` — optional image crop, denoise and enlargement.
- `examples/` — synthetic text and page fixtures.

## License

MIT © Rafael Albuquerque. See [LICENSE](LICENSE).
