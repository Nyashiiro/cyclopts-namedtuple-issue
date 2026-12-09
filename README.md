**English** | [简体中文](docs/README_zh.md)

# Cyclopts NamedTuple Field Metadata Issue

This repository reproduces an issue in Cyclopts 5.7.3 where `Parameter` metadata is lost or ignored when a `NamedTuple` is used as a parameter group.

See [ENVIRONMENT.md](./ENVIRONMENT.md) for the full package build hashes, package download URLs, and corresponding upstream source references.

## Table of Contents

- [Background](#background)
- [Environment and Installation](#environment-and-installation)
- [Reproduction and Experiments](#reproduction-and-experiments)
  - [Reproducing the Issue (`repro.py`)](#reproducing-the-issue-repropy)
  - [Control Experiment (`control_dataclass.py`)](#control-experiment-control_dataclasspy)
  - [`get_type_hints` Diagnosis](#get_type_hints-diagnosis)
  - [Verifying the `include_extras=True` Candidate Fix](#verifying-the-include_extrastrue-candidate-fix)
- [Conclusion](#conclusion)

## Background

While building a simple command-line tool with an AI assistant, we observed that field metadata was not taking effect in Cyclopts `NamedTuple` parameter groups:

We defined a parameter group using `NamedTuple` and used `Parameter` within each field's `Annotated` annotation to configure `help`, `group`, and `validator`; field defaults were supplied by assignments such as `= 1280`. At runtime, the `help` and `group` settings in `Parameter` did not correctly control the help output, and the `validator` never appeared to run, yet `[default: 1280]` was displayed correctly.

Moving the validator to the `Parameter` for the entire parameter group produced the expected behavior, but forced the validator to accept the entire group. In contrast, defining an equivalent parameter group with `@dataclass` made all of these settings work correctly. This narrowed our investigation to `NamedTuple` field resolution.

After reviewing the documentation and relevant source code, we hypothesized that the cause might be related to how `get_type_hints()` is called: resolving `NamedTuple` fields may require explicitly passing `include_extras=True`; otherwise, `typing.Annotated` is automatically stripped away, leaving only the plain `T` (the value type).

We therefore created this standalone repository to reproduce the issue independently of the original project, confirm or refute our hypothesis through minimal experiments, and ultimately file an upstream issue with appropriate context.

## Environment and Installation

The issue was observed with:

```version
Python 3.15.2
Cyclopts 5.7.3
```

The virtual environment for the original issue was managed by pixi, with packages installed from conda-forge, so the reproduction procedure below uses pixi.

Alternative reproduction procedures:

- To reproduce with venv, see [REPRODUCE_VENV.md](docs/REPRODUCE_VENV.md).
- To reproduce with uv, see [REPRODUCE_UV.md](docs/REPRODUCE_UV.md).

## Reproduction and Experiments

First, confirm the versions:

```bash
pixi run python --version
pixi run python -c "import importlib.metadata; print(importlib.metadata.version('cyclopts'))"
# Expected output
# Python 3.15.2
# 5.7.3
```

### Reproducing the Issue (`repro.py`)

Run:

```bash
pixi run python repro.py --help
pixi run python repro.py --width 640
pixi run python repro.py --width 0
```

In `repro.py`, we use:

```python
output_group = Group("Output")  # line 14

# line 17 ~ 30
def validate_width(type_, value: int) -> None:
    if value <= 0:
        raise ValueError("Width must be greater than zero.")


class ImageOptions(NamedTuple):
    width: Annotated[
        int,
        Parameter(
            group=output_group,
            help="Output width in pixels.",
            validator=validate_width,
        ),
    ] = 1280


# ......
# line 47 ~ 52
@app.default
def cli(
    source: str = "frame.png",
    options: Annotated[ImageOptions, Parameter(name="*")] = ImageOptions(),
) -> None:
    print(resize_image(source, options.width))
```

The expected output is therefore:

| Command | Expected result |
| --- | --- |
| `repro.py --help` | The help entry for `WIDTH` appears under the `Output` group and includes `Output width in pixels.` |
| `repro.py --width 640` | Outputs `... -> 640x360` normally and exits with code 0 |
| `repro.py --width 0` | Validation fails; the command reports `Width must be greater than zero.` and exits with a code other than 0 |

The actual output, however, is:

```text
> repro.py --help
Usage: repro.py [ARGS]

╭─ Commands ───────────────────────────────────────────────────────────────────────────────────────────────────────────╮
│ --help (-h)  Display this message and exit.                                                                          │
│ --version    Display application version.                                                                            │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
╭─ Parameters ─────────────────────────────────────────────────────────────────────────────────────────────────────────╮
│ SOURCE --source  [default: frame.png]                                                                                │
│ WIDTH --width    [default: 1280]                                                                                     │
╰──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────╯
> repro.py --width 640
frame.png: 1920x1080 -> 640x360
> repro.py --width 0
frame.png: 1920x1080 -> 0x0
```

### Control Experiment (`control_dataclass.py`)

To rule out any influence from the application function, field defaults, `Parameter(name="*")`, and the `Parameter` configuration itself, we added `control_dataclass.py`. Apart from changing the parameter group from `NamedTuple` to `@dataclass`, its fields, defaults, validator, and application logic are identical to those in `repro.py`:

```diff
- class ImageOptions(NamedTuple):
+ @dataclass
+ class ImageOptions:
    width: Annotated[
        int,
        Parameter(
            group=output_group,
            help="Output width in pixels.",
            validator=validate_width,
        ),
    ] = 1280
```

Run:

```bash
pixi run python control_dataclass.py --help
pixi run python control_dataclass.py --width 640
pixi run python control_dataclass.py --width 0
```

| Check | dataclass control result |
| --- | --- |
| `--help` | `WIDTH` appears in the `Output` group, and its help text is displayed correctly |
| `--width 640` | Outputs `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | Reports `Width must be greater than zero.` and exits with code 2 |

### `get_type_hints` Diagnosis

We added `diagnose_type_hints.py` to directly compare field resolution for the two parameter-group types under different `include_extras` settings:

```bash
pixi run python diagnose_type_hints.py
```

The results are as follows:

| Parameter group | `include_extras` | Resolution result for `width` | Number of `Parameter` objects |
| --- | --- | --- | --- |
| NamedTuple | `False` | `int` | 0 |
| NamedTuple | `True` | `Annotated[int, Parameter(...)]` | 1 |
| dataclass | `False` | `int` | 0 |
| dataclass | `True` | `Annotated[int, Parameter(...)]` | 1 |

This shows that stripping `Annotated` metadata by default is general `get_type_hints()` behavior, not something specific to `NamedTuple`. We therefore examined the field-resolution paths Cyclopts uses for the two parameter-group types.

In Cyclopts 5.7.3's `cyclopts/field_info.py`, the NamedTuple path is:

```python
def _namedtuple_field_infos(hint) -> dict[str, FieldInfo]:
    out = {}
    type_hints = get_type_hints(hint)
    # ...
```

The dataclass path, by contrast, explicitly preserves extras:

```python
def _dataclass_field_infos(hint) -> dict[str, FieldInfo]:
    # ...
    type_hints = get_type_hints(hint, include_extras=True)
    # ...
```

This is consistent with the preceding experimental results: the dataclass path preserves `Parameter`, while the NamedTuple path strips it during field resolution.

### Verifying the `include_extras=True` Candidate Fix

To test whether this difference explains the issue, we added `verify_include_extras.py`. The script monkey-patches the NamedTuple field-resolution function only in the current process and does not modify the installed package; the commands under test are still imported unchanged from `repro.py`.

The candidate fix changes just one line:

```diff
- type_hints = get_type_hints(hint)
+ type_hints = get_type_hints(hint, include_extras=True)
```

We then reran the same checks as in the original reproduction:

```bash
pixi run python verify_include_extras.py --help
pixi run python verify_include_extras.py --width 640
pixi run python verify_include_extras.py --width 0
```

Observed results:

| Check | Patched NamedTuple |
| --- | --- |
| `--help` | Both the `Output` group and the field help text are restored |
| Default value | `[default: 1280]` remains correct |
| `--width 640` | Outputs `frame.png: 1920x1080 -> 640x360` normally |
| `--width 0` | Reports `Width must be greater than zero.` and exits with code 2 |

Thus, in this minimal reproduction, passing `include_extras=True` when resolving NamedTuple fields restores the `help` and `group` settings and the field-level `validator` simultaneously, confirming our hypothesis about the immediate cause.

## Conclusion

Cyclopts 5.7.3 can identify fields and their default values in a NamedTuple, but its field-resolution path does not preserve the `Parameter` metadata in `Annotated`. The same configuration works correctly with a dataclass, while adding `include_extras=True` solely to the NamedTuple resolution path restores the help grouping, help text, and field validation in this reproduction.

These results have been consistently verified in a Pixi-managed conda-forge environment and in PyPI virtual environments managed by venv and uv.
