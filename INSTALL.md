# Installing datamax-dpl

[Back to the README](README.md)

## Install or update uv

Linux and macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

You already have uv? Update it:

```bash
uv self update
```

If that answers "Self-update is only available for uv binaries installed via the standalone
installation scripts", a package manager installed uv: update it there, for example with
`brew upgrade uv` or `winget upgrade astral-sh.uv`.

## Install datamax-dpl

datamax-dpl runs on Python 3.10 to 3.15. You do not need to install Python yourself, uv brings 3.15
along:

```bash
uv tool install --managed-python --python 3.15 --exclude-newer "7 days" --exclude-newer-package "datamax-dpl=false" --exclude-newer-package "lib-cli-exit-tools=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-log-rich=false" datamax-dpl
```

- `--managed-python --python 3.15`: uv downloads its own Python 3.15. The Python of your system is not
  used or changed.
- `--exclude-newer "7 days"`: a cooldown. Packages released in the last seven days are skipped, so a
  hijacked release that is pulled within that time never reaches you.
- `--exclude-newer-package "datamax-dpl=false"`: the cooldown applies to the dependencies, not to
  datamax-dpl itself. The other packages named this way come from the same author.

If the shell does not find the command afterwards, run `uv tool update-shell` and open a new shell.

Check the installation:

```bash
datamax-dpl --version
```

Serial printers need nothing more. [The command line](docs/usage.md) describes the commands.

Try it without installing:

```bash
uvx --managed-python --python 3.15 --exclude-newer "7 days" --exclude-newer-package "datamax-dpl=false" --exclude-newer-package "lib-cli-exit-tools=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-log-rich=false" datamax-dpl --help
```

## Lettered previews

The command `preview` draws a label as a PNG. Without the `preview` extra the texts in it are grey
cells; with it they are readable, umlauts included. The extra adds Pillow and needs Python 3.11 or
newer. Install datamax-dpl with it, also over an existing installation:

```bash
uv tool install --managed-python --python 3.15 --exclude-newer "7 days" --exclude-newer-package "datamax-dpl=false" --exclude-newer-package "lib-cli-exit-tools=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-log-rich=false" "datamax-dpl[preview]"
```

The texts are drawn in Nimbus Sans Bold, which comes with the package. The font has its own licence,
the GNU AGPL 3 with a font exception:
[LICENSE-NimbusSans.txt](src/datamax_dpl/adapters/preview/fonts/LICENSE-NimbusSans.txt).

## Use datamax-dpl as a library

Create a project, or go to yours:

```bash
uv init --managed-python --python 3.15 myproject
cd myproject
```

Add the cooldown to its `pyproject.toml`:

```toml
[tool.uv]
exclude-newer = "7 days"
exclude-newer-package = { datamax-dpl = false, lib-cli-exit-tools = false, lib-layered-config = false, lib-log-rich = false }
python-preference = "only-managed"
```

Add datamax-dpl, or `"datamax-dpl[preview]"` for [lettered previews](#lettered-previews):

```bash
uv add datamax-dpl
```

Update it later:

```bash
uv lock --upgrade-package datamax-dpl
uv sync
```

[The Python API](docs/library.md) has examples for every task. `python -m datamax_dpl` runs the command
line in the project's environment.

## From source

The repository commits a `uv.lock`, which pins every package, transitive ones included, to an exact
version and file hash. This installs exactly that set:

```bash
git clone https://github.com/bitranox/datamax-dpl.git
cd datamax-dpl
uv sync --managed-python --python 3.15 --locked
uv run datamax-dpl --help
```

The published package declares only lower bounds for its dependencies, so an install from PyPI
takes the newest release of each one that the cooldown allows.

To work on datamax-dpl itself, see [DEVELOPMENT.md](DEVELOPMENT.md).

## Update

```bash
uv tool upgrade datamax-dpl
```

The Python version, the cooldown and the extra you installed with are kept.

## Uninstall

```bash
uv tool uninstall datamax-dpl
```

Configuration files you created with `config-deploy` stay; [CONFIG.md](CONFIG.md#file-locations)
lists where they are.
