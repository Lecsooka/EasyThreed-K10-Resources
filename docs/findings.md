# Why a small model can exceed the K10 workspace

[Home](../README.md) · [Cura experiment](cura.md) · [Reproduce the checks](tools.md)

## Read the whole file

The Pizza example requests `G1 X20 Y150 Z0.4 F1800` on line 4, during nozzle preparation. With a nominal 100 mm Y axis that target is 50 mm beyond the working area. The file also omits explicit startup modes. Its old shutdown homes axes before verified clearance. Changing Y150 alone cannot address all three issues.

The local study compared two motion parsers across 3,120 unique original G-code files, totaling 397,844,896 G0/G1 commands. These counts describe the historical study. The portable tools are a subset of that workflow.

| First out-of-bounds move | Entries |
|---|---:|
| Startup | 640 |
| Body | 90 |
| Shutdown | 518 |
| Total | 1,248 |

The original screen excluded 1,251 entries. Another 1,522 required review, including 1,442 requesting more than 40 mm/s during deposition. Speed alone did not establish a defect. The 484 initial candidates requested 215 °C, at most 40 mm/s deposition, at least 2 mm XY centerline margin, maximum requested Z at most 98 mm and at least 2 mm computed lifting room. These were local screening thresholds. The original end homing still requires review. The standalone audit is stricter on some points and can flag a screened file.

## The 631 startup cases

| Group | Entries | Unique | Finding |
|---|---:|---:|---|
| A | 462 | 448 | The Pizza replacement could retain the body byte for byte. |
| B | 130 | 76 | The raft approached within 2 mm of an edge. |
| C | 16 | 15 | An XY travel move remained before retraction and lift. |
| D | 14 | 14 | Different temperature or missing final retraction. |
| E | 9 | 9 | The body itself reached negative X or Y. |

Groups are exclusive. Underlying symptoms can overlap. Only A and B have experimental output fingerprints. The remaining 39 cases were left unchanged.

**C.** A G0 at F2400 runs across the final print height. It may be a wipe. Fourteen moves exceeded the local 0.5 mm criterion and two were smaller. Removing or reordering that motion would require separate evidence.

**D.** Eight entries request 190 °C. Seven lack the expected final retraction. One has both properties. The template is inappropriate without understanding these differences.

**E.** Five entries cross the X boundary and four cross Y. Replacing the startup cannot fix the body. Prefer reslicing from geometry.

## Pizza and group A

Interpretation assumes millimetres, absolute XYZ and absolute E with E initially zero. The original does not explicitly establish these modes. Pizza's increasing E values and 301 matched 4 mm retraction cycles supported that interpretation.

The experiment waited for 215 °C, selected G21, G90 and M82, turned the fan off, homed XY and Z separately and primed 3 mm at Z15. The first empty approach therefore starts elsewhere. The first target, feed and E state were preserved. The historical Z15 move requests F9000. The parser does not verify axis speed capability.

The retained block starts at `;Layer count:` and includes the final M107 and retraction. The replacement end turns off heating, selects absolute coordinates, lifts to Z100, parks at X100 Y0 and releases the motors. The stored result includes M140 S0, a bed-off request. Compatibility with every firmware is unknown.

Pizza's compared block contained 22,547 moves. Its original SHA-256 begins `281d03df` and the experimental result begins `b757e403`. See [the full mapping](../data/repairs.csv).

## Group B translation

Only the raft entered the outer 2 mm band in this group. The object paths retained at least 2.679 mm and the eleven supported entries had at least 2.682 mm of support margin. We used both endpoints of every positive-extrusion XY segment, including rafts, supports and all parts.

```text
dx = 50 - (xmin + xmax) / 2
dy = 50 - (ymin + ymax) / 2
```

Every explicit body X and Y target received the same file-specific offset, including travel and the first approach target. Omitted coordinates carry forward. The original start, lift and parking coordinates are outside this transformation. We checked segment vectors after the initial approach, extrusion deltas, Z, feed, layer order, comments and resets.

| Measurement | Observed range in mm |
|---|---:|
| X offset | +9.731 to +11.6495 |
| Y offset | +7.6325 to +11.3795 |
| Original deposition margin | 0.356 to 1.977 |
| Centered margin including body travel | 10.355 to 13.341 |

These are centerline figures. Real line width reduces clearance. In one disk example, (+10.001, +9.999) moved the minimum margin from 0.356 to 10.355 mm.

## Raft versus the small Z change

Negative layer labels can describe a removable raft even when marked SUPPORT. A brim is attached around a first layer. Neither can be identified from a tiny Z change alone. The 631 cases had a −0.02 mm difference between the first two model levels. That is a small decrease, independent of the final lift. It was preserved. No physical test established why the slicer used it.
