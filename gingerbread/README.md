# Modular gingerbread house kit

Cut files for the xTool are in `kit/`: 19 sheets, each 300 x 300 mm (a 12 x 12 in board), for 3 mm plywood.
One set of interchangeable parts builds many different homes; eight worked examples are shown below.

![Eight homes built from the kit](previews/kit_homes.png)

Parts on each sheet: [sheets 00-08](previews/kit_sheets_1.png), [sheets 09-17](previews/kit_sheets_2.png)
(also listed in `kit/manifest.json`).

## How the pieces interlock

| Joint | How it works |
| --- | --- |
| Wall to wall | Every wall is 80 mm tall with the same finger pattern on its side edges, so any wall meets any other wall at a corner. Walls come 80, 120 and 160 mm wide. |
| Wall to plate | Bottom tabs drop into slots in the base plate; top tabs go up into a ceiling plate. |
| Stacking | Each 40 mm of plate has two slots. A wall's bottom tabs use one and its top tabs use the other, so a second storey or a roof stands on any ceiling plate. |
| Roof | Roof end pieces tab into the ceiling plate. Roof panels have slots that drop over tabs on the end pieces, and the two panels of a gable roof finger-joint along the ridge. |
| Add-ons | Dormer cheeks tab into slots in the roof panel. The cross-gable front tabs into the ceiling plate. The chimney straddles the ridge. |
| Porch | Front and side frames finger-joint together and tab into the porch base plate; the roof drops over tabs on the side frames. |
| Base plates | Key sockets every 40 mm on every edge; the I-shaped keys lock plates together (house + porch, or a whole street). |

Glue-on pieces (not interlocking): window and door inserts, gable trim, icicle trim, wreaths and steps.
They cover the openings from the outside. All windows share one opening size, as do all doors and both wide windows,
so any insert fits any wall.

The generator assembles each example home in 3D and checks that every tab lands in a slot (66 to 124 joints per
home, all passing). I have not cut these on a machine, so cut `00_fit_test.svg` first.

## Sheets

| File | Contents |
| --- | --- |
| `00_fit_test` | A tab and five slots from 2.6 to 3.2 mm (tick marks count 1 to 5). Cut this first. |
| `01_walls_120` | Six 120 mm walls: centre door, classic front, bay front, two-window, one-window, plain |
| `02_walls_160` | Three 160 mm walls, plus 16 base-plate keys |
| `03_walls_80` | Nine 80 mm walls: door, window, wide window, plain |
| `04_plates_120x120` | Base, two ceiling plates, porch base |
| `05_plates_160x120` | Base and ceiling plate |
| `06_plates_small` (+ `_b`) | Bases and ceilings for 80 x 80 and 80 x 120 |
| `07`, `08`, `09` | Gable roofs: 120 span x 120 long, 120 x 160, and 80 span x 80 or 120 long |
| `10_roof_cross_gable` | Notched main panels (160 and 120 long), cross-gable front and its two panels, chimney |
| `11_roof_dormers` | Roof panels with dormer cut-outs (160 and 120 long), two dormers (square and arched window) |
| `12_roof_hip_120` | Pyramid roof: four panels and two trusses that slot together |
| `13_roof_gambrel_120` | Dutch-barn roof: two ends, two lower and two upper panels |
| `14_roof_shed_120` | Single-slope roof: two ends, high wall, one panel |
| `15_porches` | Entry porch and extended porch (front, roof, sides), porch base |
| `16_windows_doors` | 12 windows in four styles, 4 wide windows, 6 doors |
| `17_trim_scenery` | Gable trim, icicle eaves, picket fence with feet, two slot-together trees, steps, wreaths, keys |

## Holiday details

Three more sheets, made by `tools/make_gingerbread_holiday.py` ([labelled parts](previews/kit_holiday.png)):

| File | Contents |
| --- | --- |
| `18_holiday_scenery` | Stand-up pieces: town sign, 2 snowmen, 2 street lamps, 6 Christmas trees (three sizes), garden arch, 4 gingerbread people, presents, 4 candy canes, 4 picket fences, 3 snowdrifts |
| `19_holiday_trim` | Glue-on: garland swags (60, 120, 140 mm), snow caps for eaves and ridges, door and window wreaths with bows, snowflakes, stars, bows, candy-stripe porch post covers, window boxes, name plaques |
| `20_yard_plates` | Two 160 x 80 yards, an 80 x 80 yard, a 160 x 40 strip, 10 keys |

Every stand-up piece has a 10 mm tab that plugs into any slot in a yard plate; the fences fill the front row.
Yard plates key onto the house and porch base plates. Faces, buttons and lettering are engraved; garlands, scarves and
stripes are scored. The sign reads "Welcome to Bedford Falls"; edit the text in `sign()` and `plaque()` for your own.

## Recipes

A house needs: one base plate; per storey four walls (two of the width, two of the depth) and one ceiling plate; one roof.

| Home | Sheets |
| --- | --- |
| Holiday Cottage | 01, 04, 07, 11 (dormer panel replaces one plain panel), 10 (chimney), 15, 16 |
| Main Street Porch House | 01, 02, 05, 08, 10 (notched panel replaces one plain panel), 15, 16 |
| Town Library | 01 twice, 04, 12, 16 |
| Dutch Barn Bakery | 01, 04, 13, 16 |
| Corner Shop | 01, 04, 14, 16 |
| Gatehouse | 03, 06, 09, 16 |
| Tall Townhouse | 01, 03, 06 + 06_b, 09, 16 |
| Dormer Bungalow | 01, 02, 05, 08 (gable ends only), 11 twice, 16 |

Other combinations work the same way: any gable roof fits any footprint with a matching span and length, in either
direction; the hip, gambrel and shed roofs fit the 120 x 120 footprint; storeys stack as high as you like.

## Cutting on the xTool

1. Import a sheet SVG into xTool Studio and check it reads 300 x 300 mm.
2. Red lines: Cut. Blue lines: Score (siding, shingles, bricks). Black dots (door knobs): Engrave.
3. Order: engrave, score, then cut.
4. Cut `00_fit_test.svg` and push the tab into each slot. If the snug one is not the fourth slot (3.0 mm),
   regenerate for your plywood, for example `python3 tools/make_gingerbread_kit.py --thickness 2.8`.
   `--fit` (default 0.1 mm) makes all slots tighter or looser.

Assembly order: walls into the base, ceiling plate on top, roof ends into the ceiling plate, roof panels last.
Leave the roof unglued and a battery tea light can go inside.

## Not included (from the concept picture)

- Wraparound porch, arched and shed dormers, and attached side wings; houses stand on their own base plates.
- The bay window is a flat three-light insert, not a projecting bay.
- Steps are flat stacked layers for a door stoop.

`modular_concept.png` is the earlier concept render (`tools/gingerbread_concept.py`).
Regenerate the kit with `python3 tools/make_gingerbread_kit.py`, then `node tools/render_gingerbread_kit.js` for the previews.
