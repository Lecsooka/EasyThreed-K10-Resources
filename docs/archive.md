# Recovering the Toy123D collection

[Home](../README.md) · [Analysis](findings.md) · [Local catalog](tools.md#offline-catalog)

## Where the files came from

1. The [Toy123D G-code catalog](https://toy123d.com/en/col.jsp?id=1463) listed models, but the original host `download.s21i.co99.net` failed to resolve during the investigation. The manufacturer drive we checked contained software, manuals and drivers. Other users [reported similar problems](https://www.reddit.com/r/3Dprinting/comments/1yu883z/easythreed_k10_and_toy123dcom/).
2. A Wayback Machine snapshot of Pizza was recovered first. The fourth line requested Y150. That example justified a broader investigation.
3. An Internet Archive search for `toy123d OR easythreed` located [Toy123d gcode files](https://archive.org/details/impressora-3-d.-7z), dated 2025-08-31. The [K10 SD card collection](https://archive.org/details/easythreed-k10-files) is a different item.

This is a historical record. The original uploader's coverage claim was not verified. Availability may change. Check the source and permissions before downloading. This repository does not mirror the collection.

## Identify the snapshot

| Field | Recorded value |
|---|---|
| Archive | [Impressora 3D.7z](https://archive.org/download/impressora-3-d.-7z/Impressora%203D.7z) |
| Exact size | 2,895,914,306 bytes |
| SHA-1 recorded by the archive | `6551b87ff6147b0293269f7990cecf3eca740060` |
| Metadata | [Archive file list](https://archive.org/metadata/impressora-3-d.-7z/files) |

A browser download works when the source is available. If you already have a copy, check it first. In PowerShell from the enclosing folder, run

```powershell
(Get-Item -LiteralPath 'Impressora 3D.7z').Length
Get-FileHash -LiteralPath 'Impressora 3D.7z' -Algorithm SHA1
```

The historical download used aria2 1.37.0 with resume, up to eight connections and checksum verification. For a slow connection, this optional example uses the public archive URL and fewer connections. Use only if the host permits it. Use a new folder for the first run.

```text
aria2c -c -x 4 -s 4 --auto-file-renaming=false --checksum=sha-1=6551b87ff6147b0293269f7990cecf3eca740060 -o "Impressora 3D.7z" "https://archive.org/download/impressora-3-d.-7z/Impressora%203D.7z"
```

Keep the companion `.aria2` file when resuming the same transfer. A preallocated file can look complete before it is. Wait for successful completion and verification. A matching historical checksum identifies a copy. It does not authenticate the publisher or validate the contents.

## Extraction

Use an up-to-date archive utility in a separate empty directory. Review the file list and expanded sizes first. Reject unexpected paths, links or excessive expansion. Do not launch bundled programs. Preserve the archive and keep extracted files outside this repository.

The snapshot contained folders L1 through L44, with 1,535 direct G-code files, 473 RAR files and five ZIP files. The RAR and ZIP files contributed another 1,708 and 14 G-code entries respectively, plus seven STL entries across the packages. Extract nested packages separately into distinct folders if you want to include their contents. Avoid renaming collisions and preserve the original bytes, including line endings.

Use [the illustrated gallery guide](gallery.md) next. Its optional archive reader can handle nested ZIP and supported RAR packages without manually extracting them. An archive that differs from this snapshot may still contain matching individual files. Never force a hash match by editing a manifest.
