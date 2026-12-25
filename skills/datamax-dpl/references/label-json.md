# Label JSON: fonts, QR Codes and overlapping fields

A page of this skill: `SKILL.md`, one folder up, has the workflow and the index of these pages.

## Fonts

- Fonts 0-8 are fixed bitmaps scaled by `width_multiplier`/`height_multiplier`; 3-6 print
  capitals only. Font 9 needs `points`. Umlauts work in fonts 1, 2 and 9, capital umlauts and
  sharp s also in 3-6; the euro sign in none.
- Font 9 is CG Triumvirate Bold, proportional: `W` is about three times as wide as `i`. Its widths
  are not in the manual. The capitals, the digits, `,` `-` `.` `/` and the space are measured on
  paper (Allegro 2, at 12, 18, 24 and 30 pt; other sizes scale the nearest, unverified): a
  right-aligned line of them ends within about 0.35 mm of `x` there. Other characters (lower case,
  other punctuation, umlauts) take Helvetica-Bold's widths, unverified: lines of them printed 9%
  narrower to 22% wider than predicted, so check such a line on paper (method:
  printer-controls-and-calibration.md, "Checking where font 9 text ends, on paper"), as any font 9
  line at 6-10, 14, 36 or 48 pt or on another model. Widths are taken at the point size the model
  prints (the nearest one after `font_size_substituted`). Fonts 0-8 are measured exactly by their
  cells (confirmed on paper).
- An Allegro 2 prints font 9 2 dots (0.25 mm) right of its record at 30 pt (none at 12-24 pt;
  36 and 48 pt assumed 2, unverified), so `allegro-2` writes every upright font 9 field,
  left-aligned too, that much further left and its glyphs land at `x`. At 30 pt and up that leaves
  a left-aligned field with `x` below about 0.1251 mm, one dot (0.1189 mm at `scale_across` 0.95,
  0.1314 mm at 1.05; with no `offset_across`) no column for the record: it is written at column 0
  and prints up to 0.25 mm right of `x` WITHOUT a finding (a deliberate exception: every other
  fallback is reported). A centred or right-aligned line whose record would start left of the
  first dot is refused (`text_past_left_edge` names the move).
- `"align": "right"` puts a `text` field's line END at `x` (`"center"` its middle; `"left"` is the
  default): DPL has no justification, so the field is moved back by the measured width, per record
  after `{name}` is filled, rounded to the job's DPL unit (2 dots on an Allegro 2). A quantity
  ending 5 mm from the right edge of a 100 mm label:

  ```json
  {"type": "text", "x": 95, "y": 40, "text": "{qty} STK", "font": 9, "points": 30, "align": "right"}
  ```

  Refused: a line that would start left of the label (`text_past_left_edge`, exit 1 from `validate`
  and `render`; `preview` reports no findings and draws the line at the label's edge), and an
  aligned field that is rotated or has a `counter`, a `font_id`, or in font 9 a `width_multiplier`
  (the label JSON is invalid: every command reading it exits 2); a left-aligned field takes all
  of them. Font 9 alignment is as good as the widths behind it: measured capitals and digits end
  within about 0.35 mm of `x` on an Allegro 2, other characters may not; print one label and check
  how far each line ends from `x` before relying on it to the dot.

## QR Codes

- `{"type": "qr", "x": 3, "y": 3, "data": "{url}", "error": "M", "module_dots": 3, "quiet_zone": 4}`
  (defaults shown; `x`/`y` is the quiet zone's lower-left corner; no rotation). No model has a QR
  record, so it is downloaded as an image; the Prodigy and Prodigy Plus refuse it with
  `image_module_unknown` until `image_module` names the module fitted. Refused:
  `qr_data_too_long`, `qr_past_print_width`; warning `qr_dot_size_not_one` (a `dot_size` other than
  1x1). `module_dots` is printer dots per module, `quiet_zone` modules on every side. Versions 1-40
  all work and the smallest that holds the data is used; there is no version key. At 203 dpi (8
  dots per mm) and level `M`, symbol alone: V10 holds 213 bytes, 21.5 mm at 3 dots or 28.5 mm at 4;
  V20 holds 666 bytes, 36.5 mm or 48.5 mm; V40 holds 2331 bytes, 66.5 mm or 88.5 mm. The default
  quiet zone adds 3 mm in total to the width and to the height at 3 dots, 4 mm at 4 dots. Text is
  UTF-8, so `ä` takes 2 bytes and `€` 3. On an Allegro 2 one phone read V13 at 3 dots and codes up
  to V20 at 4 dots fine and struggled with V29 at 3 dots and V40 at 2 dots; that is one phone, not
  a limit, so test denser codes with the real reader. A code taller than the label gets
  `element_past_label_edge`, a warning (an error under `--policy strict`), and prints past the
  edge. `"micro": true` allows a Micro QR where the
  data fits one (else a full code), `"boost_error": true` raises the level where the version has
  room; both default `false`. More sizes:
  <https://github.com/bitranox/datamax-dpl/blob/HEAD/docs/label-spec.md>.
- To keep a QR Code the same printed size when the data length varies: the symbol is
  `(17 + 4 x version)` modules of `module_dots` dots each, and the version grows with the data.
  Measured with the preview at level `M`, byte data (lower case, URLs): up to 14 bytes version 1,
  15-26 version 2, 27-42 version 3, 43-62 version 4 (digits and upper case pack tighter and stay
  smaller longer). At 203 dpi, symbol alone (the quiet zone adds `quiet_zone` modules on each
  side): V1 at 9 dots, the most `module_dots` takes, is 23.6 mm, V2 at 8 dots 25.0 mm, V3 at 7
  dots 25.4 mm and V4 at 6 dots 24.8 mm. There is no version key, so keep one QR element per
  `module_dots` and let the caller pick the one whose version range fits the value: one label file
  per module size, identical but for that QR element, each record rendered with the file that
  fits. Two QR elements in one label cannot take turns: a `{name}` filled with an empty value is
  refused (`data` needs at least one character).

## Overlapping fields

- Overlapping fields combine by the label's `attribute` (1 XOR, 2 transparent, 3 opaque; a text
  field's own `attribute` overrides it; XOR when unset). Models without the `A` command
  (`allegro`, `allegro-2`, `prodigy`, `prodigy-152`, `prodigy-plus`, `prodigy-plus-152`,
  `generic`) always XOR: dots two fields share print WHITE, so a box over an image of the same
  size shows only what differs. `preview` draws whichever applies; `validate` reports an overlap
  only for `"attribute": 2` on a model without `A` (below), so look at the preview.
- There, `"attribute": 2` merges overlapping lines, boxes, circles, polygons, QR Codes and images
  with a `bitmap` into one downloaded image (`transparency_emulated`; it counts against the image
  memory budget); so does a stored image (an `image` without `bitmap`) whose name another element
  downloads, as that bitmap. Text, barcodes and other stored images cannot be merged and still XOR
  (`transparency_not_emulated`). `strict` refuses both.
  Unverified on paper; otherwise keep fields apart.
