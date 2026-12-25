# Command line

`datamax-dpl [OPTIONS] COMMAND [ARGS]...`

Every command answers for a person by default and with a [JSON envelope](#json-output) on request.
`datamax-dpl COMMAND --help` (or `-h`) shows the options of one command.

| Command                                                      | What it does                                                      |
|--------------------------------------------------------------|-------------------------------------------------------------------|
| [`validate`](#validate)                                      | Check a label against a printer model without printing.           |
| [`render`](#render)                                          | Turn a label into DPL, shown readably or written to a file.       |
| [`preview`](#preview)                                        | Draw a label as a PNG.                                            |
| [`print`](#print)                                            | Render a label and send it to the printer.                        |
| [`explain`](#explain)                                        | Read a DPL file back, command by command.                         |
| [`models`](#models)                                          | List the printer models.                                          |
| [`capabilities`](#capabilities)                              | Show what one model can do.                                       |
| [`schema`](#schema)                                          | Print the JSON Schema of the label format.                        |
| [`status`](#status)                                          | Ask the printer for its status.                                   |
| [`detect`](#detect)                                          | Ask the printer what it is and suggest a model.                   |
| [`memory`](#memory)                                          | List what the printer's memory modules hold.                      |
| [`feed`](#feed)                                              | Feed one label.                                                   |
| [`reset`, `cancel`, `pause`, `cut`](#reset-cancel-pause-cut) | Send one printer command.                                         |
| [`calibrate print`](#calibrate-print)                        | Print two labels that show how far printed lengths are off.       |
| [`calibrate set`](#calibrate-set)                            | Store what you measured on them.                                  |
| [`config`](#config)                                          | Show the merged configuration.                                    |
| [`config-deploy`](#config-deploy)                            | Write the default configuration files to a system or user folder. |
| [`config-generate-examples`](#config-generate-examples)      | Write example configuration files.                                |
| [`info`](#info)                                              | Show the version and project data.                                |

## Global options

They go before the command: `datamax-dpl --json validate label.json`.

| Option                         | Meaning                                                                    |
|--------------------------------|----------------------------------------------------------------------------|
| `--version`                    | Show the version and exit.                                                 |
| `--json`                       | Answer with an indented JSON envelope on stdout.                           |
| `--json-bare`                  | The same envelope on one line.                                             |
| `--profile NAME`               | Load the configuration of a named profile, such as `production`.           |
| `--set SECTION.KEY=VALUE`      | Override one configuration value; repeatable.                              |
| `--env-file PATH`              | Read this `.env` file instead of searching upward from the current folder. |
| `--traceback / --no-traceback` | Show the full Python traceback on an error (default: only the message).    |
| `-h`, `--help`                 | Show the help.                                                             |

## Input files

`LABEL` is a label as JSON, described in the [label format](label-spec.md); `-` reads it from
standard input. `--data` names the data records that fill `{name}` placeholders, one label per
record, as CSV, a JSON array or JSON lines; `-` works there too, for one of the two at a time.

## Rendering options

`validate`, `render`, `print` and `calibrate print` take them. Each default comes from the
`[printer]` section of the [configuration](../CONFIG.md).

| Option                      | Meaning                                                                                                                                                                                          |
|-----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `--model MODEL`             | Printer model, one of the ids `datamax-dpl models` lists; unset it is `generic`, what every model can do.                                                                                        |
| `--firmware VERSION`        | Printer firmware, for example `2.01`; unlocks the features newer firmware has.                                                                                                                   |
| `--option NAME`             | Installed printer option; repeatable. `datamatrix` is the only one.                                                                                                                              |
| `--policy degrade\|strict`  | What happens when the model lacks something the label uses. `degrade` (the default) applies the documented fallback and warns; `strict` makes the same finding an error, and nothing is printed. |
| `--cutter yes\|no\|unknown` | Whether the printer has a working cutter.                                                                                                                                                        |
| `--printer NAME`            | A printer configured in `[printers.NAME]`, which supplies its model, address, label size and scale factors, or a [printer URI](printing.md#printer-uris).                                        |

The features of each model, its limits and all fallbacks are in [capabilities.md](capabilities.md).
Images download to the model's built-in memory module (`capabilities` shows it as `image_module`);
`[printer] image_module` (`A` to `E`) names another, and a Prodigy or Prodigy Plus, which has none,
refuses a job that downloads an image until it is set.

## Printer options

The commands that talk to a printer take them.

| Option              | Meaning                                                                                                                                            |
|---------------------|----------------------------------------------------------------------------------------------------------------------------------------------------|
| `--printer NAME`    | A configured printer name or a URI such as `tcp://192.0.2.60:9100`; default `[printer] uri`. All forms: [Printer URIs](printing.md#printer-uris).  |
| `--timeout SECONDS` | How long to wait for the printer; default `[printer] timeout`. For `status` and `memory` it is the whole wait, instead of `[printer] status_wait`. |

`status`, `detect` and `memory` need a channel that can read the printer's answer: tcp or serial.

## Checking and rendering

### validate

`datamax-dpl validate LABEL [--data FILE]` plus the [rendering options](#rendering-options).
Reports every finding without writing or printing anything, and exits 1 when one is an error.

```bash
datamax-dpl validate label.json --model dmx-600
```

```text
OK: model dmx-600, 1 label(s), 2 field(s), 95 bytes
INFO    software_switches_not_sent: software switches (<STX>V) not sent: whether the cutter is installed is unknown (set [printer] cutter)
INFO    check_digit_added [element 1]: the printer adds check digit 1
```

### render

`datamax-dpl render LABEL [--data FILE] [-o FILE]` plus the [rendering options](#rendering-options).

| Option                | Meaning                                                               |
|-----------------------|-----------------------------------------------------------------------|
| `--data FILE`         | Data records, one label each.                                         |
| `-o`, `--output FILE` | Write the DPL bytes to this file; `-` writes them to standard output. |

Without `--output` the DPL is shown readably, control characters as `<STX>` and `<CR>`. When a
finding is an error, exit 1, and nothing of the job is written or shown.

```bash
datamax-dpl render label.json --model dmx-600 -o label.dpl
datamax-dpl render shipping-label.json --data shipping-records.json --model pe42
```

### preview

`datamax-dpl preview LABEL -o FILE [--data FILE] [--model MODEL]`

| Option                | Meaning                                                    |
|-----------------------|------------------------------------------------------------|
| `-o`, `--output FILE` | The PNG to write; required.                                |
| `--data FILE`         | Data records; the first one fills the placeholders.        |
| `--model MODEL`       | Printer model; decides the resolution and the print width. |

Draws the label at the printer's resolution. Barcodes are hatched areas. Text is drawn as grey
cells, or as letters when the `preview` extra is installed (see
[INSTALL.md](../INSTALL.md#lettered-previews)).

With the extra it writes the text into the picture as the printer prints it (`?` for a
character the font cannot print, capitals in fonts 3 to 6), and a field crossing the text
combines with the letters' dots, as the printer does: a line through text on an Allegro 2 (which
XORs) shows gaps only under the strokes. The lettering is an approximation in the preview's own
font, Nimbus Sans Bold (URW's Helvetica, the design font 9 follows; shipped with the package, so
umlauts and every other code page 437 and 850 character draw on any machine), not the printer's. Font 9 and scalable text (measured as the
font 9 field the preview draws for it) are lettered one character at a time
where the printer's advance widths put each letter, each glyph narrowed if needed to the ink the
printer's glyph has (a '1' is a narrow stem there), so the line ends where the printed line is
estimated to end; those widths are measured on paper for the capitals, the digits, `,` `-` `.` `/`
and the space (Allegro 2, at 12, 18, 24 and 30 pt; other sizes scaled from the nearest,
unverified) and a Helvetica-Bold stand-in, unverified, for every other character (see
[Alignment and text widths](label-spec.md#alignment-and-text-widths)). Fonts 0-8, a downloaded
font (`font_id`) and a barcode's data are lettered as one string, which may be cut at the end of the field, so the gaps near the end can differ from
the paper. Without the extra the text combines as whole cells, and `preview` says so with the
`preview_text_approximated` finding.

`[preview] max_length_mm` bounds the size of the picture, see
[CONFIG.md](../CONFIG.md#preview-section).

### explain

`datamax-dpl explain FILE` (`-` reads standard input). Explains every command of an existing DPL
job and rebuilds the label as JSON when the job holds exactly one label format. A job with more,
such as a `--data` job of several records, is still explained, and the command exits 1.

```bash
datamax-dpl explain label.dpl
```

```text
system    <STX>n                                   inch mode
system    <STX>c0000                               continuous label length
system    <STX>O0220                               start of print position
system    <STX>M1600                               maximum label length
system    <STX>SO                                  feed rate
system    <STX>qE                                  clear memory module
format    <STX>L                                   enter label formatting
format    m                                        metric
record    131100002000030ART. 4711                 text font 3
record    1F0012000300030400638133393              barcode ean13
format    Q0001                                    quantity
end       E                                        end and print
system    <STX>qE                                  clear memory module
```

With `--json` the rebuilt label is in the answer.

### models

`datamax-dpl models` lists the 18 models of the 1998 manual with resolution and print width, and
two more ids: `generic` (the default: only what every model can do) and `permissive` (no model
checks).

### capabilities

`datamax-dpl capabilities MODEL` shows the limits of one model and which features need a firmware
or an option.

### schema

`datamax-dpl schema` prints the JSON Schema of the label format.

## Printing

### print

`datamax-dpl print LABEL [--data FILE]` plus the [rendering](#rendering-options) and
[printer options](#printer-options). Nothing is sent when a finding is an error.

```bash
datamax-dpl print label.json --model dmx-600 --printer tcp://192.0.2.60:9100
```

What `print` does on the wire, the waits and retries, where the label stops and how labels longer
than one format are printed is on the [printing page](printing.md).

### status

Asks the printer for its status, with the [printer options](#printer-options). Exits 1 when the
printer reports a problem, such as paper out.

### detect

Asks the printer for its serial test, firmware version and memory report and suggests which models
fit, with the [printer options](#printer-options). It sends no label. A printer that answers nothing
still gives exit code 0 and every real model as a candidate; the reason then reads `the printer
answered nothing`, and with `--json` all three fields of `data.evidence` are null.

### memory

Lists the printer's memory modules, the stored names and the free bytes of each, with the
[printer options](#printer-options) and:

| Option                              | Meaning                                                                           |
|-------------------------------------|-----------------------------------------------------------------------------------|
| `--kind graphic\|font\|format\|all` | What to list; default `graphic`.                                                  |
| `--idle SECONDS`                    | Silence that ends the printer's answer; default `[printer] directory_idle` (1.0). |

### feed

Feeds one label, with the [printer options](#printer-options) and:

| Option                    | Meaning                                                                                                              |
|---------------------------|----------------------------------------------------------------------------------------------------------------------|
| `--media gap\|reflective` | First leave continuous mode, choose this media sensor and send the configured stop position, as a label's job would. |

An installed cutter is turned off first, so the label is not cut. Where that command cannot be
built (`[printer] model` unset, `cutter` neither `yes` nor `no`, or `label_present` unset on a model
that needs it) the form feed goes alone. `--media` brings the stock back to the tear-off position
after [labels printed on continuous media](printing.md#long-labels-on-continuous-media).

### reset, cancel, pause, cut

Each sends one command, with the [printer options](#printer-options):

| Command  | What it does                                   |
|----------|------------------------------------------------|
| `reset`  | Reset the printer and clear its buffers.       |
| `cancel` | Cancel the current job and pause.              |
| `pause`  | Toggle pause.                                  |
| `cut`    | Cut now; the printer needs its cutter enabled. |

## Calibrating

How to measure and what is stored: [Calibrating a printer](printing.md#calibrating-a-printer).

### calibrate print

Prints the calibration labels, with the [rendering](#rendering-options) and
[printer options](#printer-options) and:

| Option                       | Meaning                                                                                 |
|------------------------------|-----------------------------------------------------------------------------------------|
| `--axis across\|along\|both` | Which labels to print; default `both`.                                                  |
| `--width MM`                 | Label width; default the printer's `label_width`.                                       |
| `--height MM`                | Label height; default the printer's `label_height`.                                     |
| `--along-length MM`          | Length of the along bar, at most 200; default the longest whole 10 mm one format holds. |

### calibrate set

Stores measured values in the user configuration.

| Option                    | Meaning                                                                                |
|---------------------------|----------------------------------------------------------------------------------------|
| `--across MM`             | Measured outside width of the across label's frame.                                    |
| `--along MM`              | Measured length of the along label's bar.                                              |
| `--width MM`              | Width the labels were printed at; default `label_width`.                               |
| `--along-length MM`       | Length the along bar was printed at; default the length `calibrate print` defaults to. |
| `--top MM`, `--bottom MM` | Measured borders above and below the across label's frame.                             |
| `--left MM`, `--right MM` | Measured borders left and right of it.                                                 |
| `--printer NAME`          | A configured printer name; default the `[printer]` section.                            |

## Configuration commands

### config

Shows the merged configuration and the file each value comes from.

| Option                 | Meaning                                             |
|------------------------|-----------------------------------------------------|
| `--format human\|json` | Output format; default `human`.                     |
| `--section NAME`       | Only this section, for example `printer`.           |
| `--profile NAME`       | Use this profile instead of the global `--profile`. |

### config-deploy

Writes the default configuration files. Targets, examples and permission rules are in
[CONFIG.md](../CONFIG.md#deploy-configuration-files).

| Option                                | Meaning                                                                                           |
|---------------------------------------|---------------------------------------------------------------------------------------------------|
| `--target app\|host\|user`            | Where to write; required, repeatable.                                                             |
| `--force`                             | Replace files whose content differs; the old file is kept as `NAME.bak`.                          |
| `--profile NAME`                      | Write into this profile's folder.                                                                 |
| `--permissions / --no-permissions`    | Set Unix permissions or leave them to the umask; default the configured `enabled`, on when unset. |
| `--dir-mode MODE`, `--file-mode MODE` | Octal modes instead of the configured ones, for example `750` and `640`.                          |

### config-generate-examples

Writes placeholder files that show where each configuration layer is read from. They hold a generic
`[service]` section, not this program's settings: for files with every option and its default, use
[`config-deploy`](#config-deploy).

| Option              | Meaning                       |
|---------------------|-------------------------------|
| `--destination DIR` | Folder to write to; required. |
| `--force`           | Overwrite existing files.     |

### info

Shows the version, the homepage and the author. No options.

## Environment variables

Any configuration value can be set as `DATAMAX_DPL___SECTION__KEY`, with three underscores after the
prefix and two between section and key:

```bash
DATAMAX_DPL___PRINTER__MODEL=dmx-600 datamax-dpl validate label.json
```

Logging also takes the `LOG_*` variables, for example `LOG_CONSOLE_LEVEL=DEBUG`. Both forms, `.env`
files and the order in which the layers win are in
[CONFIG.md](../CONFIG.md#environment-variables).

## JSON output

Put `--json` (indented) or `--json-bare` (one line) before the command. The answer on stdout is
an envelope. This example checks
[examples/product-label.json](../examples/product-label.json) from the repository:

```bash
datamax-dpl --json validate examples/product-label.json --model allegro --policy strict
```

```json
{
  "ok": false,
  "command": "validate",
  "data": {
    "model": "allegro",
    "dpl_unit": "inch",
    "records": 1,
    "fields": 5,
    "bytes": 2382,
    "downloads": ["DtLbYG5m"],
    "downloads_total": 1,
    "findings": [
      {"code": "inch_units", "severity": "info", "message": "Allegro formats take inches; millimetres are rounded to 1/100 in", "element": null, "fallback": null, "record": null},
      {"code": "software_switches_not_sent", "severity": "info", "message": "software switches (<STX>V) not sent: whether the cutter is installed is unknown (set [printer] cutter)", "element": null, "fallback": null, "record": null},
      {"code": "check_digit_added", "severity": "info", "message": "the printer adds check digit 1", "element": 3, "fallback": null, "record": null},
      {"code": "circle_rasterized", "severity": "error", "message": "circle cannot be drawn natively: circles: Allegro does not have it", "element": 4, "fallback": "drawn as downloaded image DtLbYG5m (81x81 dots)", "record": null},
      {"code": "cutter_assumed", "severity": "info", "message": "cut commands assume the printer's cutter is installed and enabled", "element": null, "fallback": null, "record": null}
    ],
    "findings_total": 5,
    "findings_by_code": {"inch_units": 1, "software_switches_not_sent": 1, "check_digit_added": 1, "circle_rasterized": 1, "cutter_assumed": 1},
    "report_note": null,
    "dpl": null,
    "dpl_base64": null,
    "output": null,
    "printer": null,
    "bytes_sent": null
  },
  "skipped": []
}
```

The real answer is indented one value per line; each finding is shown on one line here. A `--data`
batch keeps the first findings, past those the first of each code, and the first image names
(`[printer] max_reported_findings`, `max_reported_downloads`, 1000 each); `findings_total`,
`findings_by_code` and `downloads_total` count all of them, and `report_note` says what was cut and
which key keeps more. A record number
counts from 0, in a finding's `record` and in every message (`data record 7`). An error reading the
data file may name a line, counted from 1. For JSON Lines that is the line to repair. For a CSV file
it is the last line read before the broken row. A broken JSON array is read as JSON Lines, so its
message names a line of that attempt and not the place of the fault. When the command cannot run at
all, the envelope carries `error` (the exception type) and `message` instead of `data`.

## Exit codes

| Exit code | Meaning |
|---|---|
| 0 | Done. |
| 1 | Refused: at least one finding is an error. Nothing more was printed or written; a `--data` batch may have printed earlier labels, and the `record` of the finding says where it stopped. `status` also exits 1 when the printer reports a problem (paper out, for example), `explain` when it could not read part of the job or cannot rebuild it as one label (a job with more than one format, such as a `--data` job of more than one record; every command is still explained). |
| 2 | Could not run: unreadable or invalid label, unknown model, bad configuration, printer not reachable. |
| 130 | Interrupted (Ctrl-C, or Ctrl-Break on Windows). For a command that sends, part of a job may already have been sent. On Windows a Ctrl-C during a wait on a silent socket takes effect only when that wait ends, up to its timeout. |
| 141 | The reader of the output went away (`datamax-dpl schema \| head -1`); nothing more is said. |

`info` and the config commands answer in the same envelopes (`config`: the dict `config --format
json` prints; `config-deploy` and `config-generate-examples`: the written paths under `paths`) and
keep their own exit codes: `config` exits 22 for an unknown `--section` and 78 for a configuration
that does not load, `config-deploy` 13 for a permission error, 78 for refused permission settings
and 1 for any other failure, `config-generate-examples` 1. A usage error (a mistyped option, an
unknown command) exits 2 and carries the click error's name in `error`; `command` is null when the
command line named none.

Finding codes are stable, so a script can react to `circle_rasterized` without parsing the
message.
