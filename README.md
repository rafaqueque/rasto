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

## Scope

The prototype reads one UTF-8 text file into memory. It folds common Portuguese accents, historical spellings and repeated letters, then compares groups of words using normalized Levenshtein similarity at an 80% threshold. It allows up to two extra tokens for broken words. Treat matches as leads for manual review. Adjacent words can join across unrelated entries, and unsupported letters can break a name.

Next steps are to report matching text and line numbers, rank overlapping hits, then support structured OCR pages with separate margins and consecutive page boundaries. OCR itself runs separately.

Use invented examples in tests. Keep private documents under the ignored `private/` directory or outside this repository.

## Search a scan

The optional Bun command uses a local `assento read` installation with Kraken and Fête. Install the reader and its model separately. Set `ASSENTO` to the executable path or put `assento` on PATH. Build Rasto first.

```sh
ASSENTO=/path/to/assento bun scan.ts private/page.jpg "Teresa" "Albuquerque" "001122"
```

This runs OCR once per image, searches every query with the Blood binary, and removes temporary transcripts on completion. It accepts JPEG, PNG, TIFF and WebP files. Use the original scan when possible. A reduced preview can lose enough detail to hide entire names. A negative result only means the transcription lacked a match.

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
