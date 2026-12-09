[English](../README.md) | **简体中文**

# Cyclopts NamedTuple 字段元数据问题

本仓库用于复现 Cyclopts 5.7.3 使用 NamedTuple 作为参数组时 Parameter 元数据丢失/未生效的问题。

完整构建哈希、包下载地址及对应上游源码锚点见 [ENVIRONMENT.md](../ENVIRONMENT.md)。

## 目录

- [背景](#背景)
- [环境与安装](#环境与安装)
- [复现与实验过程](#复现与实验过程)
  - [问题复现（repro.py）](#问题复现repropy)
  - [对照实验（control_dataclass.py）](#对照实验control_dataclasspy)
  - [`get_type_hints` 诊断](#get_type_hints-诊断)
  - [`include_extras=True` 候选修复验证](#include_extrastrue-候选修复验证)
- [结论](#结论)

## 背景

我和 AI 助手在搭建一个简单的命令行工具时，发现 Cyclopts 的 `NamedTuple` 参数组存在字段元数据未生效的现象：

我们使用 `NamedTuple` 定义参数组，并在字段的 `Annotated` 中通过 `Parameter` 配置 `help`、`group` 和 `validator`；字段默认值则由字段赋值 `= 1280` 提供。实际运行时，`Parameter` 中的 `help` 和 `group` 没有正确控制帮助页面，`validator` 似乎也从未执行，但 `[default: 1280]` 显示正常。

将校验器移到整个参数组的 `Parameter` 上后，它可以产生预期的行为，但校验器因此被迫接收整个参数组。另一方面，改用 `@dataclass` 定义相同语义的参数组时，这些配置可以正常工作。这让我们把问题范围收缩到 `NamedTuple` 的字段解析。

查阅文档和相关源码后，我们猜测原因可能与 `get_type_hints()` 的调用方式有关：解析 `NamedTuple` 字段时可能需要显式传入 `include_extras=True`，否则就会自动剥离 `typing.Annotated`，只留下纯 `T`（值类型）。

因此，我们建立了这个独立仓库，希望脱离原项目复现问题，并通过最小实验验证或证伪上述猜想，最终向上游提交包含合理上下文的 issue。

## 环境与安装

上述问题发生时使用
```version
Python 3.15.2
Cyclopts 5.7.3
```

原问题的虚拟环境由 pixi 管理，包从 conda-forge 安装，因此下述复现路径使用 pixi 操作。

其他复现路径：

- 使用 venv 复现见 [REPRODUCE_VENV_zh.md](REPRODUCE_VENV_zh.md)。
- 使用 uv 复现见 [REPRODUCE_UV_zh.md](REPRODUCE_UV_zh.md)。

## 复现与实验过程

先确认版本
```bash
pixi run python --version
pixi run python -c "import importlib.metadata; print(importlib.metadata.version('cyclopts'))"
# 预期返回 
# Python 3.15.2
# 5.7.3
```

### 问题复现（repro.py）

执行
```bash
pixi run python repro.py --help
pixi run python repro.py --width 640
pixi run python repro.py --width 0
```


在 repro.py 中，我们使用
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

因此预期输出是

| 命令 | 预期 |
| --- | --- |
| `repro.py --help` | WIDTH 位于 `Output` 分组下，且显示 `Output width in pixels.` |
| `repro.py --width 640` | 正常输出 `... -> 640x360`，退出码 0 |
| `repro.py --width 0` | 校验失败，报 `Width must be greater than zero.`，退出码非 0 |

但实测输出为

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

### 对照实验（control_dataclass.py）

为了排除业务函数、字段默认值、`Parameter(name="*")` 以及 `Parameter` 配置本身的影响，
我们新增 `control_dataclass.py`。除将参数组从 `NamedTuple` 改为 `@dataclass` 外，
字段、默认值、校验器和业务逻辑均与 `repro.py` 保持一致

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

执行：

```bash
pixi run python control_dataclass.py --help
pixi run python control_dataclass.py --width 640
pixi run python control_dataclass.py --width 0
```

| 检查 | dataclass 对照结果 |
| --- | --- |
| `--help` | `WIDTH` 位于 `Output` 分组，帮助文本正常 |
| `--width 640` | 输出 `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | 报 `Width must be greater than zero.`，退出码为 2 |

### `get_type_hints` 诊断

我们新增 `diagnose_type_hints.py`，直接比较两种参数组在不同 `include_extras` 设置下的字段解析结果：

```bash
pixi run python diagnose_type_hints.py
```

结果如下：

| 参数组 | `include_extras` | `width` 的解析结果 | `Parameter` 数量 |
| --- | --- | --- | --- |
| NamedTuple | `False` | `int` | 0 |
| NamedTuple | `True` | `Annotated[int, Parameter(...)]` | 1 |
| dataclass | `False` | `int` | 0 |
| dataclass | `True` | `Annotated[int, Parameter(...)]` | 1 |

这说明，默认剥离 `Annotated` 元数据是 `get_type_hints()` 的通用行为，
并非 NamedTuple 自身特殊。因此，我们继续检查 Cyclopts 对两种参数组采用的字段解析路径。

在 Cyclopts 5.7.3 的 `cyclopts/field_info.py` 中，NamedTuple 路径为：

```python
def _namedtuple_field_infos(hint) -> dict[str, FieldInfo]:
    out = {}
    type_hints = get_type_hints(hint)
    # ...
```

dataclass 路径则显式保留了 extras：

```python
def _dataclass_field_infos(hint) -> dict[str, FieldInfo]:
    # ...
    type_hints = get_type_hints(hint, include_extras=True)
    # ...
```

这与前面的实验结果一致：dataclass 路径保留了 `Parameter`，
NamedTuple 路径则在字段解析时将其剥离。

### `include_extras=True` 候选修复验证

为了验证这个差异是否能够解释问题，我们新增 `verify_include_extras.py`。
该脚本仅在当前进程中猴子补丁 NamedTuple 字段解析函数，不修改安装包；
被测试的命令仍然原样从 `repro.py` 导入。

候选修改只有一行：

```diff
- type_hints = get_type_hints(hint)
+ type_hints = get_type_hints(hint, include_extras=True)
```

重新执行与原始复现相同的检查：

```bash
pixi run python verify_include_extras.py --help
pixi run python verify_include_extras.py --width 640
pixi run python verify_include_extras.py --width 0
```

实测结果：

| 检查 | 打补丁后的 NamedTuple |
| --- | --- |
| `--help` | `Output` 分组和字段帮助文本均恢复 |
| 默认值 | `[default: 1280]` 保持正常 |
| `--width 640` | 正常输出 `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | 报 `Width must be greater than zero.`，退出码为 2 |

因此，在这个最小复现中，为 NamedTuple 字段解析传入
`include_extras=True`，可以同时恢复 `help`、`group` 和字段级 `validator`，
验证了我们对直接原因的猜想。

## 结论

Cyclopts 5.7.3 能从 NamedTuple 中识别字段及其默认值，但其字段解析路径没有保留 `Annotated` 中的 `Parameter` 元数据。
相同配置在 dataclass 中正常，
而仅为 NamedTuple 解析路径补充 `include_extras=True` 后，本复现中的帮助分组、帮助文本和字段校验均恢复正常。

以上结果已在 Pixi 管理的 conda-forge 环境，以及 venv 和 uv 管理的 PyPI 虚拟环境中得到一致验证。
