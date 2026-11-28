# Data README

## 1. Self-generated benign corpus (used for all validation)

| Field | Value |
|---|---|
| Source | Generated locally by `scripts/generate_corpus.py`; no external source |
| Dataset / release | Seeded generator, B1 v0.1.0; validation uses seed 1 (baseline) and seed 2 (held-out second capture) |
| Access date | Generated at each run; not stored in the repository |
| Licence | Not applicable (random or synthetic text); the generator is MIT |
| Size | 30 files per run, 7 bytes to about 16 MB, about 60 MB per run (`total_bytes` in `results/metrics.json`) |
| SHA-256 | Each run writes `corpus_manifest.json` (name, size, SHA-256 per file) next to the corpus; deterministic for a given seed and count on the same Python version |
| Schema | Plain files; types: text documents (`.txt`), logs (`.log`), CSV (`.csv`), PNG images with random pixels (`.png`), ZIP archives (`.zip`), random binary (`.bin`) |
| Labels | None. Ground truth is the tamper scenario applied, kept separately in `results/tamper_results.csv`; the files never contain labels |
| Time zone | UTC for all recorded timestamps; evidence `timezone` defaults to `UTC` |
| Limitations | Synthetic and benign; sizes and types are limited; random bytes do not model real forensic images |

Generate it: `python scripts\generate_corpus.py --seed 1 --count 30 --out corpus` (count must be 20 to 50). The `corpus/` directory is git-ignored; nothing in it is committed.

Size classes used (cycled): 7 B, 1 KiB, 4 KiB, 64 KiB, 300 KB, 1 MiB, 1 MiB + 1 B, 4 MB, 16 MB, with every seventh file (index 0, 7, 14, ...) using 2 KiB, 500 KB or 2.5 MB chosen by the seeded generator. Full listing: [docs/test-corpus.md](../docs/test-corpus.md). The 1 MiB and 1 MiB + 1 byte files exercise chunk boundaries.

## 2. NIST CFReDS data set

**PLACEHOLDER. No NIST CFReDS data was downloaded or used in this version.** Attempt on 2026-11-28 (machine clock): the portal root answered HTTP 200 but is a JavaScript page with no readable per-data-set terms, and www.cfreds.nist.gov pages returned HTTP 525. The portal JSON list (271 entries) was readable. The smallest plausible candidate, "Rhino Hunt" (cfreds-archive.nist.gov/dfrws/DFRWS2005-RODEO.zip, 3,614,418 bytes, originally a DFRWS 2005 challenge), has no licence statement in its record. NIST says works of its employees are generally not copyrighted in the US, but that does not settle third-party authorship, so nothing was downloaded. The PDF asks for one documented CFReDS image or file set; choosing one and reviewing its licence requires the user. To complete this section, pick the smallest suitable set from https://cfreds.nist.gov/ and fill in:

| Field | Value |
|---|---|
| Source URL | TODO |
| Dataset / release | TODO |
| Access date | TODO |
| Licence / terms | TODO |
| Size | TODO |
| SHA-256 | TODO (compute with `Get-FileHash -Algorithm SHA256 <file>`) |
| Schema, labels, time zone, limitations | TODO |

Do not commit the downloaded data; keep it outside the repository and register it with `b1 register`.

## 3. Rules followed

Originals stay unchanged (registration copies, never edits the source); labels are kept apart from the data; no restricted data, secrets or raw evidence are committed (`.gitignore` excludes `corpus/`, `workspace/`, `keys/`, `*.db`, `*.pem` except the demo public key).

## 4. Committed samples (`samples/`)

Built by `scripts/make_sample.py` from six small corpus files (seed 7) in case `DEMO-001`: `demo_case.manifest.json` (signed), `demo_public_key.pem` (key id `93a62d0c88a644b5`), and `demo_report.csv/json/pdf`. The signing key was a throwaway and its private half was discarded, so these files can be verified (`tests/test_samples.py`) but not re-signed.
