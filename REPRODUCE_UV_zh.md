[English](REPRODUCE_UV.md) | **简体中文**

# 使用 uv 复现 Cyclopts NamedTuple 字段元数据问题

主复现流程见 [README_zh.md](README_zh.md)。
本文改用 `uv` 创建虚拟环境，并从 PyPI 安装相同版本的 Cyclopts，
以检查问题是否与包来源或环境管理工具有关。

实验脚本、操作顺序和判断标准与主文档一致。以下命令均从仓库根目录执行。
该流程也由本仓库 CI 在 Linux、Windows 和 macOS 上自动执行。

## 创建环境并安装依赖

需要 Python 3.11 或更高版本，并安装 `uv`。在 Windows 的 Git Bash 中执行：

```bash
uv venv .venv
uv pip install --python .venv/Scripts/python.exe cyclopts==5.7.3
```

在 Linux 或 macOS 上，将后续命令中的 `.venv/Scripts/python.exe`
替换为 `.venv/bin/python`。

确认解释器和软件包版本：

```bash
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -c "import importlib.metadata; print(importlib.metadata.version('cyclopts'))"
```

第二条命令应输出：

```text
5.7.3
```

## 1. 复现 NamedTuple 问题

```bash
.venv/Scripts/python.exe repro.py --help
.venv/Scripts/python.exe repro.py --width 640
.venv/Scripts/python.exe repro.py --width 0
```

预期字段上的 `Parameter` 配置应当全部生效，但实际结果为：

| 检查 | NamedTuple 实际结果 |
| --- | --- |
| `--help` | `WIDTH` 没有进入 `Output` 分组，也没有显示 `Output width in pixels.` |
| 默认值 | `[default: 1280]` 正常显示 |
| `--width 640` | 输出 `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | 字段校验没有执行，错误地输出 `frame.png: 1920x1080 -> 0x0`，退出码为 0 |

## 2. 执行 dataclass 对照

```bash
.venv/Scripts/python.exe control_dataclass.py --help
.venv/Scripts/python.exe control_dataclass.py --width 640
.venv/Scripts/python.exe control_dataclass.py --width 0
```

除参数组类型外，该脚本与 `repro.py` 使用相同的字段、默认值、校验器和业务逻辑。
实测结果为：

| 检查 | dataclass 对照结果 |
| --- | --- |
| `--help` | `WIDTH` 位于 `Output` 分组，字段帮助文本正常 |
| `--width 640` | 输出 `frame.png: 1920x1080 -> 640x360` |
| `--width 0` | 报 `Width must be greater than zero.`，退出码为 2 |

## 3. 诊断 `get_type_hints` 行为

```bash
.venv/Scripts/python.exe diagnose_type_hints.py
```

应看到两种参数组具有一致行为：`include_extras=False` 时，`width`
只保留为 `int`，找不到 `Parameter`；
`include_extras=True` 时，两者都恢复为 `Annotated[int, Parameter(...)]`，并能找到一个 `Parameter`。

这说明剥离 `Annotated` 元数据是 `get_type_hints()` 的通用行为，
差异来自 Cyclopts 解析两种参数组时的调用方式。

## 4. 验证 `include_extras=True` 候选修复

```bash
.venv/Scripts/python.exe verify_include_extras.py --help
.venv/Scripts/python.exe verify_include_extras.py --width 640
.venv/Scripts/python.exe verify_include_extras.py --width 0
```

该脚本只在当前进程中猴子补丁 NamedTuple 字段解析函数，不会修改 `.venv` 中安装的 Cyclopts。
候选修改等价于：

```diff
- type_hints = get_type_hints(hint)
+ type_hints = get_type_hints(hint, include_extras=True)
```

补丁后，`Output` 分组、字段帮助文本和字段级校验器均恢复正常，
`[default: 1280]` 仍保持正常；`--width 0` 被拒绝并以退出码 2 结束。

## 结论

在 `uv` 管理的虚拟环境和 PyPI 发布的 Cyclopts 5.7.3 上，可以观察到与 Pixi/conda-forge 主流程一致的结果：

NamedTuple 的字段和默认值能够识别，但字段 `Annotated` 中的 `Parameter` 元数据被丢弃；dataclass 对照正常，仅为 NamedTuple 解析路径补充 `include_extras=True` 即可恢复本复现涉及的行为。

完整输出和源码分析见 [主文档](README_zh.md)。
