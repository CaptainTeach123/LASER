# Laser gift files

## Kearney, Nebraska map coasters

Ready-to-import SVGs in `coasters/kearney/`, each 100 x 100 mm (about 4 in). Previews are in `previews/`.

| File | What it is |
| --- | --- |
| `round_engrave.svg` | Round coaster, whole city, engraved streets |
| `square_engrave.svg` | Square coaster, whole city, with coordinates |
| `set4_1_NW` ... `set4_4_SE` `_engrave.svg` | Set of four; pushed together they form one larger map |
| `sheet_set4_*.svg` | The set of four laid out on one 204 x 204 mm sheet (fits a 12 x 12 in board) |
| `sheet_all6_*.svg` | All six coasters on one 308 x 204 mm sheet |
| `*_score.svg` | Same designs with streets as single score lines (much faster, thinner look) |

## Lopers logo coasters

In `coasters/lopers/`, each 100 x 100 mm, traced from `assets/lopers_logo.png` (TM marks removed).

| File | What it is |
| --- | --- |
| `round_engrave.svg`, `square_engrave.svg` | Logo engraved dark on bare wood (quick) |
| `round_inverted.svg`, `square_inverted.svg` | Background engraved, logo left as bare wood (bolder, much longer engrave) |

Regenerate, or trace a different logo: `python3 tools/make_logo_coasters.py [logo.png] [output-name]` (needs `pip install potracer pillow numpy scipy`).

The Lopers logo is a University of Nebraska at Kearney trademark: fine for personal gifts, but selling items with it needs a licence from the university.

## Baylor Bears coasters

In `coasters/baylor/`, each 100 x 100 mm: the interlocking BU mark with a "BAYLOR BEARS" caption, in the same
four versions as the Lopers set (`round`/`square`, `_engrave`/`_inverted`). The mark comes from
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

The logo's three colours are kept as three separate engrave layers so each can get its own power:

| Colour in file | Suggested tone |
| --- | --- |
| Navy `#005778` | Darkest (highest engrave power) |
| Orange `#fc4c02` | Medium |
| Aqua `#008e97` | Lightest |
| Black | Skyline, MIAMI text and border: dark |

Giving all layers the same setting also works; the dolphin then burns as a single-tone silhouette.
The skyline is a stylised drawing, not a to-scale view. The logo is an NFL / Miami Dolphins trademark: personal gifts only.

Regenerate with `python3 tools/make_dolphins_coasters.py`.

### Layers (by colour)

| Colour | Operation |
| --- | --- |
| Black fill | Engrave |
| Blue line (score files only) | Score |
| Red line | Cut (the coaster outline) |

Getting a file into xTool Studio:

1. Download the files to the computer that runs xTool Studio (on GitHub: Code > Download ZIP, then unzip).
2. Open xTool Studio, connect the X1 and start a new project.
3. Import the `.svg` (the Image / import button on the left toolbar, or drag the file onto the canvas).
4. Check the size reads 100 x 100 mm. If not, lock the aspect ratio and type 100.
5. Click a black shape and set it to Engrave; click the red outline and set it to Cut (blue lines: Score).
   Shapes of one colour can be selected together and given one setting.
6. Choose the material so Studio fills in power and speed, place the design on the camera view, then Process.

In short: import the SVG, select the black shapes and set them to Engrave, the red outline to Cut
(and blue to Score). Engrave first, cut last. Check the imported size is 100 mm; if not, scale with the aspect ratio locked.

For pre-made blanks (slate, cork, bamboo rounds), delete the red outline and centre the artwork on the blank.

### xTool X1 (55 W CO2) notes

- Work area is 615 x 320 mm, so every file here fits, including the six-coaster sheet.
- The CO2 spot is 0.175 mm. The thinnest street lines are 0.3 mm, so they will resolve; engrave at roughly
  100-140 lines/cm so adjacent passes just overlap.
- Pick the material in xTool Studio (for example 3 mm basswood plywood) and start from its built-in settings,
  then run Studio's material test array on an offcut. A 55 W tube needs low engrave power on thin plywood;
  too much power makes the fine street grid char together.
- Mask the wood with transfer tape before engraving to keep smoke stains off the surface, and seal the finished
  coasters (polyurethane or similar) so drinks do not stain them.

### Regenerating or changing the design

    pip install shapely fonttools
    python3 tools/make_coasters.py     # rewrites coasters/kearney/*.svg
    node tools/render_preview.js       # rewrites previews/*.png (needs playwright)

Size, map centre, zoom, line widths and text are parameters in `tools/make_coasters.py`.
`tools/extract_osm.py` rebuilds `data/kearney_osm.json.gz` from raw OpenStreetMap tiles.

Map data (c) OpenStreetMap contributors, ODbL.

## Modular gingerbread village

