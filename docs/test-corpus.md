# Test corpus

All validation uses a generated, benign corpus; no real or restricted evidence is used or committed. Provenance fields (source, licence, size, schema, labels, time zone, limitations) are in [data/README.md](../data/README.md). The NIST CFReDS record there is a marked placeholder.

## Generator

```
python scripts/generate_corpus.py --seed 1 --count 30 --out corpus
```

| Option | Default | Meaning |
|---|---|---|
| `--seed` | 1 | Random seed. The same seed and count give the same bytes on the same Python version. |
| `--count` | 30 | Number of files, 20 to 50. |
| `--out` | `corpus` | Output directory (git-ignored). |

The script also writes `corpus_manifest.json` with `seed` and, per file, name, size and SHA-256.

File names are `s<seed>_<index>_<kind>.<ext>`. Kinds cycle through six types: `doc.txt` (text), `log.log` (log lines), `data.csv`, `image.png` (random pixels), `bundle.zip`, `blob.bin` (random bytes). The target size of file `i` cycles through 7 B, 1,024 B, 4,096 B, 65,536 B, 300,000 B, 1,048,576 B, 1,048,577 B, 4,000,000 B and 16,000,000 B; every file whose index is a multiple of 7 instead takes one of 2,048 B, 500,000 B or 2,500,000 B chosen by the seeded generator. PNG, ZIP and CSV files only approximate their target (a PNG is a square image, a ZIP holds two members of at most 200,000 B each), which is why some sizes differ from the cycle. The 1 MiB and 1 MiB + 1 B files exercise the chunk boundary of the 1 MiB streaming hash.

## Corpus used for validation (seed 1, 30 files, 59,112,826 bytes)

| File | Bytes | File | Bytes | File | Bytes |
|---|---:|---|---:|---|---:|
| s1_00_doc.txt | 2,048 | s1_10_bundle.zip | 1,508 | s1_20_data.csv | 4,096 |
| s1_01_log.log | 1,024 | s1_11_blob.bin | 4,096 | s1_21_image.png | 270,448 |
| s1_02_data.csv | 4,096 | s1_12_doc.txt | 65,536 | s1_22_bundle.zip | 231,250 |
| s1_03_image.png | 65,057 | s1_13_log.log | 300,000 | s1_23_blob.bin | 1,048,576 |
| s1_04_bundle.zip | 231,187 | s1_14_data.csv | 500,000 | s1_24_doc.txt | 1,048,577 |
| s1_05_blob.bin | 1,048,576 | s1_15_image.png | 270,448 | s1_25_log.log | 4,000,000 |
| s1_06_doc.txt | 1,048,577 | s1_16_bundle.zip | 231,175 | s1_26_data.csv | 16,000,000 |
| s1_07_log.log | 500,000 | s1_17_blob.bin | 16,000,000 | s1_27_image.png | 120 |
| s1_08_data.csv | 16,000,000 | s1_18_doc.txt | 7 | s1_28_bundle.zip | 231,184 |
| s1_09_image.png | 120 | s1_19_log.log | 1,024 | s1_29_blob.bin | 4,096 |

The held-out second corpus uses seed 2 with the same generator (30 files, 60,844,482 bytes). It was used without tuning. The table above lists the output of the generator run with Python 3.11.9; the corpus itself is not stored in the repository.

## Smaller sets

| Set | How | Used by |
|---|---|---|
| Demo (20 files, seed 1, 36,274,479 bytes) | `generate_corpus.py --seed 1 --count 20 --out corpus` | [HOW_TO_RUN.md](HOW_TO_RUN.md) |
| Sample (6 files, seed 7) | `scripts/make_sample.py` | `samples/`, see [sample-forensic-report.md](sample-forensic-report.md) |
| Test fixtures | Small byte strings written by the tests and `tests/conftest.py` | `pytest` |

## Ground truth

Files carry no labels. Ground truth is the scenario applied, recorded in [tamper-test-results.md](tamper-test-results.md) and `results/tamper_results.csv`.
