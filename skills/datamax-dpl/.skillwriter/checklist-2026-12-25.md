# Skill review: statements the program contradicts

Type: reference skill. Change: factual corrections in `SKILL.md` and three reference pages.

## Change

- `detect`: exits 0 whenever it could ask, never 1; a silent printer gives every real model as a
  candidate, so the evidence is read first. The three requests it sends are named.
- `file:` appends; `render -o` replaces.
- `D11` is sent on every model except the `dmx-600` and `dmx-800`.
- Which line number an error in a data file gives: the line to repair for JSON Lines only.
- A QR Code taller than the label gets `element_past_label_edge`.
- `get_config` raises `lib_layered_config.ConfigError`, which is no `DatamaxDplError`.

## Commands executed

- [x] `detect` against a server on 127.0.0.1 that accepts and never answers: exit 0, 18 candidates,
      three null evidence fields; the server received `<STX>k`, `<STX>v`, `<STX>KQ`.
- [x] `suggest_profiles` over 144 combinations of evidence: never fewer than one candidate.
- [x] `print --printer file:` twice into one path: 67, then 134 bytes; `explain` lists both formats
      and exits 1. `render -o` twice: 67 bytes each time.
- [x] `render` of one label for all 20 profiles: `D11` in 18, none in `dmx-600` and `dmx-800`.
- [x] `validate` with faulty CSV rows on lines 2, 3 and 5: the messages name 1, 2 and 4. JSON array
      broken on line 3: the message names line 1. JSON Lines broken on line 2: line 2.
- [x] `validate` of a 2331-byte QR Code at 4 dots on a 55 mm label: warning, exit 0; with
      `--policy strict` error, exit 1.
- [x] `get_config` with a malformed `.env`: `LayerLoadError`, a `ConfigError`, not a
      `DatamaxDplError`.

## Probe

Eight questions, one per correction and one on the exit codes, over `SKILL.md`, the exit code,
label JSON and library pages; tiers opus and haiku, one run each on the old text and two rounds on
the new one (6 runs).

- [x] RED: both tiers answered from the false statements: `detect` "only reads status", exit 1 for
      no model, `D11` on a dmx-600, a too tall QR Code "gets no finding". Whether `file:` appends
      and what `get_config` raises: not stated.
- [x] GREEN, first round: all eight right on both tiers. Gaps closed: the exit code list gave 2 for
      a silent printer without the `detect` exception; the default of the other models was
      implied; "cannot read" did not cover a malformed file; what `explain` still shows.
- [x] GREEN, second round on the closed gaps: all eight right on both tiers, each with a quote.
- [x] No answer of the old text that was right is missing on the new one.
- Skill gaps declined:
  - The number of real models: the model list is in `SKILL.md`, and `models` prints it.
  - Steps for "check the channel": the reasons field names them, and the URI forms are in step 4.
  - The size of a dot in mm: `capabilities MODEL` gives the dpi, as the text says.
  - How to find the fault in a broken JSON array: any JSON parser does it.
  - The exit code when several models are left: "exits 0 whenever it could ask" covers it.

The added lines were read for width, open fences and references that point at the wrong sentence.

Decisions: none - corrections of facts, no rule added or removed
