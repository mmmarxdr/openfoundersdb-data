"""Unit tests for scripts/validate_data.py."""

from __future__ import annotations

import pathlib
import textwrap

import pytest

from scripts.validate_data import (
    FrontmatterError,
    extract_frontmatter,
    schema_for_path,
    validate_file,
)


# ----------------------------- extract_frontmatter ----------------------------


def test_extract_frontmatter_happy_path():
    md = textwrap.dedent(
        """\
        ---
        id: acme
        name: Acme
        ---

        Body content here.
        """
    )
    data = extract_frontmatter(md)
    assert data == {"id": "acme", "name": "Acme"}


def test_extract_frontmatter_missing_block_raises():
    md = "No frontmatter at all, just body."
    with pytest.raises(FrontmatterError, match="frontmatter delimiter"):
        extract_frontmatter(md)


def test_extract_frontmatter_unclosed_block_raises():
    md = textwrap.dedent(
        """\
        ---
        id: acme
        name: Acme
        body without closing delimiter
        """
    )
    with pytest.raises(FrontmatterError, match="not closed"):
        extract_frontmatter(md)


def test_extract_frontmatter_malformed_yaml_raises():
    md = textwrap.dedent(
        """\
        ---
        id: acme
        name: : : invalid
        ---
        """
    )
    with pytest.raises(FrontmatterError, match="YAML parse error"):
        extract_frontmatter(md)


def test_extract_frontmatter_non_mapping_raises():
    md = textwrap.dedent(
        """\
        ---
        - one
        - two
        ---
        """
    )
    with pytest.raises(FrontmatterError, match="must be a YAML mapping"):
        extract_frontmatter(md)


# ----------------------------- schema_for_path -------------------------------


def test_schema_for_path_commercial(tmp_path, monkeypatch):
    from scripts import validate_data

    monkeypatch.setattr(validate_data, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(validate_data, "SCHEMAS_DIR", tmp_path / "schemas")
    (tmp_path / "schemas").mkdir()
    (tmp_path / "schemas" / "case_study.commercial.schema.json").write_text("{}")
    md_path = tmp_path / "data" / "case_studies" / "commercial" / "acme.md"
    md_path.parent.mkdir(parents=True)
    md_path.write_text("---\n---\n")

    schema = validate_data.schema_for_path(md_path)
    assert schema is not None
    assert schema.name == "case_study.commercial.schema.json"


def test_schema_for_path_unknown_returns_none(tmp_path, monkeypatch):
    from scripts import validate_data

    monkeypatch.setattr(validate_data, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(validate_data, "SCHEMAS_DIR", tmp_path / "schemas")
    md_path = tmp_path / "random" / "elsewhere.md"
    md_path.parent.mkdir(parents=True)
    md_path.write_text("")

    assert validate_data.schema_for_path(md_path) is None


# ----------------------------- validate_file ---------------------------------


def _write_md(path: pathlib.Path, frontmatter: str, body: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n{frontmatter}\n---\n\n{body}\n")


def test_validate_file_passes_minimal_commercial(tmp_path, monkeypatch):
    """A complete, schema-valid commercial case study passes."""
    repo = tmp_path
    monkeypatch.setattr("scripts.validate_data.REPO_ROOT", repo)
    monkeypatch.setattr("scripts.validate_data.SCHEMAS_DIR", repo / "schemas")

    real_repo = pathlib.Path(__file__).resolve().parent.parent
    (repo / "schemas").mkdir()
    for name in [
        "case_study.commercial.schema.json",
        "case_study.opensource.schema.json",
        "case_study.hybrid.schema.json",
        "signal.schema.json",
        "framework.schema.json",
    ]:
        (repo / "schemas" / name).write_text(
            (real_repo / "schemas" / name).read_text()
        )

    md_path = repo / "data" / "case_studies" / "commercial" / "acme.md"
    frontmatter = textwrap.dedent(
        """\
        id: acme
        name: Acme SaaS
        url: https://acme.example.com
        short_description: One sentence summary.
        category: ["SaaS"]
        revenue:
          metric: MRR
          value_usd: 25000
          as_of: 2026-04
          source: https://example.com/source
          confidence: high
        sources:
          - url: https://example.com/source
            type: founder-blog
            fetched_at: 2026-04-01
        license: CC-BY-4.0
        last_verified: 2026-04-01
        """
    ).rstrip()
    _write_md(md_path, frontmatter)

    ok, errors = validate_file(md_path)
    assert ok, errors


def test_validate_file_reports_missing_required_field(tmp_path, monkeypatch):
    """A case study missing 'name' fails with an actionable error."""
    repo = tmp_path
    monkeypatch.setattr("scripts.validate_data.REPO_ROOT", repo)
    monkeypatch.setattr("scripts.validate_data.SCHEMAS_DIR", repo / "schemas")

    real_repo = pathlib.Path(__file__).resolve().parent.parent
    (repo / "schemas").mkdir()
    for name in [
        "case_study.commercial.schema.json",
        "case_study.opensource.schema.json",
        "case_study.hybrid.schema.json",
        "signal.schema.json",
        "framework.schema.json",
    ]:
        (repo / "schemas" / name).write_text(
            (real_repo / "schemas" / name).read_text()
        )

    md_path = repo / "data" / "case_studies" / "commercial" / "acme.md"
    # 'name' is required but missing
    frontmatter = textwrap.dedent(
        """\
        id: acme
        url: https://acme.example.com
        short_description: One sentence summary.
        category: ["SaaS"]
        revenue:
          metric: MRR
          value_usd: 25000
          as_of: 2026-04
          source: https://example.com/source
          confidence: high
        sources:
          - url: https://example.com/source
            type: founder-blog
            fetched_at: 2026-04-01
        license: CC-BY-4.0
        last_verified: 2026-04-01
        """
    ).rstrip()
    _write_md(md_path, frontmatter)

    ok, errors = validate_file(md_path)
    assert not ok
    assert any("'name' is a required property" in e for e in errors)
