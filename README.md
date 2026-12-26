# Rasto

Search Portuguese transcriptions for names that changed spelling or were misread by OCR. Rasto means “trail” in Portuguese.

## Try it

With [Blood](https://github.com/anomalyco/blood) 0.0.24 on your PATH, run these commands from the repository root.

```sh
blood check
blood test
blood build
./rasto find Teresa examples/sample.txt
./rasto find Albuquerque examples/sample.txt
./rasto find Carvalho examples/sample.txt
```

The synthetic sample spells Teresa as Thereza and splits Albuquerque across two lines. The first two searches print `Match`. The third prints `No match`. Both outcomes exit successfully.

## Search a collection

Build with `blood build --release` for large searches. Give all names to one process so it can read and tokenize each page once.

```sh
./rasto batch examples Teresa Albuquerque "Ana Rita" 001122
./rasto batch private/books Teresa Albuquerque "Ana Rita" > private/results.tsv
```

The command searches regular UTF-8 `.txt` files recursively, skipping symlink entries. It searches files in sorted order before descending into sorted subdirectories. Standard output contains one tab-separated line per matching file and query, with the path, query and strongest match including line numbers. Avoid tabs or newlines in filenames and queries. The transcript count goes to standard error. Check for a successful exit before relying on a redirected report since an unreadable page can interrupt the run.

Each file is independent. A name split across two files will be missed. This command searches existing transcripts and does not run OCR. Keep reports private.

## Scope

Rasto reads one UTF-8 text file at a time. It folds common Portuguese accents, historical spellings and repeated letters, then compares groups of words using normalized Levenshtein similarity at an 80% threshold. It allows up to two extra tokens for broken words. Treat matches as leads for manual review. Adjacent words can join across unrelated entries, and unsupported letters can break a name.

Plain text search cannot distinguish margin notes from body text. Review matches against the original page.

Use invented examples in tests. Keep private documents under the ignored `private/` directory or outside this repository.

## Search a scan

The optional Bun command uses a local `assento read` installation with Kraken and Fête. Install the reader and its model separately. Set `ASSENTO` to the executable path or put `assento` on PATH. Build Rasto first.

```sh
ASSENTO=/path/to/assento bun scan.ts private/page.jpg "Teresa" "Albuquerque" "001122"
```

By default this runs OCR once per image, searches every query with the Blood binary, and removes temporary transcripts on completion. It accepts JPEG, PNG, TIFF and WebP files. Use the original scan when possible. A reduced preview can lose enough detail to hide entire names. A negative result only means the transcription lacked a match.

Any query containing an ASCII digit requires an exact sequence of normalized tokens. Case and accents are ignored, but repeated digits, leading zeros and token boundaries matter. Fuzzy matching applies only to queries without digits.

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

### Review a match

Image searches show the best candidate for each query. To see the same evidence in a saved transcript, run `./rasto find Teresa examples/sample.txt --details`. Omit the flag for the original yes/no output.

- **Token match** means the words agree after ignoring case, accents and punctuation between words.
- **Spelling variant** means historical spelling rules or joining words made the strings identical.
- **Possible match** includes a similarity percentage based on edit distance after spelling normalization. It measures text similarity and says nothing about whether the OCR read the handwriting correctly.

Rasto prefers a token match over a spelling variant, then the highest similarity. Ties use the first candidate encountered. Line numbers start at one in the transcript. The displayed words retain their spelling and accents, with punctuation and line breaks between them replaced by spaces. Verify important findings against the scan.

## Search structured OCR pages

```sh
./rasto pages private/books Albuquerque "Ana Rita" > private/pages.tsv
```

Use a folder of Assento JSON transcripts. This mode reads only `.json` files, including subfolders. Each file must have a `columns` array of arrays of line objects with a `text` string. Keep unrelated JSON elsewhere. A malformed page stops the search and may leave a partial report.

The output has four tab-separated fields — page path, query, column type and number, and the strongest match in that column. Column and line numbers start at one. As in Assento, the column with the most text is treated as the body. Other columns are searched separately as margins. This heuristic can mislabel two-page spreads.

For consecutive pages in the same folder and book, body searches include the first two lines of the next body column. A split name is attributed to the starting page and shows both paths and line numbers. Filenames must share a prefix ending in `m` or `p` followed by a page number, optionally with a numeric archive suffix, such as `book_m9_210.json` and `book_m10_304.json`. Gaps break the sequence. Unnumbered files are searched independently. Check fuzzy candidates against the scans.

### Retry a low-resolution scan

```sh
bun scan.ts --retry private/page.jpg "Teresa" "Albuquerque"
```

This optional mode sends two versions to the same local reader in one invocation. The first uses your usual crop and denoise settings. The second doubles both dimensions with Lanczos resampling after those steps. The first result stays visible. A second line marked `2×` appears when the result or line number differs. Line numbers belong to each version’s own transcript.

Use this for small scans when you cannot get the original. It runs recognition twice and limits the prepared input to four megapixels before enlargement. A second reading can introduce errors as well as recover words. Compare both against the handwriting before accepting a name.
