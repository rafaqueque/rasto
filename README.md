# Rasto

[![CI](https://github.com/rafaqueque/rasto/actions/workflows/ci.yml/badge.svg)](https://github.com/rafaqueque/rasto/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Search Portuguese genealogy transcripts for names that changed spelling or were misread by OCR.**

Rasto means “trail” in Portuguese. It started as a small script for a real search need and was ported to [Blood](https://github.com/anomalyco/blood) to see how the language handles a practical tool.

- Folds accents, historical spellings and repeated letters.
- Matches names split across lines and consecutive structured pages.
- Searches plain text, structured JSON pages, or scans through an optional local OCR step.
- Runs offline; your documents and reports stay on your machine.

## Install

### Prebuilt binary

Download the archive for your platform from [Releases](https://github.com/rafaqueque/rasto/releases), extract it, and put `rasto` on your `PATH`:

```sh
tar -xzf rasto-v0.1.1-*.tar.gz
cd rasto-v0.1.1-*/
./rasto --help
```

The archive also includes the optional OCR scripts and examples.

### Build from source

Rasto is written in Blood and pins version 0.0.24 in `package.blood`. Blood needs Clang 16+ and supports macOS 15+ on Apple Silicon, Linux x86-64/arm64, and experimental Windows 10/11 x86-64.

```sh
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/dde82c4e636376f0f1210494b7983d23983888a7/tools/install/install.sh -o install.sh
echo "274a4dcb8b763c0f565110f77aa764f26b1d46dd071cbed569ecf195ede8adb3  install.sh" | shasum -a 256 -c -
sh install.sh --version 0.0.24
export PATH="$HOME/.blood/bin:$PATH"

git clone https://github.com/rafaqueque/rasto.git
cd rasto
blood check && blood test && blood build --release
./rasto --help
```

On Linux, use `sha256sum -c -` instead of `shasum -a 256 -c -`. Blood downloads the pinned compiler when missing; set `BLOOD_TOOLCHAIN_AUTO=1` in CI or agent environments. For older CPUs, build with `BLOOD_CPU=generic blood build --release`.

Prebuilt archives cover macOS arm64 and Linux x86-64. On macOS Intel, Linux arm64 or experimental Windows x86-64, build from source with Blood; on Windows, use a Clang toolchain in a developer shell.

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

./rasto find Joam examples/spellings.txt
./rasto pages examples/chain Albuquerque
./rasto pages examples/damaged Teresa
```

The synthetic sample spells Teresa as `Thereza` and splits Albuquerque across two lines. The first two `find` searches print `Match`; the third prints `No match`. Both outcomes exit successfully. `examples/pages` shows a name split across consecutive structured pages. `examples/spellings.txt` covers historical spellings, `examples/chain` follows a name through three thin pages, and `examples/damaged` exercises blank lines and empty columns.

## Commands

| Command | Purpose |
|---|---|
| `rasto find NAME FILE.txt [--details]` | Search one UTF-8 text file. |
| `rasto batch DIRECTORY NAME [NAME ...]` | Search all `.txt` files under a directory. |
| `rasto pages DIRECTORY NAME [NAME ...]` | Search structured JSON pages under a directory. |
| `rasto --help` | Show usage. |
| `rasto --version` | Show the version. |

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

| Label | Meaning |
|---|---|
| **Token match** | Words agree after ignoring case, accents and punctuation between words. |
| **Spelling variant** | Historical spelling rules or joining words made the strings identical. |
| **Possible match** | Similarity percentage from edit distance after spelling normalization. It measures text similarity, not whether the OCR read the handwriting correctly. |

Rasto prefers a token match over a spelling variant, then the highest similarity; ties use the first candidate. Line numbers start at one. Displayed words keep their spelling and accents, with punctuation and line breaks replaced by spaces. Treat matches as leads: adjacent words can join across unrelated entries, unsupported letters can break a name, and plain text cannot distinguish margin notes from body text. Verify important findings against the scan.

## Search

### Text collections

```sh
mkdir -p private
./rasto batch transcripts Teresa Albuquerque "Ana Rita" > private/results.tsv
```

`batch` searches regular UTF-8 `.txt` files recursively, skipping symlinks, in sorted order. Output is one tab-separated line per matching file and query: path, query and strongest match with line numbers. The transcript count goes to standard error. Check the exit status before relying on a redirected report. Each file is independent, so a name split across two files will be missed.

### Structured pages

```sh
mkdir -p private
./rasto pages transcripts Albuquerque "Ana Rita" > private/pages.tsv
```

This mode reads `.json` files under a directory; each file must have a `columns` array of arrays of line objects with a `text` string. Output has four tab-separated fields: page path, query, column type and number, and the strongest match in that column. The column with the most text is treated as the body; other columns are searched separately as margins. This heuristic can mislabel two-page spreads.

For consecutive pages in the same folder and book, body searches include the first two lines of the next body column. When an intermediate page's body has at most two lines, the chain continues onto the following page, up to four pages deep. A split name is attributed to the starting page and lists each path and line number it spans. Filenames must share a prefix ending in `m` or `p` followed by a page number, optionally with a numeric archive suffix, such as `book_m9_210.json` and `book_m10_304.json`. Gaps break the sequence; unnumbered files are searched independently. A malformed page stops the search and may leave a partial report.

### Scans

The optional Bun command uses a local OCR reader that accepts `read -o OUTPUT_DIR IMAGE...` and writes a `.txt` transcript for each image. Install the reader and its model separately. It also needs Python with Pillow and NumPy. `scan.ts` runs the `python3` found beside the reader executable, so install the dependencies into that environment:

```sh
/path/to/reader-dir/python3 -m pip install -r requirements-ocr.txt
```

Set `RASTO_READER` to the reader executable path. Build Rasto first, or set `RASTO` to its path.

```sh
RASTO_READER=/path/to/reader bun scan.ts private/page.jpg "Teresa" "Albuquerque" "001122"
```

By default this runs OCR once per image, searches every query with the Rasto binary, and removes temporary transcripts on completion. It accepts JPEG, PNG, TIFF and WebP files. Use the original scan when possible; a reduced preview can lose enough detail to hide entire names. A negative result only means the transcription lacked a match.

Options:

- `--denoise` applies a 3×3 median filter that can also erase fine strokes.
- `--rotate 90|180|270` turns the scan clockwise before cropping.
- `--crop L,T,R,B` isolates a column in pixels from the top left after orientation correction; right and bottom are exclusive.
- `--crop auto` looks for a consistent vertical divider in a ruled register, allowing a slight tilt, and keeps the full frame if none is clear.
- `--retry` sends a second copy enlarged 2× with Lanczos resampling after crop and denoise, and shows a `2×` line when the result or line number differs.

Readers that write a nested folder per image or flat `<stem>.txt` files are both accepted. Filtering happens before cropping. The crop can omit margin notes, headings or letters touching a tilted rule; search the original too when those matter. Preparation uses Pillow from the reader’s Python environment, writes a temporary PNG and leaves the source untouched. Run the synthetic tests with that environment’s `python3 -B -m unittest test_prepare`.

## Performance

Benchmarked on:

- **Machine**: Mac mini (Mac14,12), Apple M2 Pro, 10 cores (6 performance, 4 efficiency), 16 GB RAM
- **OS**: macOS 27.4
- **Compiler**: Blood 0.0.24, `blood build --release`
- **Archive**: 24,155 structured JSON pages, about 405 MB, local read-only copy with warm page cache
- **Method**: wall-clock time, median of 5 runs, output written to `/dev/null`

| Queries | Time |
|---:|---:|
| 3 names | 0.49 s |
| 23 names | 0.57 s |

The 3-name run searched `Teresa`, `Albuquerque` and `Ana Rita`. The 23-name run added `Jose`, `Maria`, `Antonio`, `Manuel`, `Joao`, `Pedro`, `Francisco`, `Carlos`, `Miguel`, `Luisa`, `Isabel`, `Beatriz`, `Catarina`, `Marta`, `Ines`, `Sofia`, `Vitoria`, `Helena` and `Margarida`.

`pages` reads each file once and searches all names in parallel across files. Page decoding reads only the column text fields and skips boxes and baselines. The matcher folds token spans incrementally, filters candidates with a character-set lower bound, and uses banded edit distance and a bit-parallel path for short words.

## Progress

- Started as a single-file name search.
- Added structured page search, cross-page continuations, column detection and optional OCR preparation.
- Replaced the first matcher with banded and bit-parallel edit distance and parallel file scanning.
- Cut page decoding and matching work with a byte-level JSON scanner, SIMD container skipping, streaming folds, exact-match fast paths, character-set prefiltering and bitset query filtering.
- 21 Blood tests and 6 Python tests cover matching, page sequencing, multi-page continuation, malformed input and image preparation.

## What’s next

Ideas, not commitments:

- Follow names across files in plain-text collections.
- More damaged-page fixtures and reader-specific scan preparation.
- Packaging and install notes for more platforms.

## Privacy

Keep personal scans, transcriptions and reports out of Git. The repository ignores `private/`, `.tools/`, model weights and build outputs. Tests and examples are synthetic; use invented names and pages when contributing.

## Development

```sh
blood check
blood test
blood build --release
python3 -B -m unittest test_prepare
```

`blood test` covers matching, spelling rules, identifiers, page sequencing, malformed pages, parallel ordering and CLI help/version; the Python tests cover image preparation. CI rejects tracked private or generated files, runs both test suites, builds the binary, smoke-tests the examples and checks `scan.ts` with Bun.

Project layout:

- `main.blood` — normalization, matching, `find`, `batch`, CLI.
- `pages.blood` — structured JSON page search, column handling and cross-page continuation.
- `scan.ts` — optional Bun wrapper for local OCR.
- `prepare.py` — optional image crop, denoise and enlargement.
- `examples/` — synthetic text and page fixtures.

## License

MIT © Rafael Albuquerque. See [LICENSE](LICENSE).
