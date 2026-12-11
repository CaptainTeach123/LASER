# Modular gingerbread village (concept)

`modular_concept.png` shows six builds from one kit. Cut files exist for the core cottage and for a smaller
[mini cottage with plug-in decorations](#mini-cottage-with-plug-in-decorations) (both below); the other modules
are still concept only.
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

The cottage is laid out two ways in 3 mm plywood, with the same nine parts in each, so cut one or the other.
Regenerate with `python3 tools/make_gingerbread_cottage.py`.

- **The whole cottage in one job:** `cut/cottage_whole_kit_one_board.svg` is all nine parts in a single file,
  packed 3 mm apart. It fits the 615 x 320 mm work area of the xTool X1 and needs a board of 397 x 295 mm or
  more; a 600 x 300 mm board has about 200 mm left over at one end. `cut/cottage_whole_kit_preview.png` shows it.
  The base plate is turned a quarter turn, and each bargeboard sits over the peak of a gable, the shape it was
  drawn to fit. (If `T` is set above 3.0 mm for thicker plywood, the script leaves the plate unturned and the
  design comes out 402 mm long.)
- **Two 300 x 300 mm sheets:** one file per sheet, both shown in `cut/cottage_sheets_preview.png`.

| File | Parts | Size after import |
| --- | --- | --- |
| `cut/cottage_whole_kit_one_board.svg` | The whole cottage, all 9 parts | 389 x 288 mm |
| `cut/cottage_sheet_1_walls.svg` | Front gable (door, two arched windows), back gable (round window), two side walls (two square windows each) | 250 x 195 mm |
| `cut/cottage_sheet_2_roof_base.svg` | Two roof panels, base plate, two icicle bargeboards | 284 x 279 mm |

The finished cottage is 120 x 95 mm on the ground and 120 mm to the ridge, on a 156 x 143 mm base plate.

### In xTool Studio

1. Import the one-board file, or one sheet file at a time. Do not resize it; check it against the size in the
   table.
2. Studio brings the black shapes in as Engrave and the red lines in as Score. Change the red lines from Score to
   Cut. That is the only change to make.
3. Set power and speed for 3 mm plywood. The engraving has to run before the cut.

### Scored texture (optional)

`cut/scored/` holds the two sheets again with the brick, shingle, plank and cobble lines as blue score lines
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

## Mini cottage with plug-in decorations

![The mini cottage with some of its decorations plugged in](mini/mini_assembled.png)

A cottage two thirds the size of the core cottage, made to be redecorated. The base plate, the roof and the side
walls have mounts built in, and every decoration plugs into one of them without glue, so they can be swapped
round at any time. It keeps the 40 mm hole in the base plate for a battery tea light.

| | |
| --- | --- |
| House | 80 x 64 mm on the ground, 82 mm to the ridge, 92 mm to the top of the ridge rail |
| Base plate | 156 x 108 mm |
| Material | 3 mm plywood: two 300 x 300 mm sheets, or one board of 526 x 295 mm or more (600 x 300 mm is a usual size) |
| Parts | 10 house parts, and 73 decoration pieces in 60 designs |

`mini/mini_bare.png` shows the house with nothing plugged in. The pictures are drawings made from the cut
geometry, not photos.

### Where decorations plug in

![The four kinds of mount, seen from above](mini/mini_slots.png)

| Mount | How many | How a decoration holds |
| --- | --- | --- |
| Yard slots | 26 slots, 8 x 3 mm, in the base plate | A tab under the piece pushes into the slot |
| Ridge notches | 3, in the rail that stands along the roof ridge | The ornament straddles the rail and sits down in the notch |
| Rail ends | 2, where the rail pokes out over each gable | A hole in the ornament slips over the end of the rail and drops into a notch |
| Wall slits | 4, two in each side wall | A hook goes in through the slit and drops down behind the wall |

### The decorations

![Every decoration](mini/mini_decorations.png)

All 60 designs are Christmas ones, drawn in one style as iced gingerbread biscuits: rounded outlines, piped
icing lines, snow lying on the ledges, and solid engraving where cloth would be coloured.

- **Yard, 34 designs:** tall Christmas tree, Christmas tree, little fir, snowman, gingerbread man, gingerbread
  girl, candy cane, lamp post with a wreath, letters to Santa (a mailbox), North Pole sign, stack of presents,
  reindeer, sleigh, picket fence, candy-cane arch, porch, holly bush, nutcracker, Santa, Mrs Claus, elf, angel,
  toy train, Advent candle, Santa stop sign, peppermint lollipop, Christmas star, poinsettia, penguin in a Santa
  hat, rocking horse, snow globe, Santa's sack, cocoa and a candy cane, fireplace with stockings. The kit has two
  each of the Christmas tree, little fir and holly bush, a left and a right candy cane, and four fences: 41
  pieces.
- **Roof ridge, 10:** chimney, boots in the chimney, star, string of lights, bell cote, two turtle doves, big
  bow, Santa's sleigh across the moon, HO HO HO banner, Rudolph.
- **Rail ends, 10:** wreath, folded star, snowflake, holly sprig, bell, peppermint, bauble, NOEL sign, Santa's
  face, crossed candy canes.
- **Side walls, 6 designs:** lantern arm with holly, stockings, cardinal on a holly branch, shop sign (TOYS for
  the right wall, CANDY for the left), jingle bells, little tree on a shelf. Each is cut once for the left wall
  and once for the right, so the engraving faces the front on either side: 12 pieces.

### Mini cottage cut files

Same format as the core cottage: a red line to cut and a black shape to engrave. The kit is laid out two ways
with the same 83 parts in each, so cut one or the other. Regenerate with `python3 tools/make_gingerbread_mini.py`.

- **Two 300 x 300 mm sheets:** one file per sheet, both shown in `mini/mini_sheets_preview.png`: the house and
  the wall brackets on the first, every other decoration on the second. The parts stand in even rows that fill
  each sheet, with 6 mm of bare wood at every edge. Any two parts are at least 6 mm apart on the first sheet and
  at least 5.2 mm apart on the second.
- **The whole kit in one job:** `mini/mini_whole_kit_one_board.svg` is the same 83 parts in a single file,
  packed 3 mm apart. It fits the 615 x 320 mm work area of the xTool X1 and needs a board of 526 x 295 mm or
  more; a 600 x 300 mm board has about 75 mm left over at one end. `mini/mini_whole_kit_preview.png` shows it.

In both layouts each bargeboard sits over the peak of a gable, the shape it was drawn to fit.

| File | Parts | Size after import |
| --- | --- | --- |
| `mini/mini_sheet_1_house_and_wall_brackets.svg` | Two gables, two side walls, two roof panels, ridge rail, base plate, two icicle bargeboards, and the 12 wall brackets | 288 x 288 mm |
| `mini/mini_sheet_2_decorations.svg` | The 61 yard, roof and hanging decorations | 288 x 288 mm |
| `mini/mini_whole_kit_one_board.svg` | The whole kit, all 83 parts | 517.9 x 288 mm |
| `mini/mini_fit_test.svg` | A test strip and a test piece (below) | 47 x 37.7 mm |
| `mini/singles/` | Every decoration again in a file of its own, 67 files | 15 to 41 mm wide, 18 to 61 mm tall |

In xTool Studio the steps are the same as for the core cottage: import a file, do not resize it, change the red
lines from Score to Cut, and engrave before cutting.

- A layout file is two objects, so one decoration cannot be picked out of it. To cut spares or only a few
  favourites, import their files from `mini/singles/` and place them on the plywood by hand. Wall brackets are
  named `..._left` and `..._right`.
- The decorations are small (the smallest is 23 x 18 mm). On a bed with wide gaps they can drop through once they
  are cut free; a board under the sheet keeps them together.

### Before cutting the mini cottage

Cut `mini/mini_fit_test.svg` from a scrap of the same plywood first. It makes a strip with three openings and a
small piece with a heart on it.

| Opening | Try | It should |
| --- | --- | --- |
| YARD | The tab of the heart piece | Push in with light finger pressure, stand upright, and pull out again |
| PRESS | An edge of the heart piece | Need a firm push and stay put: this is how the ridge rail sits in the gable peaks |
| SLIDE | The same edge | Drop in and lift out freely: roof ornaments sit on the rail like this, and the wall slits have much the same clearance |

- If PRESS and SLIDE are both too tight or both too loose, the plywood is not 3.0 mm thick. Measure it, set `T`
  at the top of `tools/make_gingerbread_cottage.py` (both kits read it) and regenerate. Every check in the script
  still passes for `T` from 2.5 to 3.5 mm.
- If only the tab is tight or loose along its length, change `KERF` in the same file.
- If PRESS is right but decorations are stiffer or looser than wanted, change `EASE` at the top of
  `tools/make_gingerbread_mini.py`. It is the 0.1 mm of extra room every decoration mount gets.
- Nothing in this kit has been cut yet, and the files have not been opened in xTool Studio. The fits are
  estimates until the fit test says otherwise.

### Assembling the mini cottage

1. Stand the two side walls between the two gables; the corner fingers interlock.
2. Press the four walls' feet into the base plate, with the door towards the cobbled path.
3. Press the ridge rail down into the slot in each gable peak until it stops, notches upward. It pokes out the
   same distance at both ends.
4. Lower each roof panel onto the gables so the sloping tabs come up through its slots, iced edge against the rail.
5. Glue a bargeboard flat against each gable, tucked up under the roof overhang. These are the only glued parts.
6. Plug in decorations. A battery tea light fits up through the hole in the base plate.

### Arranging decorations

- Every one-tab yard piece fits every one of the 26 slots; the script checks each against the eaves.
- Slots in a row are 16 mm apart and most pieces are wider than that, so leave a slot empty beside a wide piece
  or use the other row. The two front rows are staggered, so pieces in the back one show between those in front.
- A picket fence has two tabs and takes any two slots 16 mm apart in a front row. Four fences fill the outer
  front row and leave the path open.
- The candy-cane arch and the porch have two tabs 28 mm apart and stand in the two slots by the door.
- The rail takes three roof ornaments at once and one hanging ornament at each end.
- Each side wall takes two brackets. Hook a bracket on whichever wall lets its engraving face the front.
- With the tallest roof ornament (the bell cote) the whole thing stands 125 mm above the base plate.

### Adding a decoration

Each decoration in `tools/make_gingerbread_mini.py` is a short function marked `@deco` that draws an outline and
the shapes to engrave, then hands them to `yard`, `ridge`, `hang` or `wall`. Those add the tab, the legs, the
hole or the hook, and stop with a message if the piece would come out in two parts, has a neck under 2 mm wide,
or would hit the roof on its way in. `python3 tools/make_gingerbread_mini.py --previews DIR` also writes the
drawings above, as SVG, into `DIR`.

A new decoration joins the rows on the decorations sheet. The sheets are laid out afresh on every run: `APART`
in the script is the spacing asked for (6 mm), a sheet without room for that closes up as little as it must,
and the script prints the spacing each sheet ended up with (5.2 mm for the 61 pieces on the decorations sheet
now). When one sheet cannot hold the decorations even 2.5 mm apart, they run on to a second.

The one-board file is laid out afresh as well: `SNUG` is the spacing between its parts (3 mm) and `BOARD` the
board it has to fit (600 x 300 mm). That board has room for some 15 more decorations. Once the kit has outgrown
it, the script says so and leaves that file out; the sheets still hold every part.
