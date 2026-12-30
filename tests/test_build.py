from types import SimpleNamespace

import pytest

import build


def test_strip_leading_h1():
    assert build.strip_leading_h1("# T\n\nbody") == "body"
    assert build.strip_leading_h1("body\n# T") == "body\n# T"


def test_split_frontmatter():
    meta, body = build.split_frontmatter("---\ntitle: X\n---\n\nhello\n")
    assert meta == {"title": "X"}
    assert body == "hello\n"


def test_split_sections_ignores_fenced_headings():
    body = "lede\n\n## 1. One\na\n```\n## not a heading\n```\n## 2. Two words here\nb\n"
    lede, sections = build.split_sections(body)
    assert lede == "lede\n"
    assert [s.slug for s in sections] == ["01-one", "02-two-words-here"]
    assert "## not a heading" in sections[0].body


def test_older_versions_lists_superseded_frozen_files(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "VERSIONS", tmp_path)
    d = tmp_path / "reports" / "x"
    d.mkdir(parents=True)
    for name in ("v1.md", "v2.md", "v3.md", "notes.md"):
        (d / name).write_text("x")
    rep = SimpleNamespace(path="reports/x", meta={"version": 3})
    assert build.older_versions(rep) == [1, 2]  # ty: ignore[invalid-argument-type]


def report(slug, **meta):
    base = {"title": slug.title(), "updated": "2026-12-29", "version": 1, "topics": ["a"]}
    return build.Source(build.ROOT, base | meta, "", "reports", slug)


def test_every_report_is_on_both_indexes_with_its_line() -> None:
    reports = build.reports_by_date(build.load_sources())
    index, readme = build.build_index(reports), build.readme_index(reports)
    lines = build.index_lines()
    for r in reports:
        line = build.index_entry(r, lines)[1]
        assert f"]({r.md_url}): {line}" in index
        assert f"]({build.RAW_URL}/content/{r.path}.md): {line}" in readme
    assert build.BASE + "/reports" not in readme  # for tools that can't open the site


def test_frontmatter_line_wins_and_missing_or_long_lines_fail() -> None:
    good = report("new", theme="games", **{"index-line": "Found it (one run)."})
    assert "Found it (one run)." in "\n".join(build.themed_reports([good], lambda r: "u"))
    for bad in (report("x"), report("x", theme="nope", **{"index-line": "y"})):
        with pytest.raises(ValueError, match="x: needs `theme`"):
            build.themed_reports([bad], lambda r: "u")
    with pytest.raises(ValueError, match="161 > 160"):
        build.themed_reports(
            [report("x", theme="games", **{"index-line": "y" * 161})], lambda r: "u"
        )
