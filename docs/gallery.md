# Build your own offline 3D gallery

[Home](../README.md) · [Find the archive](archive.md) · [What the statuses mean](findings.md)

The repository includes English names and fingerprints. Your own files supply the images and print data. You only run the generator when building a gallery. The resulting page works offline without a server or a printer connection.

## 1. Prepare the collection

Download and extract the [repository ZIP](../README.md) and obtain the [documented archive](archive.md) separately, with permission. Extract the outer 7z archive first. Keep the L1 through L44 folders together. Start with a small subset if you prefer. The full gallery takes about 2.65 GiB in addition to the download and extracted files. Allow several GiB of spare space and time for thousands of CPU-intensive conversions.

Use three separate sibling folders. The output folder must not exist yet.

```text
EasyThreed-K10-Resources/   repository, containing README.md
inputs/                    extracted collection
    L1/
    L2/
    ...
K10-gallery/               created by the generator
```

On supported Windows installations the optional archive reader uses the system archive library to read RAR members in memory. ZIP support uses Python. If your system lacks the RAR reader, extract the nested archives separately first using an updated utility. On other platforms extract RARs first. Never run programs from the collection. Keep private data outside the repository.

## 2. Generate on Windows

Install Python 3.11 or newer from a trusted source if needed. Open PowerShell in the folder containing README.md. These commands create an isolated environment alongside the project, install NumPy and Pillow from the configured Python package index and run the local source code. Review the code and dependencies first. The generator itself makes no network requests.

```powershell
py -3 -m venv ../k10-env
../k10-env/Scripts/python.exe -m pip install -r requirements.txt
../k10-env/Scripts/python.exe -I -B tools/gallery.py ../inputs ../K10-gallery --archives
```

Substitute your actual folder names. Quote names containing spaces. On macOS or Linux use `python3` to create the environment and `../k10-env/bin/python` for the next two commands. Omit `--archives` if you already extracted every package. By default two worker processes run. Use `--workers 1` on a low-memory system. Larger machines can increase that number.

## 3. Open and inspect

Open the new **K10-gallery/index.html** in a recent Edge or Chrome browser. Keep the whole directory together. This is different from the public index in the repository. Open only gallery scripts generated from trusted code on your own machine.

- The initial filter is Screened when those rows exist. Search across statuses using an English name, original filename, folder, study ID or hash. Try `Toy guitar` or `Pizza`.
- Click a thumbnail or **View in 3D**. Drag to rotate, use the wheel to zoom, or choose front, top or side. The height slider hides higher paths. The view reconstructs outer walls and skin at approximately 0.2 mm sampling. It omits supports and raft. Small details can be lost.
- **With save button** lists eligible rows. **Hide duplicates** retains one entry per original SHA-256. A shared file may appear under several archive entries. The first matching local filename is displayed for each identical input.
- **Save G-code** saves a screened original. **Save A G-code** and **Save B G-code** save the matching experimental output only. Short suggested names use k, a or b and the study ID. The browser may show a file picker or use its download folder. Select a new destination. Verify the file before any physical use.
- **Review**, **Excluded** and **STL** have no save action. Seven STL entries have no G-code preview. Estimated grams and minutes are shown where recorded. The object uncertainty flag does not measure print safety.

## How to verify coverage

A complete matching snapshot produces 3,264 rows, 3,257 G-code views and 1,076 save buttons. They share 3,120 unique shapes and 991 unique downloadable files. The expected save counts are 484 original entries, 462 A and 130 B. Other snapshots may match fewer files. The catalog matches original hashes only, so renamed files work but edited or re-sliced files will usually be skipped.

The generator reproduces the A/B template using the stored offsets, verifies the source and retained block, then requires the exact recorded result SHA-256. It does not rerun both historical motion parsers. The browser verifies the output bytes again before saving. For a detailed individual check see [the audit guide](tools.md). No A/B print has been confirmed.

If the count is low, inspect the console and any `skipped.txt` file. Check nested packages and line endings. Use a fresh output directory for another run. A partial input produces a partial catalog. Keep `matches.jsonl`, thumbnails, JS bundles, logs and local gallery files private. They can contain filenames, paths or model data.
