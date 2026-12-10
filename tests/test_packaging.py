"""Checkout-specific packaging contracts (D-034); see ``make package-check``
for the built artifacts, installed entry points and isolated runtime smoke.
"""

from __future__ import annotations

import io
import sys
import tomllib
import unittest
from collections.abc import Mapping
from contextlib import redirect_stdout
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from typing import cast
from unittest import mock

from scarcity_router import __version__, get_version
from scarcity_router.cli import build_parser as build_cli_parser
from scarcity_router.selection_app import (
    DEFAULT_CATALOG_PATH,
    DEFAULT_MODEL_POLICY_PATH,
    REPO_ROOT,
    load_configured_artifacts,
)
from scarcity_router.server import build_parser as build_server_parser

REPO = Path(__file__).resolve().parents[1]
PACKAGE_DIR = REPO_ROOT / "scarcity_router"


class VersionTests(unittest.TestCase):
    def test_get_version_prefers_installed_metadata_with_fallback(self) -> None:
        version = "99.0.0"
        with mock.patch("importlib.metadata.version", return_value=version):
            self.assertEqual(version, get_version())
        with mock.patch("importlib.metadata.version", side_effect=PackageNotFoundError):
            self.assertEqual(__version__, get_version())


class PackagingMetadataTests(unittest.TestCase):
    """The committed packaging metadata matches the frozen decisions."""

    def test_version_is_not_duplicated_in_project_metadata(self) -> None:
        with (REPO / "pyproject.toml").open("rb") as handle:
            document = cast(dict[str, object], tomllib.load(handle))
        project = cast(Mapping[str, object], document["project"])
        dynamic = project["dynamic"]
        self.assertIsInstance(dynamic, list)
        self.assertIn("version", cast("list[object]", dynamic))

    def test_version_flag_renders_the_authoritative_version(self) -> None:
        captured = io.StringIO()
        with redirect_stdout(captured):
            with self.assertRaises(SystemExit) as ctx:
                _ = build_cli_parser().parse_args(["--version"])
        self.assertEqual(0, ctx.exception.code)
        self.assertIn(get_version(), captured.getvalue())

    def test_no_committed_artifact_duplicates_in_package(self) -> None:
        for name in ("model-catalog.json", "model-policy.json", "model-tracks.json"):
            self.assertFalse((PACKAGE_DIR / name).is_file())
            self.assertFalse((REPO / name).is_file())
        # The default user selector policy (D-036) follows the same rule:
        # the committed example is the single authoritative copy.
        self.assertFalse((PACKAGE_DIR / "default-selector-policy.json").is_file())


class DefaultArtifactTests(unittest.TestCase):
    """No static model artifact is required by application defaults."""

    def test_default_input_is_an_empty_runtime_inventory(self) -> None:
        catalog, profiles, _policy_version = load_configured_artifacts(
            DEFAULT_CATALOG_PATH, DEFAULT_MODEL_POLICY_PATH
        )
        self.assertIsNone(catalog.catalog_version)
        self.assertEqual((), catalog.entries)
        self.assertEqual((), profiles.definitions)


class ConsoleScriptSurfaceTests(unittest.TestCase):
    """Parser branding follows the installed entry-point invocation."""

    def test_cli_prog_tracks_the_invoked_entry_point(self) -> None:
        for argv, expected in (
            ("/prefix/bin/scarcity-router", "scarcity-router"),
            ("scarcity-router", "scarcity-router"),
            ("/repo/scarcity_router/__main__.py", "python -m scarcity_router"),
        ):
            with self.subTest(argv=argv):
                with mock.patch.object(sys, "argv", [argv]):
                    self.assertEqual(expected, build_cli_parser().prog)

    def test_server_prog_tracks_the_invoked_entry_point(self) -> None:
        for argv, expected in (
            ("/prefix/bin/scarcity-router-server", "scarcity-router-server"),
            ("scarcity-router-server", "scarcity-router-server"),
            ("/repo/scarcity_router/server.py", "python -m scarcity_router.server"),
        ):
            with self.subTest(argv=argv):
                with mock.patch.object(sys, "argv", [argv]):
                    self.assertEqual(expected, build_server_parser().prog)


if __name__ == "__main__":
    _ = unittest.main()
