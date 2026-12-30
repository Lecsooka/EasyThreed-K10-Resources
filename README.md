# EasyThreed K10 community field notes

**Unofficial · English · Archival edition · No ongoing support planned**

A small printer came with a working Rocket print, but finding the rest of the advertised models was surprisingly difficult. When a community archive turned up, hundreds of files requested a move to Y150 on a printer with a nominal 100 mm Y axis. That move can happen before the first layer, even on a tiny model.

This project records the search, the Cura experiments and the checks used to investigate those files. The printer was returned before further physical testing.

> **Only the factory Rocket was confirmed to print on the original machine.** The die, the experimental profile, Pizza and both modified batches have no confirmed print. A file matching this research is not cleared for printing.

## Want pictures and rotatable 3D views?

**[Build the local gallery from your own collection](docs/gallery.md)** for English titles, thumbnails, drag-to-rotate 3D, a height slider and verified G-code downloads. The public index has the same English names without model assets. The illustrated edition stays on your computer.

![Offline catalog index preview](docs/catalog-preview.png)

*Offline index preview. The illustrated gallery is generated locally from your own collection.*

## Start here

| If you want to… | Read or open |
|---|---|
| Find the original collection and verify the download | [Archive recovery guide](docs/archive.md) |
| Understand the K10 setup and recreate the Cura experiment | [Cura 5.14.1 guide](docs/cura.md) |
| Understand the Y150 problem and the five groups | [Analysis and measurements](docs/findings.md) |
| Check a file or reproduce an experimental comparison | [Python tools and examples](docs/tools.md) |
| Search the archive offline | [Catalog instructions](docs/tools.md#offline-catalog) · [CSV](data/inventory.csv) |
| Check sources, limitations and reuse | [Sources and scope](docs/sources.md) |

## What is in this snapshot?

| Archive entries | Classification | Interpretation |
|---:|---|---|
| 484 | Screened | Met the initial numerical filters. End homing still needs review. |
| 1,522 | Review | Requires investigation, often due to requested speed. |
| 659 | Excluded | Do not use the original file as supplied. |
| 462 | Modified A | Experimental replacement of start and end sequences. |
| 130 | Modified B | Also translated in XY to move the raft away from the edge. |
| 7 | STL | Geometry only. Requires slicing. |

These **3,264 entries** include duplicates and individual assembly parts. A and B refer to separate results. All 592 corresponding originals were excluded. The [repair manifest](data/repairs.csv) identifies 524 distinct supported inputs.

## Use it offline

Download the repository ZIP from **Code → Download ZIP**, extract the entire folder and open [catalog/index.html](catalog/index.html) in a browser. GitHub's file viewer shows the HTML source. The offline page needs its sibling files. No executable, account, printer connection or Python installation is required to browse it.

For a first search, enter **Pizza** or **2455**. Expand *Original SHA-256* to compare with a file you already have. The index contains topics, classifications and English titles for every entry. You can generate a private edition using your own extracted files.

The [optional scripts](tools/) use Python 3.11 or later. Only the full illustrated gallery needs NumPy and Pillow. They make no network requests and send no commands to a printer. The original archive, sliced models, manufacturer software, embedded save payloads and rendered model library are intentionally omitted.

## Before using any results

Check the hardware, firmware, material and actual travel limits of your own machine. Prefer slicing a source model with a verified configuration. The tools implement limited interpretations of G-code, including an assumed home at zero. They cannot establish firmware behavior, adhesion, mechanical clearance or thermal safety. Do not copy K10 motion sequences to a different printer.
