import json

from figcheck.cli import main


def test_folder_of_sources(tmp_path, capsys):
    (tmp_path / "sources").mkdir()
    (tmp_path / "sources" / "1.txt").write_text("Response rate was 38.5%.", encoding="utf-8")
    answer = tmp_path / "answer.md"
    answer.write_text("Response rate was 38.5% [1].", encoding="utf-8")

    assert main([str(answer), "--sources", str(tmp_path / "sources")]) == 0
    assert "ok" in capsys.readouterr().out


def test_json_sources_and_output(tmp_path, capsys):
    sources = tmp_path / "sources.json"
    sources.write_text(json.dumps({"1": "Response rate was 38.5%."}), encoding="utf-8")
    answer = tmp_path / "answer.md"
    answer.write_text("Response rate was 45% [1].", encoding="utf-8")

    assert main([str(answer), "-s", str(sources), "--json"]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["findings"][0]["figure"] == "45%"
