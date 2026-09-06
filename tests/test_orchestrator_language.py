"""Regression tests for EnsembleOrchestrator language handling."""

from pathlib import Path

from whisperjav.ensemble.orchestrator import EnsembleOrchestrator


def _build_orchestrator(tmp_path):
    output = tmp_path / "out"
    temp = tmp_path / "tmp"
    return EnsembleOrchestrator(
        output_dir=str(output),
        temp_dir=str(temp),
        keep_temp_files=True,
        subs_language="native",
    )


def test_process_batch_handles_none_overrides(tmp_path, monkeypatch):
    orchestrator = _build_orchestrator(tmp_path)

    media_info = {
        "basename": "sample",
        "path": str(tmp_path / "sample.wav"),
    }

    # Create mock SRT files on disk — orchestrator verifies existence defensively
    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    pass1_file = out_dir / "sample.ja.pass1.srt"
    pass2_file = out_dir / "sample.ja.pass2.srt"
    pass1_file.write_text("1\n00:00:00,000 --> 00:00:01,000\npass1\n", encoding="utf-8")
    pass2_file.write_text("1\n00:00:00,000 --> 00:00:01,000\npass2\n", encoding="utf-8")

    pass1_result = {
        "status": "completed",
        "srt_path": str(pass1_file),
        "subtitles": 1,
        "processing_time": 1.0,
    }
    pass2_result = {
        "status": "completed",
        "srt_path": str(pass2_file),
        "subtitles": 1,
        "processing_time": 1.0,
    }

    def fake_run_pass(*args, **kwargs):
        if kwargs["pass_number"] == 1:
            return {"sample": pass1_result}
        return {"sample": pass2_result}

    monkeypatch.setattr(orchestrator, "_run_pass_in_subprocess", fake_run_pass)

    def fake_merge(*args, **kwargs):
        output_path = Path(kwargs["output_path"])
        output_path.write_text("1\n00:00:00,000 --> 00:00:01,000\ntext\n", encoding="utf-8")
        return {"merged_count": 1}

    monkeypatch.setattr(orchestrator.merge_engine, "merge", fake_merge)

    results = orchestrator.process_batch(
        media_files=[media_info],
        pass1_config={"pipeline": "balanced", "overrides": None},
        pass2_config={"pipeline": "balanced", "overrides": None},
        merge_strategy="pass1_primary",
    )

    assert results[0]["summary"]["final_output"].endswith("sample.ja.merged.whisperjav.srt")
    final_path = Path(results[0]["summary"]["final_output"])
    assert final_path.exists()


def test_process_batch_skips_pass2_for_failed_pass1_files(tmp_path, monkeypatch):
    orchestrator = EnsembleOrchestrator(
        output_dir=str(tmp_path / "out"),
        temp_dir=str(tmp_path / "tmp"),
        keep_temp_files=True,
        subs_language="native",
        skip_pass2_on_pass1_failure=True,
    )
    media_files = [
        {"basename": "successful", "path": str(tmp_path / "successful.wav")},
        {"basename": "failed", "path": str(tmp_path / "failed.wav")},
    ]
    pass1_srt = tmp_path / "out" / "successful.ja.pass1.srt"
    pass2_srt = tmp_path / "out" / "successful.ja.pass2.srt"
    pass1_srt.parent.mkdir(parents=True, exist_ok=True)
    pass1_srt.write_text("pass1", encoding="utf-8")
    pass2_srt.write_text("pass2", encoding="utf-8")
    calls = []

    def fake_run_pass(*, pass_number, media_files, **kwargs):
        calls.append((pass_number, [media["basename"] for media in media_files]))
        if pass_number == 1:
            return {
                "successful": {"status": "completed", "srt_path": str(pass1_srt), "subtitles": 1},
                "failed": {"status": "failed", "error": "Pass 1 failed"},
            }
        return {
            "successful": {"status": "completed", "srt_path": str(pass2_srt), "subtitles": 1},
        }

    monkeypatch.setattr(orchestrator, "_run_pass_in_subprocess", fake_run_pass)

    def fake_merge(*args, **kwargs):
        output_path = Path(kwargs["output_path"])
        output_path.write_text("merged", encoding="utf-8")
        return {"merged_count": 1}

    monkeypatch.setattr(orchestrator.merge_engine, "merge", fake_merge)
    results = orchestrator.process_batch(
        media_files=media_files,
        pass1_config={"pipeline": "balanced"},
        pass2_config={"pipeline": "balanced"},
        merge_strategy="pass1_primary",
    )

    assert calls == [(1, ["successful", "failed"]), (2, ["successful"])]
    assert results[0]["status"] == "completed"
    assert results[1]["status"] == "failed"
    assert results[1]["pass2"]["status"] == "skipped"


def test_process_batch_reports_merge_failure_and_summary(tmp_path, monkeypatch):
    orchestrator = _build_orchestrator(tmp_path)

    media_info = {
        "basename": "sample",
        "path": str(tmp_path / "sample.wav"),
    }

    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    pass1_file = out_dir / "sample.ja.pass1.srt"
    pass2_file = out_dir / "sample.ja.pass2.srt"
    pass1_file.write_text("pass1", encoding="utf-8")
    pass2_file.write_text("pass2", encoding="utf-8")

    pass1_result = {
        "status": "completed",
        "srt_path": str(pass1_file),
        "subtitles": 1,
        "processing_time": 1.0,
    }
    pass2_result = {
        "status": "completed",
        "srt_path": str(pass2_file),
        "subtitles": 1,
        "processing_time": 1.0,
    }

    def fake_run_pass(*args, **kwargs):
        if kwargs["pass_number"] == 1:
            return {"sample": pass1_result}
        return {"sample": pass2_result}

    monkeypatch.setattr(orchestrator, "_run_pass_in_subprocess", fake_run_pass)

    def failing_merge(*args, **kwargs):  # pragma: no cover - direct failure path
        raise RuntimeError("merge boom")

    monkeypatch.setattr(orchestrator.merge_engine, "merge", failing_merge)

    results = orchestrator.process_batch(
        media_files=[media_info],
        pass1_config={"pipeline": "balanced", "overrides": None},
        pass2_config={"pipeline": "balanced", "overrides": None},
        merge_strategy="pass1_primary",
    )

    # Merge failed → fallback to pass1 SRT as final output
    assert results[0]["summary"]["final_output"].endswith("sample.ja.pass1.srt")
    merged_path = out_dir / "sample.ja.merged.whisperjav.srt"
    assert not merged_path.exists()

    # Summary JSON is written to temp_dir, not output_dir
    temp_dir = tmp_path / "tmp"
    summaries = list(temp_dir.glob("ensemble_summary_*.json"))
    assert summaries, "JSON summary file should be created"
