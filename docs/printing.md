# Printing

How a job reaches the printer, how to correct printed lengths, where a label stops after printing,
and how to print a label longer than one format. The commands and their options are on the
[command line page](usage.md); every `[printer]` key is in [CONFIG.md](../CONFIG.md).

## Printer URIs

`--printer` (or `[printer] uri` in the configuration) says where the job goes:

| URI                                                                               | Channel                                                                                       |
|-----------------------------------------------------------------------------------|-----------------------------------------------------------------------------------------------|
| `tcp://HOST:PORT`                                                                 | Raw socket; the port defaults to 9100. Can read answers.                                      |
| `serial:///dev/ttyS0?baud=9600&parity=N&bytesize=8&stopbits=1&rtscts=0&xonxoff=0` | Serial port (`serial://COM3?...` on Windows); every parameter is optional. Can read answers.  |
| `device:///dev/usb/lp0`                                                           | A device file, write only.                                                                    |
| `file:PATH` or `file:///abs/path`                                                 | Appends the job to a file.                                                                    |
| `-`                                                                               | Writes the job to standard output; what the command says goes to stderr. `--json` refuses it. |

`--timeout` bounds connecting and each piece of a job. On POSIX that covers `device:` and `file:`
too, and a FIFO nobody reads is refused at once. A write to `device:` or `file:` on Windows, and to
`-` everywhere, takes as long as the far end takes: no timeout applies there.

`status`, `detect` and `memory` need a channel that can read the printer's answer (tcp or serial).
`status` and `memory` keep trying for `[printer] status_wait` seconds (default 30) while a print
server is still busy with an earlier job: a connection that took no request (refused, timed out
while connecting, or closed before answering) is tried again on a new one, and a silent one is read
until the wait ends, never asked twice. `--timeout` sets that whole wait instead. A printer that
refuses every connection, such as one asked on a mistyped port, therefore takes the whole wait to
report.
Within one connection's opening a refused tcp connect is tried again every `[printer]
refused_connect_retry_interval` seconds (0.25) for up to `refused_connect_wait` seconds (3, never
longer than `--timeout`): a print server refuses the next connection for a moment after it closed
one.
A job goes out in pieces of `[printer] send_chunk_bytes` (default 1024, at most 65536), and
`--timeout` bounds each piece, not the whole job: it fires when one piece is not taken in time. A
piece needs its size over the line's speed, about 1.07 s for 1024 bytes at 9600 baud (about 960
bytes/s), so with a timeout well above that it fires only when the printer stops taking data,
however long the whole job takes.
A print server can take the whole job at once and pass it on at the line's speed; a SerComm PS301
then lost the next connection's data, a `status` asked right after the job included, until it was
restarted. So a tcp connection waits before it closes until the bytes written since the printer last
answered could have crossed the line: their count over `[printer] link_bytes_per_second` (960, 9600
baud 8N1) plus `link_drain_margin` seconds (0.25). A 10 KB job therefore holds `print` about 11 s after
the last byte went out. Set `link_bytes_per_second` to the line's speed, or to 0 for a network
printer with no serial line behind it.

Before each label no clear precedes, `print` may spend up to `[printer] stored_names_wait` seconds
(30), plus the 1 s of silence that ends the printer's answer (`directory_idle`), reading the printer's stored image
names; a `--data` batch of more than one such label needs a tcp or serial printer
(`batch_image_names_unread`), unless the clear after each label (`[printer] clear_graphics_after`)
reaches the module. On a two-way link `print` sends a label's image downloads first and its format
only once the printer lists every one of them, clearing and uploading again, then uploading the
images halved, before refusing the label (`[printer] upload_check_rounds`, see
[CONFIG.md](../CONFIG.md)). There the model's own image memory budget is left out, so images `validate`
reports halved go at full size unless the printer did not store them (`image_budget_skipped`), and a
job whose images go to the default module `C`, which no directory lists, is refused before anything
is sent. Before the first label of a two-way job `print` reads the printer's status once, for up to
`[printer] reset_check_wait` seconds (3): on a reported reset one calibration label goes first
(`printer_reset_calibrated`), see [CONFIG.md](../CONFIG.md).

`reset`, `cancel`, `pause`, `feed` and `cut` send single printer commands. `feed` turns the cutter
off first (`<STX>V0`) where a label's job would send `<STX>V` (`cutter` `yes` or `no` on a model
whose job sets it), so the feed does not cut.

`memory` lists what the printer's memory modules hold and how many bytes each has free
(`<STX>W`); `--kind` picks `graphic` (the default), `font`, `format` or `all`:

```bash
datamax-dpl memory --kind graphic --printer tcp://192.0.2.60:9100
```

```text
graphic:
  module A: 49083 bytes free
  module B: 257919 bytes free
    DtLbYG5m
    CAM
