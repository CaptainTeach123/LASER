# Modular gingerbread village (concept)

`modular_concept.png` shows six builds from one kit. Cut files exist for the core cottage (see below); the other
modules are still concept only.
Regenerate the render with `python3 tools/gingerbread_concept.py`.

## The kit

Everything is 3 mm plywood, press-fit with tabs and slots. Every wall edge uses the same tab spacing, so any
wall mates with any other wall, storey block or roof.

| Module | What it is | What it adds |
| --- | --- | --- |
| Core cottage | 2 gable walls, 2 side walls, 2 roof panels (about 120 x 95 x 120 mm) | A complete house on its own |
| Storey block | 4 plain walls with tabs top and bottom | Stack under a core roof for 2 or 3 floors |
| Side wing | Small 3-wall house that tabs into slots in a core side wall | L-shaped houses, porches, sheds |
| Wide block | Longer walls, roof ridge running side to side | Shops, bakeries, barns |
| Steep roof | Gable walls and roof at about 58 degrees | Towers, chapels |
| Chimney | 4 small pieces that sit on a roof slot | |
| Awning + posts | Scalloped panel and two candy-cane posts | Shop fronts, porches |
| Icicle trim | Bargeboard that clips on the roof edge | The iced-eave look; leave it off for a plain house |
| Base plate | Plate with slots for the walls and puzzle tabs on the edges | Plates lock together into a village |
| Scenery | Slot-together trees, picket fence, gingerbread figures | Stand in slots in the base plates |

## Customising

- Faces are interchangeable: each wall comes in several versions (round, square, arched or heart windows; door or no door).
- Decorations are separate glue-on pieces: snowflake, wreath, star, tree, candy canes, clock, name plaque.
- The name plaque and door can be engraved with a family name or house number.
- Window holes are open, so a battery tea light inside makes the house glow.
- Cream parts in the render (icicles, decorations, scenery) are the same plywood painted white, or left natural.

## Engraved detail

Every wall is engraved with a texture, then trimmed with icing piping. All of it is engraving on the same panels;
none of it adds pieces.

| Texture | Where the render uses it |
| --- | --- |
| Brick courses | Core cottage walls, chimneys |
| Lapped siding with nail heads | Side wing, upper storeys, sweet shop |
| Coursed stone | Tower base, barn |
| Fish-scale shingles | Every gable triangle |

- Walls: icing swags under the eaves on the fronts, a string of lights on the sides, and a skirting of gumdrops.
- Windows: icing frames, snowy sills, louvred shutters on the small square windows, fanlights on the arched ones.
- Doors: icing arch with studs, strap hinges, heart peephole, doorstep.
- Roofs: candy buttons on alternate shingle courses, an icing ridge cap and piped eaves.
- Base plates: cobbled path to the door and a scatter of snowflakes.

## How the cut files will tell xTool what to do

The render is a picture, not a cut file. In the cut files each operation has its own colour so xTool Studio
can be given one setting per colour:

| Colour | Operation |
| --- | --- |
| Red hairline stroke | Cut (panel outlines, window and slot holes) |
| Blue hairline stroke | Score (brick, siding, stone and shingle lines) |
| Black fill | Engrave (icing piping, lettering, solid decoration) |

## Core cottage cut files

`cut/cottage_sheet_1_walls.svg` and `cut/cottage_sheet_2_roof_base.svg`, each a 300 x 300 mm sheet of 3 mm
plywood. `cut/cottage_sheets_preview.png` shows both. Regenerate with `python3 tools/make_gingerbread_cottage.py`.

| Sheet | Parts |
| --- | --- |
| 1 | Front gable (door, two arched windows), back gable (round window), two side walls (two square windows each) |
| 2 | Two roof panels, base plate, two icicle bargeboards |

The finished cottage is 120 x 95 mm on the ground and 120 mm to the ridge, on a 156 x 143 mm base plate.

### If Studio will not split red from blue

Studio can import the red and blue outlines as one Score layer. Use the per-operation files instead; each sheet has
three, numbered in the order to run them:

- `..._1_engrave.svg`, `..._2_score.svg`, `..._3_cut.svg`

Import all three, give each the same X and Y position (every file is exactly 294 x 294 mm, thanks to four small
corner marks in the waste), then set the third one to Cut.

### Before cutting

- Measure the plywood. The slots are drawn for exactly 3.0 mm; if the sheet is not, change `T` at the top of the
  script and regenerate.
- `KERF` (0.15 mm) is how much the laser burns away. Tabs are drawn that much wider and slots that much narrower.
  If the joints come out loose, raise it; if they will not go together, lower it.
- In xTool Studio set red to cut, blue to score and black to engrave, and run them in that order: engrave, score, cut.
- These files have not been cut yet. Cut one side wall and the base plate first to check the fit.

### Assembly

1. Stand the two side walls between the two gables; the corner fingers interlock.
2. Press the four walls' feet into the slots in the base plate. The door faces the cobbled path.
3. Lower each roof panel onto the gables so the sloping tabs come up through its slots, icing ridge to the top.
4. Glue a bargeboard flat against each gable, tucked up under the roof overhang.
5. A battery tea light fits up through the hole in the base plate.

The roof panels meet edge to edge at the ridge and leave a small V-shaped groove along the top.

