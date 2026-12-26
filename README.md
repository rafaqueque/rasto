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
