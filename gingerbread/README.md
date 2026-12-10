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

## How the cut files tell xTool what to do

The render is a picture, not a cut file. Each cut file holds two objects and nothing else, so xTool Studio only
has to tell a line from a filled shape. It never has to tell one line colour from another.

| In the file | Operation |
| --- | --- |
| Red line | Cut (panel outlines, window and slot holes) |
| Black filled shape | Engrave (icing piping and solid decoration, plus the brick, shingle, plank and cobble lines, drawn 0.4 mm wide) |

## Core cottage cut files

One SVG per 300 x 300 mm sheet of 3 mm plywood. `cut/cottage_sheets_preview.png` shows both. Regenerate with
`python3 tools/make_gingerbread_cottage.py`.

| File | Parts | Size after import |
| --- | --- | --- |
| `cut/cottage_sheet_1_walls.svg` | Front gable (door, two arched windows), back gable (round window), two side walls (two square windows each) | 250 x 195 mm |
| `cut/cottage_sheet_2_roof_base.svg` | Two roof panels, base plate, two icicle bargeboards | 284 x 279 mm |

The finished cottage is 120 x 95 mm on the ground and 120 mm to the ridge, on a 156 x 143 mm base plate.

### In xTool Studio

1. Import one sheet file. Do not resize it; check it against the size in the table.
2. Studio brings the black shapes in as Engrave and the red lines in as Score. Change the red lines from Score to
   Cut. That is the only change to make.
3. Set power and speed for 3 mm plywood. The engraving has to run before the cut.

### Scored texture (optional)

`cut/scored/` holds the same two sheets with the brick, shingle, plank and cobble lines as blue score lines
instead of engraved strips. Scoring is quicker and the lines are finer, but it only works if Studio lists the red
and the blue lines separately: red goes to Cut, blue stays Score. If Studio shows them as one, use the main files.

### Before cutting

- Cut `cut/fit_test.svg` from a scrap first. It is a 15 mm tab and its slot, the same sizes as the real joints.
  The tab should push into the slot by hand and stay there.
- The slots are drawn for plywood exactly 3.0 mm thick. If the scrap rattles or will not go in across its
  thickness, measure the sheet, change `T` at the top of the script and regenerate.
- `KERF` (0.15 mm) is how much the laser burns away. Tabs are drawn that much wider and slots that much narrower.
  If the tab is loose along its length, raise it; if it will not go in, lower it.
- The cottage has not been cut yet, and these files have not been tested in xTool Studio.

### Assembly

1. Stand the two side walls between the two gables; the corner fingers interlock.
2. Press the four walls' feet into the slots in the base plate. The door faces the cobbled path.
3. Lower each roof panel onto the gables so the sloping tabs come up through its slots, icing ridge to the top.
4. Glue a bargeboard flat against each gable, tucked up under the roof overhang.
5. A battery tea light fits up through the hole in the base plate.

The roof panels meet edge to edge at the ridge and leave a small V-shaped groove along the top.

