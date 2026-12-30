# Reconstructing the K10 Cura experiment

[Home](../README.md) · [Measurements](findings.md) · [Tool guide](tools.md)

The reference setup used UltiMaker Cura 5.14.1 on Windows, a stock EasyThreed K10 and PLA. The factory Cura project and a similarly named Orca project were different files. The older training video showed a BED machine group, 200 °C and 40 mm/s. Those observations do not identify the correct settings for every K10.

## Create a separate machine

1. Back up your Cura configuration. Create a separate custom FFF printer in **Settings → Printer → Add Printer**. Keep the existing printer intact.
2. Open **Manage Printers → Machine Settings** and verify the values below against your hardware. Check both the machine tab and the extruder tab.
3. Review the [start](../cura/start.txt) and [end](../cura/end.txt) text before entering either in the corresponding machine field. They document the experimental die setup. They are not standalone jobs.
4. Choose Generic PLA. Review the [global](../cura/global.ini) and [extruder](../cura/extruder.ini) settings. If compatible, use **Preferences → Configure Cura → Profiles → Import** with the [experimental quality profile](../cura/K10-PLA-Experimental.curaprofile). Select the new profile and check all resolved settings. Enter the values manually if the printer definition or Cura version is incompatible.
5. Import geometry separately. Inspect the first layers, raft, supports and travel in Preview. Save a separate project and inspect the actual exported G-code, especially before the first layer and after the last extrusion.

| Machine field | Recorded setting |
|---|---|
| Width, depth, height | 100 × 100 × 100 mm, rectangular |
| Origin at center | Off |
| Heated build plate | Off |
| Extruders | One |
| Nozzle / filament | 0.4 mm / 1.75 mm |
| G-code flavor | RepRap (RepRap) |

A quality profile does not install a machine, its limits or its start and end sequences. Do not invent missing printhead clearances. Avoid sequential printing without verified dimensions.

## Profile and overrides

| Setting | Experiment |
|---|---|
| Nozzle / bed | 215 °C / no bed heating |
| Layer / initial layer | 0.2 / 0.2 mm |
| Initial line width | 140% |
| Print / initial layer / travel | 30 / 15 / 40 mm/s |
| Retraction distance | 6.5 mm |
| Raft margin / air gap / base | 5 / 0.25 / 0.2 mm |
| Infill | 20% for the die, set separately |
| Support | Enabled in profile, disabled for this die by user override |

The original NO BED export retained an inactive 50 °C bed value. This repackaged draft explicitly sets both bed temperatures to zero, records layer height and retraction, and uses a separate name. This package was inspected as a ZIP with two settings files. Its import and slicing in Cura have not been verified. The historical measurements below predate this package. Check for unexpected bed heating or wait commands in the output.

## What the die showed

The initial slice retracted twice at shutdown and homed XY without a separate lift. The second machine kept homing and the initial Z15 move, explicitly selected millimetres and absolute XYZ, and moved vertically to Z100 before X100 Y0 at shutdown. The slicer provided the final retraction. Adding another to the end script would duplicate it.

The saved 20 mm die slice contained 25,292 G0/G1 commands, 100 model layers and four raft levels. Reported deposition bounds were X and Y 35.4–64.6 mm and Z 0.2–21.025 mm. Cura estimated 44 minutes 12 seconds and 1.60539 m of filament, roughly 5 g. It warned about unsupported geometry. A raft supports the base only.

The exported die selected M83 relative extrusion after M82. The Rocket and the separate A/B experiment used M82 absolute extrusion. Do not change only the mode command in a sliced file. Firmware compatibility with this M83 workflow was never confirmed.

## Why the end sequence remains experimental

Z100 and X100 Y0 are at nominal limits. A tall object may leave too little clearance. Firmware behavior, true zero, available travel and allowable motion speeds must be checked independently. The Rocket completed once and the head rose, yet its end sequence requests a further relative 0.5 mm after Z100. That observation does not establish how the controller handles Y150, homing, or out-of-range moves. No firmware changes or deliberate overtravel tests were performed.
