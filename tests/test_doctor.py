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

"""Tests for read-only gbench doctor diagnostics."""

import sys
import types

from gbench import doctor, entrypoint


def test_read_string_dict_reads_literal_mappings(tmp_path):
    source = tmp_path / "mapping.py"
    source.write_text(
        'RENAMED_SUITES = {"old_name": "new_name"}\n',
        encoding="utf-8",
    )

    assert doctor._read_string_dict(source, "RENAMED_SUITES") == {
        "old_name": "new_name"
    }


def test_read_string_dict_returns_empty_for_non_literal_mapping(tmp_path):
    source = tmp_path / "mapping.py"
    source.write_text(
        "RENAMED_SUITES = build_mapping()\n",
        encoding="utf-8",
    )

    assert doctor._read_string_dict(source, "RENAMED_SUITES") == {}


def test_read_suite_names_reads_literal_registry(tmp_path):
    source = tmp_path / "registry.py"
    source.write_text(
        'SUITES = {"aime": run_aime, "bfcl": run_bfcl}\n',
        encoding="utf-8",
    )

    assert doctor._read_suite_names(source) == {"aime", "bfcl"}


def test_parse_evals_splits_comma_separated_values():
    assert doctor._parse_evals(["AIME,bfcl", " wildbench "]) == [
        "aime",
        "bfcl",
        "wildbench",
    ]


def test_check_suites_accepts_known_and_renamed_suites(monkeypatch, capsys):
    monkeypatch.setattr(
        doctor,
        "_suite_sources",
        lambda: (
            {"aime", "bfcl"},
            {"old_bfcl": "bfcl"},
            {},
        ),
    )

    assert doctor._check_suites(["aime", "old_bfcl"]) is True

    output = capsys.readouterr().out
    assert "[ OK ] Evaluation suite: aime" in output
    assert "renamed to 'bfcl'" in output


def test_check_suites_rejects_unknown_and_roadmap_suites(monkeypatch, capsys):
    monkeypatch.setattr(
        doctor,
        "_suite_sources",
        lambda: (
            {"aime"},
            {},
            {"planned_suite": "#1"},
        ),
    )

    assert doctor._check_suites(["unknown_suite", "planned_suite"]) is False

    output = capsys.readouterr().out
    assert "Unknown evaluation suite" in output
    assert "planned but is not currently runnable" in output


def test_check_suites_fails_when_registry_cannot_be_read(monkeypatch, capsys):
    monkeypatch.setattr(
        doctor,
        "_suite_sources",
        lambda: (set(), {}, {}),
    )

    assert doctor._check_suites(["aime"]) is False
    assert (
        "Could not read the built-in suite registry" in capsys.readouterr().out
    )


def test_run_doctor_reports_available_dependencies(monkeypatch, capsys):
    monkeypatch.setattr(
        doctor.importlib.util,
        "find_spec",
        lambda module: object(),
    )

    assert doctor.run_doctor() == 0

    output = capsys.readouterr().out
    assert "[ OK ] Python" in output
    assert "[ OK ] pandas" in output
    assert "Doctor result: PASS" in output


def test_run_doctor_reports_missing_dependencies(monkeypatch, capsys):
    monkeypatch.setattr(
        doctor.importlib.util,
        "find_spec",
        lambda module: None if module == "pandas" else object(),
    )

    assert doctor.run_doctor() == 1

    output = capsys.readouterr().out
    assert "[FAIL] pandas is not available." in output
    assert "Doctor result: ISSUES FOUND" in output


def test_doctor_entrypoint_does_not_import_cli(monkeypatch):
    expected_args = ["--evals", "aime"]
    received = {}

    def fake_doctor_main(args):
        received["args"] = args
        return 7

    monkeypatch.setattr(doctor, "main", fake_doctor_main)

    assert entrypoint.main(["--doctor", *expected_args]) == 7
    assert received["args"] == expected_args


def test_normal_entrypoint_dispatches_to_cli(monkeypatch):
    received = {}
    fake_cli = types.ModuleType("gbench.cli")

    def fake_cli_main(args=None):
        received["args"] = args
        return 0

    fake_cli.main = fake_cli_main
    monkeypatch.setitem(sys.modules, "gbench.cli", fake_cli)

    assert entrypoint.main(["--help"]) == 0
    assert received["args"] == ["--help"]