Concept render and kit description in `gingerbread/`; cut files for the core cottage in `gingerbread/cut/`, and
for a smaller cottage with 26 yard slots and 60 plug-in decorations in `gingerbread/mini/`. The smaller kit also
comes as one file that cuts all of it in a single job: `gingerbread/mini/mini_whole_kit_one_board.svg`.

## Garden City Regional Airport slate coaster

In `coasters/garden_city/`, made from `assets/gck_airport_original.webp` with the sign corrected to DEPARTURES.

| File | Use |
| --- | --- |
| `gck_airport_LASER.png` | Import this one. Inverted for slate: dark pixels are engraved and come out light. 95 x 95 mm. |
| `gck_airport_vector.svg` | Vector version: black shapes are engraved. Pure on/off line art, no dithering needed. 95 x 95 mm. Made by `tools/make_gck_vector.py`. |
| `gck_airport_vector_tones.svg` | Vector with the grey shading kept: four tone layers in distinct colours. Give each its own engrave power: blue (`tone1-faint`) weakest, then green, orange, and black (`tone4-full`) strongest. |
| `gck_airport_4tone_LASER.png` | The same four tones as one greyscale bitmap, for a power-modulated grayscale engrave mode (no layers needed). |
| `gck_airport_cel.svg` | Cel-shaded vector: flat light areas, mid tone as diagonal hatching, clean line work. One engrave layer, one power setting. Made by `tools/make_gck_cel.py`. |
| `gck_airport_cel_LASER.png` | The cel-shaded picture as a 3-level greyscale bitmap (inverted for slate), for a grayscale or dither engrave mode. |
| `gck_airport_preview.png` | How the result should look on the slate. Not for the laser. |

In xTool Studio: import the PNG, check it is 95 x 95 mm, set it to Engrave with a dithered bitmap mode
(slate only marks or does not mark, so shading has to come from dots), and do not tick any invert option.
Regenerate with `python3 tools/make_gck_slate.py`.

`previews/gck_airport_laser_simulation.png` simulates the candidates at laser resolution (0.1 mm line pitch,
0.175 mm spot). The dithered PNG holds up best; a "bold" simplified version (third panel, from
`tools/make_gck_bold.py`) lost too much detail and is not shipped.

### Garden City airport: clean redraw (recommended)

`assets/gck_airport_redraw.png` is a 2880 px three-tone redraw of the picture. `tools/make_gck_redraw.py` turns it into:

- `coasters/garden_city/gck_airport_redraw.svg` - single engrave layer, mid tone as fine 45-degree hatching, sign panel solid.
- `coasters/garden_city/gck_airport_redraw_LASER.png` - 3-level bitmap (2400 px, 95 mm), dark = engraved.

## Coaster jig (4 x 4 in)

`jigs/coaster_4x4_jig_10up.svg` (582.5 x 240.2 mm, 10 pockets), `_4up.svg` and `_1up.svg`, made by `tools/make_jig.py [coaster_mm] [clearance_mm]`.
Pockets are 102.1 mm (101.6 mm coaster + 0.5 mm clearance) on a 114.1 mm pitch, first pocket 12 mm in from the top-left corner. Red = cut, blue = corner mark.
The `_wide` versions (8-up 504.4 x 276.2 mm, 4-up, 1-up) have a 30 mm outer border, to leave room for the ArUco codes xTool Studio adds itself in jig mode.

## Garden City, KS map seal (slate)

`coasters/garden_city_map/garden_city_map_slate.svg` - 86 mm seal on a 100 mm sheet, engrave only, one black layer. Drawn to slate limits (no line under 0.28 mm,
no dark gap under 0.26 mm, bold solid main roads over a fine street grid, 8 km across). Real OpenStreetMap streets
(`data/garden_city_osm.json.gz`), lettering on arcs converted to paths. Built by `tools/make_garden_city_map.py`.
`garden_city_map_full_slate.svg` is the same city as an edge-to-edge street map with no lettering: 96 mm square,
7.8 km across, bold solid main roads over a fine street grid, dashed railway.
Map data (c) OpenStreetMap contributors.

### Garden City airport without hatching

`coasters/garden_city/gck_airport_tones.svg` has two solid layers and no hatch lines: black = light areas (full engrave power),
orange `#ff8000` = mid tone (engrave at lower power). `_light_only` and `_mid_only` are the same layers as separate files.
`gck_airport_tones_LASER.png` is the same picture as a 3-level greyscale bitmap (2400 px, 95 mm) for xTool Studio's Grayscale
bitmap mode: darker pixel = more power. `grey_test_strip_LASER.png` (ten patches, 10-100% black, about 81.6 x 9.6 mm) is for
finding the grey that gives the mid tone you want; set it with `MID_GREY` in `tools/make_gck_redraw.py`.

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
