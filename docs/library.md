# Python API

[Back to the README](../README.md)

Everything on this page imports from `datamax_dpl`. How to add the package to a project is in
[INSTALL.md](../INSTALL.md#use-datamax-dpl-as-a-library).

- [Render a label](#render-a-label)
- [Build a label](#build-a-label)
- [Render options](#render-options)
- [One label per data record](#one-label-per-data-record)
- [Print](#print)
- [Preview](#preview)
- [Calibrate a printer](#calibrate-a-printer)
- [Read DPL back](#read-dpl-back)
- [Printer models](#printer-models)
- [Configuration](#configuration)
- [Errors](#errors)
- [Interfaces to implement yourself](#interfaces-to-implement-yourself)

## Render a label

```python
from datamax_dpl import Barcode, Label, RenderOptions, Symbology, Text, render

label = Label(
    width=60,
    height=30,
    elements=[
        Text(x=3, y=20, text="ART. 4711", font=3),
        Barcode(x=3, y=3, symbology=Symbology.EAN13, data="400638133393", height=12),
    ],
)
result = render(label, RenderOptions(model="dmx-600"))
# The printer settings and the clear of module E, the format, then the clear after the label:
# b'\x02n\x02c0000\x02O0220\x02M1600\x02SO\x02qE\x02L\rm\r131100002000030ART. 4711\r1F0012000300030400638133393\rQ0001\rE\r\x02qE'
print(result.data)
for finding in result.findings:
    print(finding.severity.value, finding.code.value, finding.message)
```

`render` raises `LabelRejectedError` when a finding is an error. `build_job(label, options)` returns
the same `RenderResult` without raising, so check `result.ok`:

```python
from datamax_dpl import FindingCode, Label, RenderOptions, Severity, Text, build_job

label = Label(width=60, height=30, elements=[Text(x=300, y=20, text="too far right", font=3)])
result = build_job(label, RenderOptions(model="dmx-600"))
print(result.ok)
for finding in result.findings:
    if finding.severity is Severity.ERROR:
        print(finding.code.value, finding.element)
print(any(finding.code is FindingCode.SOFTWARE_SWITCHES_NOT_SENT for finding in result.findings))
```

| Attribute of `RenderResult` | What it holds                                                               |
|-----------------------------|-----------------------------------------------------------------------------|
| `data`                      | the bytes of the job                                                        |
| `ok`                        | `True` when no finding is an error                                          |
| `findings`                  | every `Finding`; `errors` and `warnings` are the two parts of it            |
| `model`, `dpl_unit`         | the model it was rendered for and the `DplUnit` of the job                  |
| `record_count`              | how many fields the format has                                              |
| `downloads`, `image_bytes`  | names and size of the images the job downloads                              |
| `sent_as`                   | a `SentAs`: which fields were halved or merged, for the [preview](#preview) |

A `Finding` has a `code` (a `FindingCode`), a `severity` (a `Severity`: `INFO`, `WARNING` or
`ERROR`), a `message`, the `element` it belongs to and the `fallback` that was taken.
[capabilities.md](capabilities.md) lists every code.

## Build a label

A `Label` takes the same keys as the JSON label file, and
[the label spec](label-spec.md) describes every field. `Label.model_validate_json(text)` reads such a
file, and `label.model_dump_json()` writes one.

| Class                   | Use                                                                     |
|-------------------------|-------------------------------------------------------------------------|
| `Label`                 | the label: size, unit, elements, quantity, speeds, heat, media          |
| `Text`, `ScalableText`  | text in a built-in bitmap font, text in an outline font sized in points |
| `Barcode`               | a one- or two-dimensional barcode                                       |
| `Pdf417Options`         | the PDF417 settings of a `Barcode`                                      |
| `DataMatrixOptions`     | the DataMatrix settings of a `Barcode`                                  |
| `Qr`                    | a QR Code, sent as an image                                             |
| `Image`                 | a monochrome image                                                      |
| `Line`, `Box`, `Circle` | lines and shapes                                                        |
| `Polygon`, `Point`      | a closed polygon and one of its corners                                 |
| `Counter`               | a field that counts up or down from label to label                      |
| `Cut`                   | when the cutter cuts                                                    |
| `DotSize`               | the printer's dot size command                                          |

Every enum also accepts its JSON value (`"right"`, `90`); a strict type checker wants the member:

| Enum          | Used for                                    | Members                                                           |
|---------------|---------------------------------------------|-------------------------------------------------------------------|
| `Unit`        | `Label.unit`                                | `MM`, `INCH`, `DOTS`                                              |
| `Symbology`   | `Barcode.symbology`                         | the JSON names: `Symbology.CODE128` is `"code128"`                |
| `Rotation`    | `rotation` of texts and barcodes            | `DEG_0`, `DEG_90`, `DEG_180`, `DEG_270`                           |
| `TextAlign`   | `Text.align`                                | `LEFT`, `CENTER`, `RIGHT`                                         |
| `Attribute`   | `attribute` of the label and of texts       | `XOR`, `TRANSPARENT`, `OPAQUE`, `INVERSE`                         |
| `FillPattern` | `fill` of `Box`, `Circle` and `Polygon`     | `NONE`, `SOLID`, shades and patterns up to `GRID`                 |
| `QrError`     | `Qr.error`                                  | `L`, `M`, `Q`, `H`                                                |
| `MediaSensor` | `media` of the label and the options        | `GAP`, `REFLECTIVE`, `CONTINUOUS`                                 |
| `SpeedCode`   | `print_speed`, `slew_speed`, `backup_speed` | the speed in inches per second is in the name: `IPS_4_0` is `"G"` |
| `PrinterStop` | `stop_position` instead of a length         | `PRINTER` keeps the printer's own setting                         |

## Render options

`RenderOptions` says for which printer a label is rendered. Its fields correspond to the keys of the
`[printer]` section in [CONFIG.md](../CONFIG.md#printer-settings), but the library reads no
configuration file for them: it takes only what you pass.

| Field                                                                    | Value                                                                                   |
|--------------------------------------------------------------------------|-----------------------------------------------------------------------------------------|
| `model`                                                                  | a model id, for example `"dmx-600"`                                                     |
| `firmware`                                                               | a `Firmware`                                                                            |
| `policy`                                                                 | a `FallbackPolicy`: `DEGRADE` takes the nearest feature the model has, `STRICT` refuses |
| `options`                                                                | a set of `HardwareOption` (`DATAMATRIX`)                                                |
| `image_module`                                                           | an `ImageModule`, `A` to `E`                                                            |
| `send_settings`                                                          | a set of `PrinterSetting`: which printer settings each job sends                        |
| `scale_across`, `scale_along`, `offset_across`, `offset_along`           | the values from [calibrating](printing.md#calibrating-a-printer)                        |
| `stop_position_mm`, `cutter_stop_position_mm`, `joined_stop_position_mm` | a length, or `PrinterStop.PRINTER`                                                      |

`help(datamax_dpl.RenderOptions)` shows the rest.

## One label per data record

A placeholder such as `{name}` in a label is filled from a record, a mapping of names to strings:

```python
from datamax_dpl import Label, RenderOptions, Text, check_batch, fill_label, iter_batch, render_batch

label = Label(width=60, height=30, elements=[Text(x=3, y=10, text="{name}", font=3)])
records = [{"name": "ART. 4711"}, {"name": "ART. 4712"}]
options = RenderOptions(model="dmx-600")

print(fill_label(label, records[0]).elements[0])  # one label, filled

batch = render_batch(label, records, options)  # all of them in memory
print(batch.ok, len(batch.results))

for result in iter_batch(label, records, options):  # one at a time
    print(result.ok, len(result.data))

report = check_batch(label, records, options)  # check all, hold no job
print(report.ok, report.records, report.job_bytes)
if report.ok:
    print(len(b"".join(report.record_jobs())))
```

- `fill_label` returns a copy of the label with the placeholders filled from one record.
- `render_batch` returns a `BatchResult` with every label, and does not raise on an error finding:
  check `.ok`. `max_job_bytes=` bounds the job; past it, it raises `BatchTooLargeError`.
- `iter_batch` accepts a generator and yields one `RenderResult` at a time. A record with an error
  is yielded too, so check each before you write it.
- `check_batch` returns a `BatchReport`, which holds no job bytes. Check `report.ok` before
  anything goes out, then write `report.record_jobs()`, or pass `report.renders()` to
  [`print_checked`](#send-a-job-you-rendered-yourself).

All three raise `MissingFieldError` for a record without a field that a placeholder names.

The report has `records`, `job_bytes`, `findings` (`ReportedFinding` pairs of `record` and
`finding`), `downloads` and their totals. `limits=ReportLimits(findings=..., downloads=...)` says how
many of those it keeps, and `each=` is called with a `BatchEntry` for each record as it is rendered.

### Large batches

The memory `check_batch` needs does not grow with the number of records, but the time does: each
record is rendered once to check and once more to send. So the records must be readable twice, and a
generator raises `ValueError`. They must also read the same the second time: a record now in error
raises `LabelRejectedError` when its turn comes, another number of records `ConfigurationError`, each
after the records before it went out.

Pass `spool=` with a [`JobSpool`](#interfaces-to-implement-yourself) to avoid both. It keeps each
record as it was checked, the send reads it back, and the records may then be a generator. The package
ships no spool for library use; the commands `print` and `render -o` keep theirs in a file.

On a two-way link each label with an image costs one read of the printer's directory, a reused logo
included: about 1 s plus the printer's answer, so about 17 minutes per 1000 labels. When nothing
clears the image module before the downloads, a label with a new image costs a second read (about 35
minutes per 1000).

Pass `read_names_at_send=True` to `check_batch` for a batch that goes to a two-way printer with
`print_checked`. Without it, a later record that downloads images into a module nothing has cleared
gets the error finding `batch_image_names_unread`, and the report is not `.ok`.

## Print

`print_label` prints the way the `print` command does. This example prints into a file; for a real
printer change the URI, for example to `tcp://192.0.2.10:9100` ([printer URIs](printing.md#printer-uris)):

```python
from datamax_dpl import (
    AnswerWait,
    Label,
    PrinterEndpoint,
    PrintRefusedError,
    PrintRequest,
    RenderOptions,
    Text,
    TransportError,
    UploadCheck,
    UploadRefusedError,
    open_printer,
    print_label,
    printer_uri_is_one_way,
)

uri = "file:job.dpl"
label = Label(width=60, height=30, elements=[Text(x=3, y=10, text="ART. 4711", font=3)])
request = PrintRequest(
    options=RenderOptions(model="dmx-600"),
    endpoint=PrinterEndpoint(uri=uri, timeout=10, open_printer=open_printer),
    check=UploadCheck(wait=AnswerWait(seconds=30)),
    one_way=printer_uri_is_one_way(uri),
)
try:
    done = print_label(label, request)
    print(done.bytes_sent, "bytes to", done.uri)
except PrintRefusedError as error:
    print("the label has an error, no printer was opened:", error)
except (TransportError, UploadRefusedError) as error:
    print("the printer did not take it:", error)
```

`UploadCheck` says how the upload of each label's images is checked, and its `AnswerWait` how long to
wait for the printer's answer. `printer_uri_is_one_way` says whether the channel can read answers at
all.

`print_label` returns a `CheckedPrint` (`uri`, `bytes_sent`, `result`). It decides
`options.model_image_budget` itself, and whether the printer's image names are read at send. For a
batch put `records=` into the `PrintRequest`; it also takes `reset=`, `limits=` and `spool=`.

### Send a job you rendered yourself

`print_checked` is the step `print_label` ends with. It needs a channel that can read answers (tcp or
serial), so this is a fragment to adapt rather than a script to run:

```text
print_checked(
    job,
    CheckedJob(
        renders=record_renders(label, None, options),
        check=UploadCheck(wait=AnswerWait(seconds=30)),
    ),
    endpoint=PrinterEndpoint(uri=uri, timeout=10, open_printer=open_printer),
)
```

- `record_renders` takes the records as its second argument, `None` for a single label.
- After the downloads of each label it reads the printer's directory, and it raises
  `UploadRefusedError` before a format would print without its image.
- It first reads the printer's status once. When the printer reports a reset, one calibration label
  goes out before the job. `ResetCheck` changes that, and `CheckedJob(reset=None)` asks nothing.
- Render with `model_image_budget=False` to send images past the model's budget at full size, as
  `print` does.

### Send bytes unchecked

```python
from datamax_dpl import open_printer

printer = open_printer("file:raw.dpl", timeout=10)
try:
    printer.send(b"\x02L\rE\r")
finally:
    printer.close()
print("sent")
```

`send` writes the job as it is. It does not check what the printer stored: when a full memory module
loses an image download, the label prints without that image and without an error.

`open_printer` also takes `tuning=TransportTuning(...)`, whose fields are the `[printer]` keys
`send_chunk_bytes`, `refused_connect_wait`, `refused_connect_retry_interval`,
`link_bytes_per_second` and `link_drain_margin`. For `print_label` and `print_checked` pass
`open_printer=functools.partial(open_printer, tuning=...)` in the `PrinterEndpoint`.

## Preview

```python
from pathlib import Path

from datamax_dpl import Label, RenderOptions, Text, build_job, get_profile, pillow_available
from datamax_dpl import preview_findings, render_preview_png

label = Label(width=60, height=30, elements=[Text(x=3, y=10, text="ART. 4711", font=3)])
options = RenderOptions(model="dmx-600")
job = build_job(label, options)
png = render_preview_png(label, get_profile("dmx-600"), sent_as=job.sent_as, options=options)
Path("label.png").write_bytes(png)
print(len(png) > 0, "lettered" if pillow_available() else "text as grey cells")
for finding in preview_findings(label):  # what the picture cannot show
    print(finding.code.value)
```

- `render_preview_png` returns the PNG as bytes, the picture the command `preview` writes.
- `pillow_available()` says whether the [`preview` extra](../INSTALL.md#lettered-previews) is
  installed. Without it text is drawn as grey cells and `preview_findings` reports
  `preview_text_approximated`.
- Without `sent_as` the picture shows no halved or merged fields. Without `options` it places the
  fields by the model's defaults, not by your calibration.
- A label longer than `max_length_mm` (2000), or with more fields than the model takes, raises
  `PreviewTooLongError`.

## Calibrate a printer

[Calibrating a printer](printing.md#calibrating-a-printer) explains the procedure. These build its two
labels:

```python
from datamax_dpl import RenderOptions, across_frame_width, calibration_labels, render

options = RenderOptions(model="allegro")
labels = calibration_labels(width=100, height=55, title="lager", options=options)
print(len(render(labels.across, options).data) > 0, len(render(labels.along, options).data) > 0)
print(across_frame_width(100))  # the frame to measure, in mm
```

- `calibration_labels` returns `CalibrationLabels` with `across` and `along`. `across_label` and
  `along_label` build one each.
- `across_frame_width(width)` is the width less `ACROSS_INSET_MM` (2 mm) on each side.
- The along bar is the longest one a format holds on the printer in `options`, 190 mm on the Allegro 2.
  Without `options` it is `ALONG_LENGTH_MM` (200 mm); `along_length=` sets it.
- A size out of range, or a title that does not fit, raises `ValueError`.

Pass what you measured as `scale_across` and `scale_along` in `RenderOptions`.

## Read DPL back

```python
from datamax_dpl import CommandKind, Label, RenderOptions, Text, explain, render

label = Label(width=60, height=30, elements=[Text(x=3, y=10, text="ART. 4711", font=3)])
explanation = explain(render(label, RenderOptions(model="dmx-600")).data)
for command in explanation.commands:
    if command.kind is CommandKind.RECORD:
        print(command.raw, "|", command.meaning)
print(explanation.label is not None, explanation.problems)
```

`explain` returns an `Explanation`. Its `commands` are `DecodedCommand` objects with `kind` (a
`CommandKind`), `raw` and `meaning`. Its `label` is the rebuilt label, only when the job holds exactly
one label format; a job with more gets a line in `problems` that says so.

Scalable text is read back through the symbol set the job selects (its `ySxx` line, `PC` when it has
none).

## Printer models

```python
from datamax_dpl import Axis, CalibrationKey, Feature, get_profile, list_profiles

print([profile.id for profile in list_profiles()][:3])
profile = get_profile("allegro")
print(profile.name, profile.dpi, profile.max_fields)
print(profile.support(Feature.PDF417).available)
print(profile.calibration.value(CalibrationKey.scale(Axis.ALONG)))
```

`list_profiles` returns every profile, `generic` and `permissive` first. `get_profile` raises
`UnknownModelError` for an id without a profile. A `PrinterProfile` holds what
the command `capabilities` shows:

| Part of the profile                | Type                                                                                                                        |
|------------------------------------|-----------------------------------------------------------------------------------------------------------------------------|
| `family`                           | a `ModelFamily`; the models of a family have the same features                                                              |
| `features`                         | maps every `Feature` to a `Support`: `available`, `min_firmware`, `option`, and as `source` a `Source` (manual or measured) |
| `print_speed` and the other speeds | a `SpeedRange` of `SpeedCode` values                                                                                        |
| `calibration`                      | `CalibrationDefaults`; `.value(...)` reads one by its `CalibrationKey`, for an `Axis`                                       |
| `image_module`, `ram_modules`      | `ImageModule` values                                                                                                        |

Three smaller types belong to a profile too: `Font9PrintShift` is how far a model prints font 9 to the
right, `SoftwareSwitchBits` is the meaning of its software switch bits, and `UndescribedBit` is such a
bit that no setting describes.

## Configuration

`get_config()` returns the merged configuration the command line reads, a `Config` of
`lib_layered_config` with `.as_dict()` and `.get(key, default=...)`. It takes `profile=`,
`start_dir=` and `dotenv_path=`. Nothing else in the library reads it. `print_info()` prints the
package's version and metadata.

## Errors

Everything the package raises on purpose derives from `DatamaxDplError`:

| Exception                   | When                                                                                       |
|-----------------------------|--------------------------------------------------------------------------------------------|
| `LabelRejectedError`        | `render`: the label has an error finding for this model                                    |
| `PrintRefusedError`         | `print_label`: the same, and no printer was opened                                         |
| `MissingFieldError`         | a record lacks a field that a placeholder names; also a `LookupError`                      |
| `UnknownModelError`         | no profile for this model id; also a `LookupError`                                         |
| `BatchTooLargeError`        | the jobs passed `max_job_bytes`; also a `ValueError`                                       |
| `PreviewTooLongError`       | the preview would be too long; also a `ValueError`                                         |
| `ConfigurationError`        | a bad printer URI or setting                                                               |
| `UploadRefusedError`        | the printer did not list a label's images; that label was not sent. Not a `TransportError` |
| `TransportError`            | a printer refuses, cannot be reached or stops answering                                    |
| `PrinterTimeoutError`       | a `TransportError`: no answer, or no complete one, within the timeout                      |
| `AnswerNotEndedError`       | a `PrinterTimeoutError`: an answer was still arriving, so do not ask again at once         |
| `PrinterProtocolError`      | a `TransportError`: an answer the DPL manual does not describe                             |
| `UnsupportedOperationError` | a `TransportError`: the channel cannot do this, such as reading an answer from a file      |

Three exceptions do not derive from it: pydantic's `ValidationError` for a label or options that do not
validate, `lib_layered_config.ConfigError` from `get_config` for a file it cannot read, and a plain
`ValueError` for an argument out of range.

Scalable text in a `symbol_set` without a known code page is a finding, not an exception:
[the label spec](label-spec.md) lists the sets.

## Interfaces to implement yourself

These are protocols: any object with the right methods fits, no base class is needed.

| Protocol           | What it is for                                                                                     |
|--------------------|----------------------------------------------------------------------------------------------------|
| `JobSpool`         | `add`, `seal` and `entries`: keeps the checked records of a [large batch](#large-batches)          |
| `OpenPrinter`      | opens a channel for a URI; `open_printer` is one, and a test can pass its own in `PrinterEndpoint` |
| `PrinterTransport` | the open channel: `send`, `query`, `read_answer`, `peer_closed`, `close`                           |
| `RecordRender`     | renders one label of a job again; `record_renders` and `report.renders()` make them                |
| `Clock`, `Sleep`   | the time functions of the waiting loops, so that a test does not have to wait                      |

`HeldImages` is what one read of the printer's directory found. A render function gets it as `held=`,
so that images the printer already has are not sent again.

`help(datamax_dpl.JobSpool)`, and the same for every other name here, shows the full signatures.
