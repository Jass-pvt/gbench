# -*- coding: utf-8 -*-
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Read-only environment diagnostics for gbench."""

import argparse
import ast
import importlib.util
import sys
from pathlib import Path

MIN_PYTHON = (3, 11)

# Distribution-independent import names for gbench's core dependencies.
REQUIRED_MODULES = {
    "pandas": "pandas",
    "pyarrow": "pyarrow",
    "numpy": "numpy",
    "huggingface-hub": "huggingface_hub",
    "datasets": "datasets",
    "requests": "requests",
    "pydantic": "pydantic",
    "Pillow": "PIL",
    "aiohttp": "aiohttp",
    "tqdm": "tqdm",
}


def _read_string_dict(path: Path, variable: str) -> dict:
    """Read a literal string dictionary without importing its module."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    except (OSError, SyntaxError):
        return {}

    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue

        targets = (
            node.targets if isinstance(node, ast.Assign) else [node.target]
        )
        if not any(
            isinstance(target, ast.Name) and target.id == variable
            for target in targets
        ):
            continue

        value = node.value
        if not isinstance(value, ast.Dict):
            return {}

        result = {}
        for key, item in zip(value.keys, value.values):
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                if isinstance(item, ast.Constant) and isinstance(
                    item.value, str
                ):
                    result[key.value] = item.value
        return result

    return {}


def _read_suite_names(path: Path) -> set:
    """Read SUITES dictionary keys without importing benchmark runners."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    except (OSError, SyntaxError):
        return set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        if not any(
            isinstance(target, ast.Name) and target.id == "SUITES"
            for target in node.targets
        ):
            continue

        if isinstance(node.value, ast.Dict):
            return {
                key.value
                for key in node.value.keys
                if isinstance(key, ast.Constant) and isinstance(key.value, str)
            }
    return set()


def _suite_sources():
    package_dir = Path(__file__).parent / "runners" / "eval_suites"
    registry = package_dir / "__init__.py"
    base = package_dir / "base.py"

    suites = _read_suite_names(registry)
    renamed = _read_string_dict(base, "RENAMED_SUITES")
    roadmap = _read_string_dict(base, "ROADMAP_SUITES")
    return suites, renamed, roadmap


def _parse_evals(values):
    return [
        name.strip().lower()
        for value in values or []
        for name in value.split(",")
        if name.strip()
    ]


def _check_suites(names):
    suites, renamed, roadmap = _suite_sources()
    ok = True

    if not suites:
        print("[FAIL] Could not read the built-in suite registry.")
        return False

    for name in names:
        if name in suites:
            print(f"[ OK ] Evaluation suite: {name}")
        elif name in renamed and renamed[name] in suites:
            print(f"[WARN] '{name}' was renamed to '{renamed[name]}'.")
        elif name in roadmap:
            print(f"[FAIL] '{name}' is planned but is not currently runnable.")
            ok = False
        else:
            print(f"[FAIL] Unknown evaluation suite: '{name}'.")
            ok = False

    return ok


def run_doctor(evals=None):
    """Run local, read-only environment checks."""
    print("gbench doctor")
    print("Read-only diagnostics; no benchmarks or network checks will run.")
    print()

    ok = True

    if sys.version_info >= MIN_PYTHON:
        print(
            f"[ OK ] Python {sys.version_info.major}.{sys.version_info.minor}"
        )
    else:
        print("[FAIL] Python 3.11 or newer is required.")
        ok = False

    print()
    print("Core dependencies:")

    for distribution, module in REQUIRED_MODULES.items():
        try:
            available = importlib.util.find_spec(module) is not None
        except (ImportError, ValueError, AttributeError):
            available = False

        if available:
            print(f"[ OK ] {distribution}")
        else:
            print(f"[FAIL] {distribution} is not available.")
            ok = False

    names = _parse_evals(evals)
    if names:
        print()
        print("Evaluation suite selection:")
        ok = _check_suites(names) and ok

    print()
    print("Doctor result: " + ("PASS" if ok else "ISSUES FOUND"))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run read-only gbench environment diagnostics."
    )
    parser.add_argument(
        "--evals",
        nargs="+",
        help="Optionally validate selected evaluation suite names.",
    )
    args = parser.parse_args(argv)
    return run_doctor(args.evals)


if __name__ == "__main__":
    raise SystemExit(main())
