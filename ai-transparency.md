# AI transparency

The author and owner of this project is the human, [@bitranox](https://github.com/bitranox). The
design decisions are theirs, and they answer for everything published here. An AI assistant
(Claude, run through the Claude Code CLI) was used as a tool under their direction, for much of
the typing and the legwork. This page says where, so you can weigh the work on its merits. The
general reasoning is in [ai-stance.md](ai-stance.md).

## The human's part

- The problem: driving old Datamax label printers from scripts and from LLM agents, with a label
  format a person or a model can write, and without finding out on the printer that a model has
  no circles or no metric formats.
- The shape of the solution: a JSON label model in millimetres with DPL's bottom-up coordinates;
  one profile per model from the 1998 DPL manual, with `generic` and `permissive` beside them;
  a documented fallback per missing feature and a policy to choose between degrading and
  refusing; JSON envelopes and meaningful exit codes (0 done, 1 refused, 2 could not run,
  130 interrupted, 141 when the reader of the output went away) for machine callers; tcp, serial,
  device file, file and stdout transports; a preview to check output without guessing.
- The layering (domain, application, adapters, composition, enforced by import-linter), strict
  typing, the test rules (real sockets and pseudo-terminals instead of patched internals), and the
  release pipeline.
- What the package builds on: Nimbus Sans, unmodified, for the preview's lettering, and JSON read
  through pydantic-core, which has builds for the free-threaded Python versions.
- Directing and reviewing the work. All code is always reviewed by hand. Commits go out under the
  human's name.

## Where the AI was used

- Drafting `docs/dpl-reference.md`, the project's own summary of the DPL manual, for the human
  to review. Where the manual contradicts itself, that file names the reading taken.
- Writing the modules, tests and documentation to the human's design, and keeping the docs in
  step with the code. Tests hold part of that: the Python examples in `docs/library.md` and the
  JSON examples in `docs/label-spec.md` run in the test suite, the tables in
  `docs/capabilities.md` are generated from the code, and the skill is compared with the command
  line.
- Laying out options at decision points for the human to choose from.

None of the decisions, and none of the accountability, were the AI's.

## What has been checked, and what has not

The gate is `make test`, on Linux and on Windows: Ruff, Pyright in strict mode, import-linter,
Bandit, pip-audit and Pytest with coverage, including the doctests in the source. A release also
needs a passing `make test-all` for exactly the released files, which runs Pytest and Pyright on
every supported Python version.

The end-to-end tests are part of that run. None of them needs a printer:

- `tests/test_cli_transport_e2e.py` runs the commands as they are shipped, against a file and
  against a printer server on 127.0.0.1: printing, `status`, `memory` and a printer that stays
  silent.
- `tests/test_module_entry.py`, `tests/test_broken_pipe.py` and `tests/test_status_cycles.py` start
  the program as a process of its own.

GitHub Actions does not run on every push. It has three workflows:

- `default_cicd_public.yml`, every night or started by hand: the checks above on Linux, macOS and
  Windows with Python 3.10 to 3.15 (a pip-audit finding only warns there), the built package
  installed into a clean environment, and the notebook `notebooks/Quickstart.ipynb`.
- `codeql.yml`, once a week or started by hand: CodeQL code scanning.
- `default_release_public.yml`, on a version tag: builds the package and publishes it to PyPI. It
  runs no tests.

Test labels were printed on one real printer, an Allegro 2 (text, lines, boxes, images,
rotation, four barcode types, QR Codes, label lengths, overlapping fields (XOR), cutter and stop
positions, continuous media, font 9 widths and alignment). What has NOT been checked: every other model, halved
images, merged fields and which stop setting wins. Everything else the code writes follows the
manual and passes the tests against simulated printers. The README says so too.

## Checking it yourself

- The source is in `src/datamax_dpl/`; the module map is in
  [docs/systemdesign/module_reference.md](docs/systemdesign/module_reference.md).
- `datamax-dpl explain` decodes any DPL file command by command, so you can compare the output
  with your own manual.
- The tests are in `tests/`. Run `make test`.

If something does not line up, open an issue.

## License

The code and text are under the MIT License (see [LICENSE](LICENSE)). Anthropic's terms put
ownership of model output with the user, so the human owns this and answers for it.

The preview font is neither the human's nor the AI's work: Nimbus Sans Bold by URW ships unmodified
under the GNU AGPL 3 with a font exception (see
[LICENSE-NimbusSans.txt](src/datamax_dpl/adapters/preview/fonts/LICENSE-NimbusSans.txt)).
