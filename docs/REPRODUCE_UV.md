**English** | [简体中文](REPRODUCE_UV_zh.md)

# Reproducing the Cyclopts NamedTuple Field Metadata Issue with uv

See [README.md](../README.md) for the main reproduction procedure.
This guide instead uses `uv` to create a virtual environment and installs the same version of Cyclopts from PyPI, in order to check whether the issue depends on the package source or environment management tool.

The experimental scripts, sequence of steps, and success criteria are the same as in the main document. Run all commands below from the repository root.
This procedure is also run automatically by this repository's CI on Linux, Windows, and macOS.

## Create the Environment and Install Dependencies

Python 3.11 or later and `uv` are required. In Git Bash on Windows, run:

```bash
uv venv .venv
uv pip install --python .venv/Scripts/python.exe cyclopts==5.7.3
```

On Linux or macOS, replace `.venv/Scripts/python.exe` in the subsequent commands with `.venv/bin/python`.

Confirm the interpreter and package versions:

```bash
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -c "import importlib.metadata; print(importlib.metadata.version('cyclopts'))"
```

The second command should output:

```text
5.7.3
```

## 1. Reproduce the NamedTuple Issue

```bash
.venv/Scripts/python.exe repro.py --help
.venv/Scripts/python.exe repro.py --width 640
.venv/Scripts/python.exe repro.py --width 0
```

All `Parameter` settings on the field should take effect, but the actual results are:

| Check | Actual NamedTuple result |
| --- | --- |
| `--help` | `WIDTH` is not placed in the `Output` group, and `Output width in pixels.` is not displayed |
| Default value | `[default: 1280]` is displayed correctly |
| `--width 640` | Outputs `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | The field validator does not run, so the command incorrectly outputs `frame.png: 1920x1080 -> 0x0` and exits with code 0 |

## 2. Run the dataclass Control

```bash
.venv/Scripts/python.exe control_dataclass.py --help
.venv/Scripts/python.exe control_dataclass.py --width 640
.venv/Scripts/python.exe control_dataclass.py --width 0
```

Except for the parameter-group type, this script uses the same fields, defaults, validator, and application logic as `repro.py`. The observed results are:

| Check | dataclass control result |
| --- | --- |
| `--help` | `WIDTH` appears in the `Output` group, and its field help text is displayed correctly |
| `--width 640` | Outputs `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | Reports `Width must be greater than zero.` and exits with code 2 |

## 3. Diagnose `get_type_hints` Behavior

```bash
.venv/Scripts/python.exe diagnose_type_hints.py
```

Both parameter-group types should behave identically: with `include_extras=False`, `width` resolves only to `int`, and no `Parameter` is present; with `include_extras=True`, both resolve to `Annotated[int, Parameter(...)]`, and exactly one `Parameter` is present.

This shows that stripping `Annotated` metadata is general `get_type_hints()` behavior; the difference lies in how Cyclopts calls it when resolving the two parameter-group types.

## 4. Verify the `include_extras=True` Candidate Fix

```bash
.venv/Scripts/python.exe verify_include_extras.py --help
.venv/Scripts/python.exe verify_include_extras.py --width 640
.venv/Scripts/python.exe verify_include_extras.py --width 0
```

The script monkey-patches the NamedTuple field-resolution function only in the current process and does not modify the Cyclopts installation in `.venv`. The candidate fix is equivalent to:

```diff
- type_hints = get_type_hints(hint)
+ type_hints = get_type_hints(hint, include_extras=True)
```

With the patch applied, the `Output` group, field help text, and field-level validator are all restored; `[default: 1280]` remains correct, and `--width 0` is rejected with exit code 2.

## Conclusion

Using Cyclopts 5.7.3 from PyPI in a `uv`-managed virtual environment produces the same results as the main Pixi/conda-forge procedure:

NamedTuple fields and their default values are recognized, but the `Parameter` metadata in each field's `Annotated` annotation is discarded. The dataclass control works correctly, and adding `include_extras=True` solely to the NamedTuple resolution path restores the behavior covered by this reproduction.

See the [main document](../README.md) for the full output and source-code analysis.
