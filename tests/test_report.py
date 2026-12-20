from vdlc.report import Report


def test_report_markdown_and_emit_appends(tmp_path, capsys, monkeypatch):
    summary = tmp_path / "summary.md"
    summary.write_text("prefix\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    report = Report("T")
    report.add("fail", "item", "note")
    md = report.markdown()
    report.emit()
    assert capsys.readouterr().out == md
    assert summary.read_text(encoding="utf-8") == "prefix\n" + md


def test_report_emit_without_summary(capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    report = Report("T")
    report.add("ok", "item", "note")
    report.emit()
    assert capsys.readouterr().out == report.markdown()
