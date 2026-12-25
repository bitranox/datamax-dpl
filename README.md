# datamax-dpl

<!-- Badges -->
[![CI](https://github.com/bitranox/datamax-dpl/actions/workflows/default_cicd_public.yml/badge.svg)](https://github.com/bitranox/datamax-dpl/actions/workflows/default_cicd_public.yml)
[![CodeQL](https://github.com/bitranox/datamax-dpl/actions/workflows/codeql.yml/badge.svg)](https://github.com/bitranox/datamax-dpl/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/bitranox/datamax-dpl/blob/main/LICENSE)
[![Open in Codespaces](https://img.shields.io/badge/Codespaces-Open-blue?logo=github&logoColor=white&style=flat-square)](https://codespaces.new/bitranox/datamax-dpl?quickstart=1)
[![PyPI](https://img.shields.io/pypi/v/datamax-dpl.svg)](https://pypi.org/project/datamax-dpl/)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/datamax-dpl.svg)](https://pypi.org/project/datamax-dpl/)
[![Code Style: Ruff](https://img.shields.io/badge/Code%20Style-Ruff-46A3FF?logo=ruff&labelColor=000)](https://docs.astral.sh/ruff/)
[![codecov](https://codecov.io/gh/bitranox/datamax-dpl/branch/main/graph/badge.svg)](https://app.codecov.io/gh/bitranox/datamax-dpl/tree/main)
[![security: bandit](https://img.shields.io/badge/security-bandit-yellow.svg)](https://github.com/PyCQA/bandit)
[![Ask DeepWiki](https://img.shields.io/badge/Ask-DeepWiki-blue.svg)](https://deepwiki.com/bitranox/datamax-dpl)

Datamax label printers take their jobs in DPL, a language of column positions, control bytes and
one-letter codes. The models differ as well: a Prodigy cannot draw a circle, an Allegro has no metric
formats, and none of them has a command for QR codes.

`datamax-dpl` turns a label described in JSON, with every length in millimetres, into a finished print
job and sends it to the printer. It knows what each model can do and tells you before anything is
printed when a label does not fit.

## What you can use it for

- Print product, shipping or asset labels from your own program, a script or a cron job.
- Print one label per row of a CSV or JSON file, with counters, and cut the strip where you want.
- Put QR codes on printers that have no command for them.
- Check in CI that a label still fits the printer, and look at it as a PNG without using up media.
- Read an existing `.dpl` file: every command is explained, and a single label comes back as JSON.
- Let an LLM agent print: every command answers in JSON, with exit codes that tell the cases apart.

## What it does

- Draws text, lines, boxes, circles, polygons, images, QR codes and barcodes, PDF417, MaxiCode and
  DataMatrix included. The [label spec](https://github.com/bitranox/datamax-dpl/blob/main/docs/label-spec.md) describes every field.
- Knows the 18 models of the 1998 DPL manual: Allegro, Prodigy, DMX 400, 430, 600 and 800, Prodigy
  Max, PE42, PE43, Ovation, Titan 6200 and their variants. When a model lacks a feature,
  datamax-dpl uses a documented substitute and tells you (a circle becomes a downloaded picture), or
  refuses the label if you prefer that.
- Draws QR codes itself, versions 1 to 40, and sends them as graphics, so they print on all 18 models.
  The Prodigy and Prodigy Plus need the setting `image_module` for it.
- Prints over the network, a serial port, a device file or into a file, and reads the status and the
  stored images back where the channel allows it.
- Corrects labels that print too long or too short, with two calibration labels and a ruler.

Text prints in the printer's own fonts. Your own fonts can be added on demand:
[open an issue](https://github.com/bitranox/datamax-dpl/issues) if you need one.

Only an Allegro 2 has been checked on paper so far: text, lines, boxes, images, rotation, four barcode
types, QR codes, lengths, overlapping fields, cutter and stop positions, continuous media and font 9.
The other models are built from the manual and tested against simulated printers. Models and commands
newer than that manual are not supported. The manual itself is copyrighted and not included; the
[DPL reference](https://github.com/bitranox/datamax-dpl/blob/main/docs/dpl-reference.md) says how each unclear passage was read.

## Quick start

[Install or update uv](https://github.com/bitranox/datamax-dpl/blob/main/INSTALL.md#install-or-update-uv) first. uv brings the Python 3.15 the tool
runs on along:

```bash
uv tool install --managed-python --python 3.15 --exclude-newer "7 days" --exclude-newer-package "datamax-dpl=false" --exclude-newer-package "lib-cli-exit-tools=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-log-rich=false" datamax-dpl
```

`--exclude-newer "7 days"` is a cooldown: it skips releases younger than a week, so a hijacked package
that is pulled again within that time never reaches you. The packages named after it come from the
author of this tool and are exempt. The [install guide](https://github.com/bitranox/datamax-dpl/blob/main/INSTALL.md) explains every option, readable
texts in the preview, updating and uninstalling.

Save this label as `label.json`:

```json
{
  "width": 60,
  "height": 30,
  "elements": [
    {"type": "text", "x": 3, "y": 20, "text": "ART. 4711", "font": 3},
    {"type": "barcode", "x": 3, "y": 3, "symbology": "ean13", "data": "400638133393", "height": 12}
  ]
}
```

Check it for your model (`datamax-dpl models` lists them), look at it, and print it. `x` and `y` count
from the lower-left corner:

```bash
datamax-dpl validate label.json --model dmx-600
datamax-dpl preview label.json --model dmx-600 -o label.png
datamax-dpl print label.json --model dmx-600 --printer tcp://192.0.2.10:9100
```

The first two answer:

```text
OK: model dmx-600, 1 label(s), 2 field(s), 95 bytes
INFO    software_switches_not_sent: software switches (<STX>V) not sent: whether the cutter is installed is unknown (set [printer] cutter)
INFO    check_digit_added [element 1]: the printer adds check digit 1
wrote label.png (710x355 dots)
```

No printer at hand? `--printer file:job.dpl` writes the job into a file. To save the model and the
address of your printer, see the [configuration](https://github.com/bitranox/datamax-dpl/blob/main/CONFIG.md).

## Claude Code skill

The repository is also a Claude Code plugin with one skill,
[`datamax-dpl`](https://github.com/bitranox/datamax-dpl/blob/main/skills/datamax-dpl/SKILL.md). It teaches Claude to write a label, check it for your
model, print it, calibrate the printer and read DPL back. Install it from within Claude Code:

```text
/plugin marketplace add bitranox/datamax-dpl
/plugin install datamax-dpl@datamax-dpl
```

## Documentation

- [Install guide](https://github.com/bitranox/datamax-dpl/blob/main/INSTALL.md): uv, the cooldown, lettered previews, updating, from source
- [Command line](https://github.com/bitranox/datamax-dpl/blob/main/docs/usage.md): every command and option, JSON output, exit codes
- [Printing](https://github.com/bitranox/datamax-dpl/blob/main/docs/printing.md): printer addresses, calibration, where the label stops, long labels
- [Python API](https://github.com/bitranox/datamax-dpl/blob/main/docs/library.md): the library by task, with examples
- [Label spec](https://github.com/bitranox/datamax-dpl/blob/main/docs/label-spec.md): every field of a label
- [Capabilities](https://github.com/bitranox/datamax-dpl/blob/main/docs/capabilities.md): what each model can do, substitutes, finding codes
- [DPL reference](https://github.com/bitranox/datamax-dpl/blob/main/docs/dpl-reference.md): the commands used, and unclear passages of the manual
- [Configuration](https://github.com/bitranox/datamax-dpl/blob/main/CONFIG.md): named printers, defaults, where the files are
- [Changelog](https://github.com/bitranox/datamax-dpl/blob/main/CHANGELOG.md)
- [AI stance](https://github.com/bitranox/datamax-dpl/blob/main/ai-stance.md): why AI is used as a tool here
- [AI transparency](https://github.com/bitranox/datamax-dpl/blob/main/ai-transparency.md): what the AI did, what the human did, how it is tested
- For contributors: [contributor guide](https://github.com/bitranox/datamax-dpl/blob/main/CONTRIBUTING.md), [development handbook](https://github.com/bitranox/datamax-dpl/blob/main/DEVELOPMENT.md),
  [module reference](https://github.com/bitranox/datamax-dpl/blob/main/docs/systemdesign/module_reference.md), [security policy](https://github.com/bitranox/datamax-dpl/blob/main/SECURITY.md)

Explore the code: [architecture diagram](https://gitdiagram.com/bitranox/datamax-dpl) (GitDiagram),
[ask questions about it](https://deepwiki.com/bitranox/datamax-dpl) (DeepWiki). Both are made by AI of
third parties and may contain errors.

## License

MIT, see [LICENSE](https://github.com/bitranox/datamax-dpl/blob/main/LICENSE). The preview font,
Nimbus Sans Bold by URW, ships unmodified under the GNU AGPL 3 with a font exception, see
[LICENSE-NimbusSans.txt](https://github.com/bitranox/datamax-dpl/blob/main/src/datamax_dpl/adapters/preview/fonts/LICENSE-NimbusSans.txt).
