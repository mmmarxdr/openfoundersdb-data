"""Extract YAML frontmatter from a data .md file and validate against its schema.

Usage:
    python scripts/validate_data.py <path-to-md-file> [...more files]
    python scripts/validate_data.py --all   # scan data/**/*.md

Exit codes:
    0 = all files valid
    1 = one or more files invalid
    2 = usage / fatal error
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Iterable

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEMAS_DIR = REPO_ROOT / "schemas"

# Map data/<segment>/ → schema file name
PATH_TO_SCHEMA: dict[str, str] = {
    "data/case_studies/commercial": "case_study.commercial.schema.json",
    "data/case_studies/opensource": "case_study.opensource.schema.json",
    "data/case_studies/hybrid": "case_study.hybrid.schema.json",
    "data/signals": "signal.schema.json",
    "data/frameworks": "framework.schema.json",
}


class FrontmatterError(Exception):
    """Raised when frontmatter cannot be extracted or parsed."""


def extract_frontmatter(md_text: str) -> dict:
    """Parse a YAML frontmatter block delimited by `---` lines.

    Raises FrontmatterError when no block is present or YAML is malformed.
    """
    if not md_text.startswith("---"):
        raise FrontmatterError("file does not start with a frontmatter delimiter '---'")
    lines = md_text.splitlines()
    if len(lines) < 2:
        raise FrontmatterError("file is too short to contain a frontmatter block")
    end_idx = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        raise FrontmatterError("frontmatter block is not closed with '---'")
    body = "\n".join(lines[1:end_idx])
    try:
        data = yaml.safe_load(body)
    except yaml.YAMLError as exc:
        raise FrontmatterError(f"YAML parse error: {exc}") from exc
    if not isinstance(data, dict):
        raise FrontmatterError(
            f"frontmatter must be a YAML mapping; got {type(data).__name__}"
        )
    return data


def schema_for_path(md_path: pathlib.Path) -> pathlib.Path | None:
    """Resolve which schema applies to a data file based on its directory."""
    try:
        rel = md_path.resolve().relative_to(REPO_ROOT)
    except ValueError:
        return None
    rel_posix = rel.as_posix()
    for prefix, schema_name in PATH_TO_SCHEMA.items():
        if rel_posix.startswith(prefix + "/") or rel_posix.startswith(prefix):
            schema_path = SCHEMAS_DIR / schema_name
            return schema_path if schema_path.exists() else None
    return None


def load_schema(schema_path: pathlib.Path) -> dict:
    return json.loads(schema_path.read_text(encoding="utf-8"))


def validate_file(md_path: pathlib.Path) -> tuple[bool, list[str]]:
    """Validate one .md file. Returns (ok, errors)."""
    errors: list[str] = []
    try:
        md_text = md_path.read_text(encoding="utf-8")
    except OSError as exc:
        return False, [f"could not read {md_path}: {exc}"]

    try:
        data = extract_frontmatter(md_text)
    except FrontmatterError as exc:
        return False, [f"{md_path}: {exc}"]

    schema_path = schema_for_path(md_path)
    if schema_path is None:
        return False, [
            f"{md_path}: no schema mapping for this path; expected one of "
            f"{sorted(PATH_TO_SCHEMA)}"
        ]

    schema = load_schema(schema_path)
    validator = Draft202012Validator(schema)
    for err in sorted(validator.iter_errors(data), key=lambda e: list(e.absolute_path)):
        path = ".".join(str(p) for p in err.absolute_path) or "<root>"
        errors.append(f"{md_path}:{path}: {err.message}")
    return (not errors), errors


def iter_data_files() -> Iterable[pathlib.Path]:
    for prefix in PATH_TO_SCHEMA:
        for p in (REPO_ROOT / prefix).rglob("*.md"):
            yield p


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=pathlib.Path, help="paths to .md files")
    parser.add_argument(
        "--all",
        action="store_true",
        help="scan every .md under data/ that matches a known schema directory",
    )
    args = parser.parse_args(argv)

    if args.all:
        files = list(iter_data_files())
    else:
        files = list(args.paths)
    if not files:
        parser.error("no files provided; pass file paths or use --all")
        return 2

    overall_ok = True
    for md_path in files:
        ok, errors = validate_file(md_path)
        if ok:
            print(f"OK   {md_path}")
        else:
            overall_ok = False
            for line in errors:
                print(f"FAIL {line}", file=sys.stderr)
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