```

`--printer` also takes the NAME of a printer configured in a `[printers.<name>]` section, which
then supplies its model, address, label size and scale factors ([CONFIG.md](../CONFIG.md)).

## Calibrating a printer

Printed lengths differ a little from nominal, per printer: an Allegro 2 printed 0.977 of nominal
along the feed before calibration (its model default, after one calibration round, is 0.976). Two calibration labels measure it:

```bash
datamax-dpl calibrate print --printer lager          # frame across, bar along the feed
datamax-dpl calibrate set --printer lager --across 95.6 --along 195.4
datamax-dpl calibrate set --printer lager --top 1.8 --bottom 2.3   # borders around the frame
```

Measure the across label's frame from outside edge to outside edge (it stands 2 mm in from every
edge, so it is 96 mm on a 100 mm label) and the along bar on the liner (it runs over several
labels). `calibrate set` computes the new `scale_across` / `scale_along`
(old factor x measured / nominal) and writes it into that printer's section of the user
configuration. The across label also states the border to expect on every side (2 mm); measure
the borders on opposite sides and pass them in pairs (`--top`/`--bottom`, `--left`/`--right`):
`calibrate set` stores `offset_along` / `offset_across`, millimetres every field is moved so the
print sits centred, independent of the tear-off position. Print again to confirm. Fonts and images
sized in printer dots are not scaled.

`calibrate print --axis across` or `--axis along` prints one of the two labels (default `both`).
`--width` and `--height` give the label size in mm (default the printer's `label_width` and
`label_height`); both labels need the width, the across label the height too.

The along bar is the longest one format holds at the printer's current calibration, in whole
10 mm and at most 200 mm (190 mm on an Allegro 2 at its 0.976 default, where a 200 mm bar needs
row 1653, past the Allegro 2's limit of 1648), and `calibrate set` measures against that same
length, so the new factor is computed against the length printed; where a format limit applies,
`calibrate set` works that length out from `label_width` or `--width`, as `calibrate print`
built the label. `--along-length` sets another; one longer than a format holds is refused
(`format_past_max_length`) with the longest that fits named. Pass the length you printed to
`calibrate set` as well. `calibrate print` names the bar length it drew (`along_length_mm` in
`--json`), and when `calibrate set` would measure against another length (a `--model` or other
render option changed it), its output says which `--along-length` to pass.

Where nothing is configured, a model's measured defaults apply: the `allegro-2` profile prints with
`scale_along` 0.976, `offset_along` -0.25 mm, a 66.8 mm tear-off stop, and, measured with a
cutter, a 76.8 mm cutter stop and a 25.4 mm joined stop; every other model prints nominal.
The result names each default it used (`model_defaults_applied`); `calibrate print` prints with
them and `calibrate set` starts from them. Any key you set, even `scale_along = 1.0`, wins.

The stop positions are configured beside the calibration; which one a job sends is in
[Where the label stops](#where-the-label-stops).

## Where the label stops

After printing, the printer feeds the label to a stop position: the tear-off edge, the cutter, or
where it is presented for removal. The job's stop position (`<STX>f`) comes from the first of
these that applies:

1. The label's `stop_position`, in the label's unit, sent as `<STX>f` and corrected by the
   printer's `scale_along` like every length on the label. It wins over every configured stop,
   in a job that cuts too, and over the label's own `present_distance` on a model without
   `<STX>Kf`. `"stop_position": "printer"` wins the same way but sends no `<STX>f`: the printer
   keeps its own setting.
2. On a model with `<STX>f` but no `<STX>Kf`, the label's `present_distance`, sent as the label's
   stop position when the label sets no `stop_position` (`present_distance_unsupported`: it is
   then measured from the sensor rather than from the next label).
3. A configured stop: `[printer] cutter_stop_position` for a job that cuts (the label has `cut`,
   `[printer] cut_every` gives it one, or it is the last label of a print that `[printer]
   cut_after_print` cuts, with `cutter = yes` on a model whose job sets `<STX>V`),
   `[printer] joined_stop_position` for a record of a `--data` series that cuts, where the next
   record follows it uncut with the cutter off (`cutter = yes` on a model whose job sets `<STX>V`),
   and `[printer] stop_position` for every other job. Each is sent exactly as configured,
   without scale or offset. An unset `stop_position` takes the model's default, which only `allegro-2`
   has (66.8 mm, sent as `<STX>f263`); `stop_position = "printer"` sends none, the model's default
   included. An unset `cutter_stop_position` takes the model's cutter default, which only
   `allegro-2` has (76.8 mm, sent as `<STX>f302`, where one Allegro 2's cutter cut in the gap,
   2026-11-06); on other models a cutting job then sends no stop. `cutter_stop_position =
   "printer"` sends none for a job that cuts, the model's cutter default included. `joined_stop_position` belongs at
   or below the start of print, so the printer does not pull the stock back between the two
   records; unset, it takes the model's default, which only `allegro-2` has (25.4 mm, `<STX>f100`,
   2026-11-09), else the cutter stop, and `joined_stop_position = "printer"` sends none. The last
   record of such a series stops at the cutter stop, and so does the calibration label that goes
   before a job that cuts. In a series that cuts, one of the cutter and joined stops `"printer"`
   and the other in mm (set, or the model's) is refused (`stop_positions_mixed`, nothing is sent):
   the printer keeps the stop the record before sent, so the cut would land at the joined stop, or
   the next joined record would stop at the cutter stop. Set both to `"printer"`, or both in mm.
   Both `"printer"` prints, with the warning `joined_stop_printer_backfeed` on each joined record:
   measured 2026-11-20 on an Allegro 2, the printer then pulled the stock back between joined
   labels, which a joined stop in mm stops.
4. Nothing: the printer keeps its own setting.

A `present_distance` can also go out beside that stop:

- On a model with `<STX>Kf` (the `present_distance` column in
  [capabilities.md](capabilities.md): PE42, PE43, the Ovation models and `permissive`),
  it is sent as `<STX>Kf` in addition to the stop from the list. The manual (page 53) says
  `<STX>Kf` has the same effect as `<STX>f`; which of the two takes effect when both are sent is
  not checked on hardware. Past 9999/100 inch it is refused (`present_distance_too_large`).
- On a model with `<STX>f` but no `<STX>Kf`, a label that sets both `stop_position` (a number or
  `"printer"`) and `present_distance` sends one stop at most, the one `stop_position` asks for:
  the present distance is not sent (`present_distance_unsupported`, fallback `ignored`, an error
  under `strict`), and the finding says the label's `stop_position` sets the stop.

`generic`, `prodigy` and `prodigy-152` have no `<STX>f` (the `stop_position` column in
[capabilities.md](capabilities.md)). There a label's `stop_position` is not
sent (`stop_position_unsupported`), a `present_distance` is ignored (`present_distance_unsupported`),
and a configured stop is not sent either (the info `configured_stop_position_unsupported`; the
job still prints, under `strict` too). A `"printer"` stop, in the label or the configuration, asks
for exactly what these models do and reports nothing. A stop past 999/100 inch is refused
(`stop_position_too_large`). `render` and `print` name the model's stop position in
`model_defaults_applied` only when the job sends it. Keys, bounds and the note for a deployed
configuration that still sets the calibration keys explicitly are in [CONFIG.md](../CONFIG.md).

## Long labels on continuous media

One format reaches only so far along the feed (on the Allegro 2, 1648 dot rows, about 201 mm;
`format_past_max_length` refuses a label past it, and [CONFIG.md](../CONFIG.md#format-length-deployed-calibration-keys-and-stop-positions)
says how that limit was measured and how to raise it). A longer label prints as several labels, each
one segment of it, back to back on continuous media. Measured on one Allegro 2 (firmware CA02
03.04): on continuous media the printer prints a label's content and then feeds the `<STX>c`
length (`continuous_length`, else `height`) on top of it, so that length is the blank paper after
each label, not the label's length. The measurements are in
[dpl-reference.md](dpl-reference.md) section 10.

1. Design each segment as its own label, or one label filled from several data records, each no
   longer than one format.
2. Give each `"media": "continuous"` and `"continuous_length": 0.25` (in mm; the smallest length
   that stays in continuous mode, sent as `<STX>c0001`). Labels then follow each other with about
   2 mm of blank paper between them, so plan for a 2 mm gap where one segment meets the next: put
   the seams where nothing crosses them.
3. Print them in one job (`datamax-dpl print segment.json --data segments.json --printer lager`) or as
   separate `print` commands: on one Allegro 2 both left the same 2 mm.
   With a cutter installed (`[printer] cutter = yes`) each `print` is cut after its last label
   (`[printer] cut_after_print`), so separate prints cut the segments apart: print all segments in
   one job to keep them joined, or run the separate prints with `--set printer.cut_after_print=false`.
4. Return to the label sensor and the tear-off position:

   ```bash
   datamax-dpl feed --media gap --printer lager
   ```

   `feed --media gap` (or `reflective`) sends `<STX>n`, `<STX>c0000`, the sensor (`<STX>e` or
   `<STX>r`), the cutter off (`<STX>V0`, where a label's job would send `<STX>V`), the configured stop
   position (the Allegro 2 default `<STX>f263`) and one feed. On the Allegro 2 this
   left the stock at the tear-off position in both prints. A model that cannot choose its sensor or
   has no stop command gets the same findings a label's job gives (the Prodigy: only `<STX>n`,
   `<STX>c0000` and the feed). Without that feed the next gap label's job sets the sensor itself, but the stock
   stays where the last segment ended until then.
