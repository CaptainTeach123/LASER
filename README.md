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

## Garden City Regional Airport slate coaster

In `coasters/gck/`, a 100 x 100 mm raster engrave made from `assets/gck_airport_render.webp`. The rendering spelled
the right-hand banner "DEPAITURES"; `tools/fix_gck_spelling.py` repaints it as "DEPARTURES" first.
(preview: `previews/gck_slate_coaster.png`, greyscale on the left, dithered on the right).

| File | What it is |
| --- | --- |
| `gck_engrave.png` | Greyscale image, 1200 px (about 305 dpi). Use this one; let xTool Studio do the dithering. |
| `gck_dither.png` | Already dithered to black and white at 100 lines/cm (1000 px). Only use it at exactly 100 x 100 mm and 100 lines/cm. |
| `gck_engrave.svg` | The greyscale image wrapped at 100 x 100 mm, if Studio will not take the PNG size. |

The file is a negative: the laser turns slate light, and Studio burns dark pixels, so the light parts of the picture are
dark in the file. Do not invert it in Studio. Import, set the size to 100 x 100 mm, choose Engrave with a bitmap mode
(Grayscale or Jarvis/Floyd dithering), pick the slate material preset and test on the back of a coaster first.
Slate needs little power; too much makes the marks go brown and glassy.

Regenerate, or convert another rendering: `python3 tools/make_slate_engraving.py [image] [name] [x0 y0 x1 y1]`
(the four numbers crop the artwork out of the picture).

## Garden City Fire Department slate coaster

In `coasters/gcfd/`, rebuilt as clean artwork from `assets/gcfd_render.webp` (preview: `previews/gcfd_slate_coaster.png`).

| File | What it is |
| --- | --- |
| `gcfd_engrave.svg` | Vector, 100 x 100 mm. Black = engrave at full slate power. Grey `#808080` = the shaded panels inside the badge: engrave lighter (about a third of the power), or delete the layer to leave them bare. |
| `gcfd_engrave.png` | The same as a greyscale bitmap, dark = lasered. |

As with the airport file, this is a negative for slate; do not invert it. The badge is the fire department's emblem:
fine for gifts to the department, but ask before selling items with it.
Regenerate with `python3 tools/make_slate_logo.py gcfd` (needs `pip install potracer scipy`).

## Garden City Police slate coaster

In `coasters/gcpd/`, rebuilt the same way from `assets/gcpd_render.webp` (preview: `previews/gcpd_slate_coaster.png`).
`gcpd_engrave.svg` is a single black engrave layer, 100 x 100 mm with the seal 88 mm across; `gcpd_engrave.png` is the
same as a bitmap. The feather lines are 0.2 to 0.3 mm wide, so engrave at 120 lines/cm or finer. It is a negative for
slate; do not invert it. The seal is the police department's emblem: fine for gifts to the department, but ask before
selling items with it. Regenerate with `python3 tools/make_slate_logo.py gcpd` (takes about a minute).

## Garden City Municipal Court slate coaster

In `coasters/gccourt/`, from `assets/gccourt_render.webp` (preview: `previews/gccourt_slate_coaster.png`): the same
kind of files as the police coaster (`gccourt_engrave.svg`, one black engrave layer, and `gccourt_engrave.png`), with
the same notes on fine lines, not inverting, and asking before selling. The two side banners fade to grey in the
rendering; only their bright ends are kept. Regenerate with `python3 tools/make_slate_logo.py gccourt`.

## Garden City Neighborhood & Development Services slate coaster

In `coasters/gcnds/`, from `assets/gcnds_render.webp` (preview: `previews/gcnds_slate_coaster.png`):
`gcnds_engrave.svg` (one black engrave layer, 100 x 100 mm, seal 91 mm across) and `gcnds_engrave.png`.
The street lines are about 0.15 to 0.2 mm wide: engrave at 140 lines/cm or finer and test first. The grey block
shading of the rendering is dropped, leaving streets, river and lettering. The map is the rendering's drawing, not
survey data. Regenerate with `python3 tools/make_slate_logo.py gcnds` (about four minutes).

## Vintage gas pump layered wall art

In `layered/gas_pump/`: five layers of 3 mm plywood, 259 x 290 mm assembled, built from `assets/gas_pump_render.webp`.
`previews/gas_pump_layers.png` shows the rendering beside a simulation of the painted, engraved stack.
Each layer is one 300 x 300 mm sheet with its pieces already in their assembled positions.

| File | Pieces |
| --- | --- |
| `layer1_backer.svg` | The backing silhouette everything is glued to |
| `layer2_sky_and_dunes.svg` | One disc cut into 34 sky and dune pieces, traced from the colours of the rendering |
| `layer3_ring_sun_pump.svg` | Frame ring, sun, pump body |
| `layer4_clouds_panels_hose.svg` | Five clouds, sand mound, meter panel, window frame, lamp bezel, hose |
| `layer5_plinth_grass_nozzle.svg` | Pump plinth, three grass tufts, nozzle, lamp lens |

Layers 2 to 5 also carry a greyscale engraving lifted from the rendering: rust, chipped paint, screws, sand ripples and
grain. It is embedded in each SVG and saved beside it as `*_engrave.png` (same 300 x 300 mm canvas, so it lines up when
both are placed at the same position). The engraving only covers what stays visible once the layers are stacked.

In xTool Studio: image = Engrave (bitmap, greyscale or dithered), black shapes = Engrave (the lettering), blue = Score,
red = Cut. Engrave first, cut last. To colour it, use thin washes or stains so the engraving shows through, or paint
first, let it dry, then engrave through the paint. Glue layer by layer from the back.
The rendering is about 108 dpi at this size, so the engraved texture is soft, not razor sharp.
Regenerate with `python3 tools/make_gas_pump_layers.py` (needs `pip install shapely fonttools scipy`).

## Modular gingerbread village

Cut files for a modular, interlocking gingerbread house kit are in `gingerbread/kit/` (19 sheets, 300 x 300 mm,
3 mm plywood). See `gingerbread/README.md` for the parts, recipes and cutting steps.
