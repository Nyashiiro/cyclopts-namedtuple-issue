from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import tempfile
import tomllib
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "ci.toml"


@dataclass(frozen=True)
class Check:
    name: str
    script: str
    args: tuple[str, ...] = ()
    exit_code: int = 0
    contains: tuple[str, ...] = ()
    not_contains: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> Check:
        return cls(
            name=raw["name"],
            script=raw["script"],
            args=tuple(raw.get("args", ())),
            exit_code=raw.get("exit_code", 0),
            contains=tuple(raw.get("contains", ())),
            not_contains=tuple(raw.get("not_contains", ())),
        )


def execute(command: list[str]) -> subprocess.CompletedProcess[str]:
    print(f"$ {shlex.join(command)}", flush=True)
    return subprocess.run(
        command,
        cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def require_success(result: subprocess.CompletedProcess[str]) -> None:
    if result.returncode == 0:
        return
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    raise RuntimeError(f"Command failed with exit code {result.returncode}")


class EnvironmentAdapter(ABC):
    name: str

    def __init__(self, dependencies: tuple[str, ...], workspace: Path) -> None:
        self.dependencies = dependencies
        self.workspace = workspace

    @abstractmethod
    def prepare(self) -> None:
        pass

    @abstractmethod
    def python_command(self) -> list[str]:
        pass

    def command_for(self, check: Check) -> list[str]:
        return [*self.python_command(), str(ROOT / check.script), *check.args]


class VenvAdapter(EnvironmentAdapter):
    name = "venv"

    def __init__(self, dependencies: tuple[str, ...], workspace: Path) -> None:
        super().__init__(dependencies, workspace)
        self.environment = workspace / "venv"
        self.python = self.environment / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python"
        )

    def prepare(self) -> None:
        require_success(execute([sys.executable, "-m", "venv", str(self.environment)]))
        require_success(
            execute([
                str(self.python),
                "-m",
                "pip",
                "install",
                *self.dependencies,
            ])
        )

    def python_command(self) -> list[str]:
        return [str(self.python)]


class UvAdapter(VenvAdapter):
    name = "uv"

    def __init__(self, dependencies: tuple[str, ...], workspace: Path) -> None:
        super().__init__(dependencies, workspace)
        self.environment = workspace / "uv"
        self.python = self.environment / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python"
        )

    def prepare(self) -> None:
        require_success(
            execute(["uv", "venv", "--python", sys.executable, str(self.environment)])
        )
        require_success(
            execute([
                "uv",
                "pip",
                "install",
                "--python",
                str(self.python),
                *self.dependencies,
            ])
        )


class PixiAdapter(EnvironmentAdapter):
    name = "pixi"

    def prepare(self) -> None:
        require_success(
            execute([
                "pixi",
                "install",
                "--frozen",
                "--manifest-path",
                str(ROOT / "pyproject.toml"),
            ])
        )

    def python_command(self) -> list[str]:
        return [
            "pixi",
            "run",
            "--frozen",
            "--manifest-path",
            str(ROOT / "pyproject.toml"),
            "python",
        ]


ADAPTERS: dict[str, type[EnvironmentAdapter]] = {
    VenvAdapter.name: VenvAdapter,
    UvAdapter.name: UvAdapter,
    PixiAdapter.name: PixiAdapter,
}


def load_dependencies() -> tuple[str, ...]:
    with (ROOT / "pyproject.toml").open("rb") as stream:
        manifest = tomllib.load(stream)
    return tuple(manifest["project"]["dependencies"])


def load_config(path: Path) -> tuple[list[str], list[Check]]:
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    environments = config["environments"]
    unknown = set(environments) - ADAPTERS.keys()
    if unknown:
        raise ValueError(f"Unknown environments: {', '.join(sorted(unknown))}")
    return environments, [Check.from_mapping(raw) for raw in config["checks"]]


def run_check(adapter: EnvironmentAdapter, check: Check) -> bool:
    result = execute(adapter.command_for(check))
    output = result.stdout + result.stderr
    problems = []
    if result.returncode != check.exit_code:
        problems.append(
            f"expected exit code {check.exit_code}, got {result.returncode}"
        )
    problems.extend(f"missing output: {text!r}" for text in check.contains if text not in output)
    problems.extend(
        f"unexpected output: {text!r}" for text in check.not_contains if text in output
    )
    if not problems:
        print(f"PASS {check.name}", flush=True)
        return True

    print(f"FAIL {check.name}", file=sys.stderr)
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--environment", choices=tuple(ADAPTERS))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    environments, checks = load_config(args.config)
    if args.environment:
        if args.environment not in environments:
            raise SystemExit(f"Environment {args.environment!r} is disabled in {args.config}")
        environments = [args.environment]

    dependencies = load_dependencies()
    failures = 0
    with tempfile.TemporaryDirectory(prefix="reproduction-ci-") as temporary:
        for name in environments:
            print(f"\n=== {name} ===", flush=True)
            adapter = ADAPTERS[name](dependencies, Path(temporary))
            try:
                adapter.prepare()
            except RuntimeError as error:
                failures += 1
                print(f"FAIL {name} setup: {error}", file=sys.stderr)
                continue
            for check in checks:
                failures += not run_check(adapter, check)

    print(f"\nCI result: {failures} failure(s)")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
