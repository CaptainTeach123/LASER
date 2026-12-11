# Laser gift files

Cut and engrave files for personalised gifts, made for an xTool X1 with the 55 W CO2 laser and xTool Studio.
Every file is drawn at its real size in millimetres, so nothing needs resizing after import. Pictures of each
design are in `previews/`.

| Design | Folder | Made for |
| --- | --- | --- |
| [Kearney, Nebraska map coasters](#kearney-nebraska-map-coasters) | `coasters/kearney/` | Wood, cut out by the laser |
| [Lopers logo coasters](#lopers-logo-coasters) | `coasters/lopers/` | Wood, or slate blanks |
| [Baylor Bears coasters](#baylor-bears-coasters) | `coasters/baylor/` | Wood, or slate blanks |
| [Miami Dolphins + skyline coasters](#miami-dolphins--skyline-coasters) | `coasters/dolphins/` | Wood |
| [Garden City Regional Airport](#garden-city-regional-airport-slate) | `coasters/garden_city/` | Slate |
| [Garden City, KS map seal](#garden-city-ks-map-seal-slate) | `coasters/garden_city_map/` | Slate |
| [Garden City Main Street seal](#garden-city-main-street-seal-slate) | `coasters/garden_city_main_street/` | Slate |
| [Garden City Fire Department badge](#garden-city-fire-department-badge-slate) | `coasters/garden_city_fd/` | Slate |
| [Garden City Police badge](#garden-city-police-badge-slate) | `coasters/garden_city_pd/` | Slate |
| [Fury v Joshua medallion](#fury-v-joshua-medallion-slate) | `coasters/fury_joshua/` | Slate |
| [Coaster jig](#coaster-jig-4-x-4-in) | `jigs/` | Holding 4 x 4 in coasters on the bed |
| [Modular gingerbread village](#modular-gingerbread-village) | `gingerbread/` | 3 mm plywood |

## Using the files in xTool Studio

### What is in a file

| In the file | Operation |
| --- | --- |
| Black filled shape | Engrave |
| Blue line (score files only) | Score |
| Red line | Cut (the coaster outline) |

xTool Studio tells a filled shape from a line, not one colour from another. Filled shapes come in as Engrave
and lines come in as Score, so a red outline arrives as Score and has to be changed to Cut by hand.

### Importing

1. Download the files to the computer that runs xTool Studio (on GitHub: Code > Download ZIP, then unzip).
2. Open xTool Studio, connect the X1 and start a new project.
3. Import the `.svg` (the Image / import button on the left toolbar, or drag the file onto the canvas).
4. Check the size. A coaster with its red outline reads 100 x 100 mm. A slate file has no outline, so it
   reads the size of its artwork, which is smaller than the sheet it is drawn on; the table under
   [Slate](#slate) lists each one. If the size differs, lock the aspect ratio and type it in.
5. Leave the black shapes on Engrave. Select the red outline and change it from Score to Cut.
6. Choose the material so Studio fills in power and speed, place the design on the camera view, then Process.
   Engrave first, cut last.

For pre-made blanks (slate, cork, bamboo rounds), delete the red outline and centre the artwork on the blank.

Two kinds of file ask Studio to tell colours apart, which it did not do when they were tried:

- **Red and blue lines in one file** (the `*_score.svg` coasters, `gingerbread/cut/scored/` and the jigs). Both
  colours are lines, so both arrive as Score, and Studio showed them as one set that could not be split by
  colour. If the outline cannot be selected on its own, use the engrave version of the same design. On a jig
  the blue corner mark is optional: if it cannot be selected on its own it is cut with the rest and leaves a
  6 mm triangular hole in the top-left corner of the border.
- **Several fill colours in one file** (the Dolphins coasters, `gck_airport_tones.svg`,
  `gck_airport_vector_tones.svg`). Each colour is meant to get its own power, but Studio brought them in as a
  single Engrave object, which burns as one tone. The section for each design says what to do about it.

### Slate

Slate is engrave only. The laser turns the surface pale grey, so in a slate file black means "engrave" and
comes out light, and everything else stays dark. Slate files have no cut line.

An engrave test grid burned on the slate blanks used for these coasters showed:

- From 158 to 600 mm/s the slate came out equally pale at every power from 10% to 100%. Once the surface is
  marked, more power does not make it paler.
- The cleanest patches were at 33-55% power and 305-453 mm/s. At 158 mm/s the high-power patches began to
  show specks.
- At 10 mm/s the slate yellowed at low power and melted to dark glass from about 55%.

A good starting point from that test is 40% power at 400 mm/s (35% at 300 mm/s sits in the same clean zone)
and 120 lines per cm. 100 lines per cm also gave a solid fill and runs a little faster. Other slate may behave
differently, so test on the back of a blank first.

Because slate goes fully pale so easily, a second, dimmer tone is hard to get by lowering the power: it would
need well under 10%, which has not been tested. The slate designs here are drawn to read in a single tone, and
the two-tone files are extras.

What each slate file in `coasters/` should read after import (the artwork alone, in mm):

| File | Width x height |
| --- | --- |
| `lopers/round_slate.svg`, `lopers/square_slate.svg` | 55.7 x 61.1, 71.1 x 78.0 |
| `baylor/round_slate.svg`, `baylor/square_slate.svg` | 49.5 x 69.5, 62.9 x 74.3 |
| `baylor/round_waco_map_slate.svg`, `baylor/square_waco_map_slate.svg` | 85.9 x 81.1, 86.0 x 85.2 |
| `garden_city/gck_airport_tones.svg` | 93.9 x 88.2 |
| `garden_city_map/garden_city_map_slate.svg`, `garden_city_main_street/gc_main_street_slate.svg` | 86.0 x 86.0 |
| `garden_city_map/garden_city_map_full_slate.svg` | 96.0 x 96.0 |
| `garden_city_fd/gcfd_slate.svg` | 83.4 x 66.9 |
| `garden_city_pd/gcpd_slate.svg` | 79.4 x 79.5 |
| `fury_joshua/fury_joshua_slate.svg` | 87.9 x 87.9 |

### xTool X1 (55 W CO2) notes

- Work area is 615 x 320 mm, so every file here fits, including the six-coaster sheet, the ten-pocket jig and
  the one-board gingerbread kits.
- The CO2 spot is 0.175 mm. The thinnest lines on the wooden map coasters are 0.25-0.32 mm (streams, the
  railway and the residential streets), so they will resolve; engrave at roughly 100-140 lines/cm so adjacent
  passes just overlap.
- For wood, pick the material in xTool Studio (for example 3 mm basswood plywood) and start from its built-in
  settings, then run Studio's material test array on an offcut. A 55 W tube needs low engrave power on thin
  plywood; too much power makes the fine street grid char together.
- Mask the wood with transfer tape before engraving to keep smoke stains off the surface, and seal the finished
  coasters (polyurethane or similar) so drinks do not stain them.

## Kearney, Nebraska map coasters

Ready-to-import SVGs in `coasters/kearney/`, each 100 x 100 mm (about 4 in).

| File | What it is |
| --- | --- |
| `round_engrave.svg` | Round coaster, whole city, engraved streets |
| `square_engrave.svg` | Square coaster, whole city, with coordinates |
| `set4_1_NW` ... `set4_4_SE` `_engrave.svg` | Set of four; pushed together they form one larger map |
| `sheet_set4_*.svg` | The set of four laid out on one 204 x 204 mm sheet (fits a 12 x 12 in board) |
| `sheet_all6_*.svg` | All six coasters on one 308 x 204 mm sheet |
| `*_score.svg` | Same designs with streets as single score lines (much faster, thinner look) |

Regenerate with `python3 tools/make_coasters.py`. Size, map centre, zoom, line widths and text are parameters
in the script. `tools/extract_osm.py` rebuilds `data/kearney_osm.json.gz` from raw OpenStreetMap tiles.

Map data (c) OpenStreetMap contributors, ODbL.

## Lopers logo coasters

In `coasters/lopers/`, each 100 x 100 mm, traced from `assets/lopers_logo.png` (TM marks removed).

| File | What it is |
| --- | --- |
| `round_engrave.svg`, `square_engrave.svg` | Logo engraved dark on bare wood (quick) |
| `round_inverted.svg`, `square_inverted.svg` | Background engraved, logo left as bare wood (bolder, much longer engrave) |
| `round_slate.svg`, `square_slate.svg` | For slate blanks: the logo alone, engrave only, no cut line and no border |

Regenerate, or trace a different logo: `python3 tools/make_logo_coasters.py [logo.png] [output-name]` (needs `pip install potracer pillow numpy scipy`).

The Lopers logo is a University of Nebraska at Kearney trademark: fine for personal gifts, but selling items with it needs a licence from the university.

## Baylor Bears coasters

In `coasters/baylor/`, each 100 x 100 mm: the interlocking BU mark with a "BAYLOR BEARS" caption, in the same
four wood versions as the Lopers set (`round`/`square`, `_engrave`/`_inverted`). The mark comes from
`assets/baylor_logo.svg` (Wikimedia Commons). It is a Baylor University trademark: personal gifts only.

Regenerate with `python3 tools/make_logo_coasters.py assets/baylor_logo.png baylor "BAYLOR BEARS"`.

`round_waco_map.svg` and `square_waco_map.svg` put the BU mark over a street map of downtown Waco (Brazos River,
I-35, the downtown grid and the Baylor campus area), from OpenStreetMap data. Regenerate with
`python3 tools/make_baylor_waco.py`.

Slate blanks: `round_slate.svg`, `square_slate.svg`, `round_waco_map_slate.svg` and `square_waco_map_slate.svg`
are engrave-only (no cut line, no border, wider margin for slate's rough edge). On slate the engraved areas
come out light grey against the dark stone. Centre the artwork on the blank with the camera view.

## Miami Dolphins + skyline coasters

In `coasters/dolphins/`: `round_skyline.svg` and `square_skyline.svg`, each 100 x 100 mm.

The logo's three colours are kept as three separate fills, so that software which lists colours separately can
give each its own engrave power:

| Colour in file | Suggested tone |
| --- | --- |
| Navy `#005778` | Darkest (highest engrave power) |
| Orange `#fc4c02` | Medium |
| Aqua `#008e97` | Lightest |
| Black | Skyline, MIAMI text and border: dark |

xTool Studio did not split fill colours when other files here were imported, so expect the whole design to
arrive as one Engrave object. It then burns in a single tone and the logo still reads: the dolphin is a solid
shape in front of the sun, with the stripe along its belly left as bare wood.

The skyline is a stylised drawing, not a to-scale view. The logo is an NFL / Miami Dolphins trademark: personal gifts only.

Regenerate with `python3 tools/make_dolphins_coasters.py`.

## Garden City Regional Airport (slate)

In `coasters/garden_city/`, all 95 x 95 mm, from `assets/gck_airport_original.webp` with the sign corrected to
DEPARTURES. The picture went through several versions; the solid-tone one is the one to burn.

### The one to burn: solid tones, no hatching

`assets/gck_airport_redraw.png` is a 2880 px three-tone redraw of the picture, and `tools/make_gck_redraw.py`
turns it into the files below. The lettering is set fresh from a real font, the canopy has a single row of
lights, and there are no hatch lines anywhere.

| File | Use |
| --- | --- |
| `gck_airport_tones.svg` | Two solid layers: black = light areas (full engrave power), orange `#ff8000` = mid tone (lower power). Studio brings both in as one Engrave object, and the picture is outlined so that it still reads when everything burns as one tone (`previews/gck_airport_tones_studio_style.png`). |
| `gck_airport_tones_light_only.svg`, `gck_airport_tones_mid_only.svg` | The same two layers as separate files, for giving the mid tone its own power. Four tiny corner dots give both files the same outline, so they line up when given the same position. |
| `gck_airport_tones_LASER.png` | The same picture as a 3-level greyscale bitmap (2400 px, 95 mm) for Studio's Grayscale bitmap mode: darker pixel = more power. |
| `grey_test_strip_LASER.png` | Ten patches, 10-100% black, about 81.6 x 9.6 mm, for finding the grey that gives the mid tone you want. Set it with `MID_GREY` in the script. |

`previews/gck_airport_tones.png` shows the two-tone result aimed for, and the `gck_airport_tones_*` close-ups
show the lights, the sign and the soffit by ARRIVALS.

### Earlier versions

Kept for reference; none of them is needed for a burn.

| File | What it is |
| --- | --- |
| `gck_airport_redraw.svg`, `gck_airport_redraw_LASER.png` | The same redraw with the mid tone as fine 45-degree hatching, in one engrave layer, and as a 3-level bitmap (2400 px, 95 mm, dark = engraved). The hatch lines were not wanted, which led to the solid-tone files above. |
| `gck_airport_cel.svg`, `gck_airport_cel_LASER.png` | Cel-shaded tracing of the original picture: flat light areas, mid tone as diagonal hatching, clean line work, one engrave layer; and the same as a 3-level greyscale bitmap, inverted for slate. Made by `tools/make_gck_cel.py`. |
| `gck_airport_vector.svg` | On/off vector tracing of the original: black shapes are engraved, no dithering needed. Made by `tools/make_gck_vector.py`. |
| `gck_airport_vector_tones.svg`, `gck_airport_4tone_LASER.png` | The grey shading kept as four tone layers in distinct colours (blue `tone1-faint` weakest, then green, orange, and black `tone4-full` strongest), and the same four tones as one greyscale bitmap for a Grayscale engrave mode. Studio did not split the SVG into its four tones. |
| `gck_airport_LASER.png` | The original picture as a dithered bitmap, inverted for slate: dark pixels are engraved and come out light. Import it, check it is 95 x 95 mm, set it to Engrave with a dithered bitmap mode and do not tick any invert option. Made by `tools/make_gck_slate.py`. |
| `gck_airport_preview.png` | How that first version should look on the slate. Not for the laser. |

`previews/gck_airport_laser_simulation.png` simulates the first candidates at laser resolution (0.1 mm line
pitch, 0.175 mm spot). The dithered PNG held up best of those; a "bold" simplified version (third panel, from
`tools/make_gck_bold.py`) lost too much detail and is not shipped.

## Garden City, KS map seal (slate)

`coasters/garden_city_map/garden_city_map_slate.svg` - 86 mm seal on a 100 mm sheet, engrave only, one black
layer: GARDEN CITY, KS over NEIGHBORHOOD & DEVELOPMENT SERVICES around a street map 8 km across. Bold solid
main roads (0.44 to 0.85 mm, their slip roads from 0.34 mm) lie over a fine street grid drawn 0.2 mm wide,
about as fine as the 0.175 mm spot can draw, so the grid reads as a lighter texture under the main roads. Gaps
between streets narrower than 0.26 mm are closed up, because a dark gap that fine does not survive on slate.
The river is drawn and the railway is left out. Real OpenStreetMap streets (`data/garden_city_osm.json.gz`),
lettering on arcs converted to paths. Built by `tools/make_garden_city_map.py`.

`garden_city_map_full_slate.svg` is the same city as an edge-to-edge street map with no lettering: 96 mm square,
7.8 km across, bold solid main roads over a street grid drawn 0.3 mm wide, dashed railway.

Map data (c) OpenStreetMap contributors.

## Garden City Main Street seal (slate)

`coasters/garden_city_main_street/gc_main_street_slate.svg` - the same lettered 86 mm seal as the map coaster,
with a view up Main Street in the centre in place of the map: the street and its centre line, the trees and
traffic signals, the grain elevator, and the Windsor Hotel with its THE WINDSOR 1887 mural. Engrave only, one
black layer, 100 mm sheet.

The centre is traced from `assets/gc_main_street_lineart.png`, a two-tone redraw of
`assets/gc_main_street_photo.jpg`, and cleaned up for slate: light lines thinner than 0.26 mm and dark gaps
thinner than 0.28 mm are thickened. The mural is drawn fresh rather than traced, so that its lettering stays
legible at coaster size; it uses the Sancreek typeface in `assets/fonts/` (SIL Open Font License).
`assets/gc_main_street_lineart_alt.png` is a second redraw that was not used. Built by
`tools/make_garden_city_main_street.py`.

`previews/gc_main_street_slate.png` shows the whole coaster, with close-ups of the mural and the street beside it.

## Garden City Fire Department badge (slate)

`tools/make_gcfd.py` traces the mock-up (`assets/gcfd_mockup.png`) into solid shapes with no hatching;
the axes are redrawn as clean outlines and the arm panels carry the optional mid tone. Files in `coasters/garden_city_fd/`:

- `gcfd_slate.svg` – one engrave layer, light parts only. The safe single-pass file.
- `gcfd_tones_LASER.png` – greyscale bitmap with a mid tone inside the cross arms (Grayscale mode).
- `gcfd_light_only.svg` / `gcfd_mid_only.svg` – the two tones as separate files with corner dots for alignment.

## Garden City Police badge (slate)

`tools/make_gcpd.py` builds `coasters/garden_city_pd/` from the mock-up in `assets/gcpd_mockup.png`.
The eagle, rays, laurel and shield are traced; the rings, stars, banner tabs and all lettering are
redrawn clean, with the motto re-set so HONOR sits on the centre line.

- `gcpd_slate.svg` - one engrave layer, 95 mm square. The file to burn.
- `gcpd_LASER.png` - the same design as a bitmap (black = engrave).

## Fury v Joshua medallion (slate)

`coasters/fury_joshua/fury_joshua_slate.svg` - an 87.9 mm round medallion on a 100 mm sheet, engrave only, one
black layer: TYSON FURY on an arc over the two boxers face to face, VS between them, ANTHONY JOSHUA on a ribbon,
and a boxing ring between laurels below.

The artwork is `assets/fury_joshua_revised_slate.svg`, a one-tone tracing that came ready for slate.
`tools/make_fury_joshua.py` changes nothing in the drawing: it rewrites the outline in millimetres at the size it
was drawn and centres it on the sheet. On a 4 in coaster the medallion leaves about 7 mm of bare slate all round.

It has not been burned yet. `previews/fury_joshua_burn_estimate.png` puts the drawing next to a simulation of
the burn (0.175 mm spot, 120 lines per cm), which suggests:

- The lettering, the ribbon, the border rings, the laurels, the stars and the boxing ring are bold and stay crisp.
- Both figures stay recognisable: outlines, gloves, beards, ears, eyes and brows.
- The fine dotted and hatched shading is 0.1 to 0.2 mm across, at or below the size of the spot, so most of it
  drops out. Skin comes out flatter and more poster-like, and the rays partly merge near the centre.

Two cleaned-up versions were tried (tiny dots removed, thin lines thickened). Neither kept more of the faces
than the drawing as it is, so the file is left as drawn. Burn it at the usual slate settings.

The medallion names and shows two real boxers: fine for a personal gift, but selling items with it needs their
permission.

## Coaster jig (4 x 4 in)

`jigs/coaster_4x4_jig_10up.svg` (582.5 x 240.2 mm, 10 pockets), `_4up.svg` and `_1up.svg`, made by `tools/make_jig.py [coaster_mm] [clearance_mm]`.
Pockets are 102.1 mm (101.6 mm coaster + 0.5 mm clearance) on a 114.1 mm pitch, first pocket 12 mm in from the top-left corner. Red = cut, blue = corner mark.
The `_wide` versions (8-up 504.4 x 276.2 mm, 4-up, 1-up) have a 30 mm outer border, to leave room for the ArUco codes xTool Studio adds itself in jig mode.

## Modular gingerbread village

Concept render and kit description in `gingerbread/`; cut files for the core cottage in `gingerbread/cut/`, and
for a smaller cottage with 26 yard slots and 60 plug-in Christmas decorations in `gingerbread/mini/`, on two
300 x 300 mm sheets (`mini_sheet_1_house_and_wall_brackets.svg` and `mini_sheet_2_decorations.svg`). Each kit
also comes as one file that cuts all of it in a single job: `gingerbread/cut/cottage_whole_kit_one_board.svg` and
`gingerbread/mini/mini_whole_kit_one_board.svg`. `gingerbread/README.md` has the details.

## Regenerating the files

Every file is written by a script in `tools/`, so a size, a word or a line width can be changed and the file
rebuilt. Run them from the repository root.

| Script | Writes |
| --- | --- |
| `make_coasters.py` | `coasters/kearney/` |
| `make_logo_coasters.py [logo.png] [name] [caption]` | Logo coasters; with no arguments, the Lopers set |
| `make_baylor_waco.py` | The four Waco map coasters in `coasters/baylor/` |
| `make_dolphins_coasters.py` | `coasters/dolphins/` |
| `make_gck_redraw.py` | The airport files to burn and the hatched redraw (`make_gck_redraw.py tones` writes the solid-tone files only) |
| `make_gck_slate.py`, `make_gck_vector.py`, `make_gck_cel.py`, `make_gck_bold.py` | The earlier airport versions and the laser simulation |
| `make_garden_city_map.py` | `coasters/garden_city_map/` |
| `make_garden_city_main_street.py` | `coasters/garden_city_main_street/` |
| `make_gcfd.py`, `make_gcpd.py` | The two badges |
| `make_fury_joshua.py` | `coasters/fury_joshua/` |
| `make_jig.py [coaster_mm] [clearance_mm] [wide_border_mm]` | `jigs/` |
| `gingerbread_concept.py`, `make_gingerbread_cottage.py`, `make_gingerbread_mini.py` | `gingerbread/` |
| `render_preview.js` | The wood-look pictures in `previews/` (run with `node`) |
| `render_slate_preview.js <svg> <out.png> [zoom.png]` | A slate-look picture of one engrave file (run with `node`) |

    pip install shapely fonttools numpy pillow scipy potracer opencv-python-headless
    python3 tools/make_coasters.py     # for example: rewrites coasters/kearney/*.svg
    node tools/render_preview.js       # needs playwright

The scripts read the Inter and Liberation fonts from the usual Linux font folders (`/usr/share/fonts/...`);
all lettering is converted to outlines, so the finished files need no fonts.
