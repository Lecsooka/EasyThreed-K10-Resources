# Offline tools

[Home](../README.md) · [Analysis](findings.md) · [Archive](archive.md)

## Offline catalog

Open [index.html](../catalog/index.html) from the extracted repository with the three neighboring files present. Search by folder, entry number, original SHA-256, topic or an English title such as Pizza. Filter by status, Y150 group and topic together. “Uncertain object” refers to 174 interpretations of the depicted object, independently of printing. Seven STL entries have no G-code path view.

To identify your file, use `Get-FileHash -Algorithm SHA256 -LiteralPath 'Pizza.gcode'` in PowerShell and paste the hash into the search box. Matching duplicate entries share the same bytes. Hashes change with line endings.

## Optional Python tools

Use Python 3.11+ from the repository root. Only the full gallery requires extra packages. Replace `python` with `py -3` on Windows if needed. The examples assume your inputs are in a sibling folder named `inputs`. Use your own filenames. Keep all generated data outside the repository. Reports may contain input names, header text and error paths. Check them before sharing.

### Choose a private catalog

**[Full illustrated gallery](gallery.md)** is the recommended option for rotatable 3D and saving. The lightweight alternative below uses the standard library only.

### Lightweight catalog

```text
python -I -B tools/catalog.py ../private-index --input ../inputs
python -I -B tools/catalog.py ../private-previews --input ../inputs --previews
```

Use a new output directory each time. The tool recursively hashes extracted G-code and STL files, matches the original index, and attaches the first matching local filename to each occurrence of that hash. It ignores unmatched files and does not unpack nested archives. With previews enabled it attempts a top, side and angled PNG for supported older Cura files. Rendering a collection can be slow. Try a small folder first.

Previews sample outer walls and skin. Supports, rafts and fine features may be missing. Unsupported previews are skipped. This lightweight edition is a static three-view browser, without the original interactive rotation or printer-file downloads. No files are uploaded. To rebuild the public metadata-only edition, omit both options.

### Inspect a file

```text
python -I -B tools/k10_audit.py ../inputs/Pizza.gcode
python -I -B tools/k10_audit.py ../inputs/first.gcode ../inputs/second.gcode
python -I -B tools/model.py ../inputs/part.stl --margin 5
```

The audit reports JSON. Exit 0 means no blocking finding within its subset, 1 means review and 2 means a processing error. Inspect both `errors_first_line` and `warnings_first_line`. The original Pizza should be flagged. The parser checks explicit linear moves, modes, temperatures, retractions and shutdown. It assumes homing reaches zero and models G90/G91 as resetting E mode. Actual firmware can differ. Unsupported syntax, motion dynamics, axis speed limits, volumetric flow and physical clearance need independent examination.

The model tool checks STL in assumed millimetres and a subset of 3MF geometry. ZIP mode lists entries without extracting them. Reported mesh defects need investigation. A margin is a planning allowance, not a raft simulation.

### Reproduce a known experiment

```text
python -I -B tools/gcode_center.py ../inputs/Pizza.gcode
python -I -B tools/gcode_center.py ../inputs/Pizza.gcode --check-repair
python -I -B tools/gcode_preview.py ../inputs/Pizza.gcode ../pizza-views.png
```

The first command estimates a translation for a supported legacy absolute-mode body. It does not write a file. The second reconstructs a known A/B result in memory. It checks the original hash, block hash, geometry, extrusion, resulting hash and static audit. A group A result keeps its original position even when the planner suggests a shift. Group B uses a constant translation. Unknown sources, altered line endings and C–E inputs are refused for reproduction.

Only if you need a separate research copy for inspection, use the following commands. The destination must be new. No printer connection or SD card is needed.

```text
python -I -B tools/gcode_center.py ../inputs/Pizza.gcode --output ../pizza-study.gcode
python -I -B tools/gcode_compare.py ../inputs/Pizza.gcode ../pizza-study.gcode
python -I -B tools/k10_audit.py ../pizza-study.gcode
```

The comparator expects the old Cura block structure, assumes absolute coordinates and extrusion, and reports changed headers and footers without validating them. It is unsuitable for the Cura 5.14.1 relative-extrusion die. The historical second motion parser is not bundled. Matching a historical hash does not establish print safety.

## Data dictionary

- [labels.json](../data/labels.json) maps each study ID to an English title, estimated grams and estimated minutes. Missing estimates are null. Names are editorial identifications, including translations of reviewed assembly parts.

- [inventory.csv](../data/inventory.csv) has one row per archive occurrence. `id` is a stable study number. `folder` is the archive section. `source` is the original SHA-256. `status` describes the study disposition. `group` is blank outside the 631 cases. `topics` are English search labels. `uncertain` is 1 for uncertain identification. `dx_mm` and `dy_mm` record the group B offsets.
- [repairs.csv](../data/repairs.csv) has one row per distinct A/B input. `source`, `block` and `result` are SHA-256 hashes of the original, retained original body and experimental output respectively. Treat the manifest and scripts as a single version.

Run the included checks with `python -I -B tests/check.py`. They use synthetic inputs and public metadata only.
