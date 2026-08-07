"""Coverage for .strm discovery and remote FFmpeg input handling."""

from subprocess import CompletedProcess
from unittest.mock import patch

from whisperjav.modules.audio_extraction import AudioExtractor
from whisperjav.modules.media_discovery import MediaDiscovery


def _discovery_without_ffprobe(monkeypatch) -> MediaDiscovery:
    monkeypatch.setattr(MediaDiscovery, "_check_ffprobe", lambda _self: False)
    return MediaDiscovery()


def test_strm_url_is_discovered_without_replacing_local_path(tmp_path, monkeypatch):
    source = "http://192.168.2.24:19798/static/video%2Fclip.mp4"
    strm_file = tmp_path / "clip.strm"
    strm_file.write_text(source + "\n", encoding="utf-8")

    media = _discovery_without_ffprobe(monkeypatch).discover([str(strm_file)])

    assert len(media) == 1
    assert media[0]["path"] == str(strm_file.absolute())
    assert media[0]["basename"] == "clip"
    assert media[0]["type"] == "video"
    assert media[0]["source_type"] == "strm_url"
    assert media[0]["input_source"] == source


def test_strm_local_path_is_rejected(tmp_path, monkeypatch, caplog):
    strm_file = tmp_path / "local.strm"
    strm_file.write_text(r"C:\\Videos\\clip.mp4", encoding="utf-8")

    media = _discovery_without_ffprobe(monkeypatch).discover([str(strm_file)])

    assert media == []
    assert "local file paths are not supported" in caplog.text


def test_strm_requires_exactly_one_network_url(tmp_path, monkeypatch):
    strm_file = tmp_path / "multiple.strm"
    strm_file.write_text("https://example.test/one.mp4\nhttps://example.test/two.mp4\n", encoding="utf-8")

    media = _discovery_without_ffprobe(monkeypatch).discover([str(strm_file)])

    assert media == []


def test_audio_extractor_passes_url_to_ffmpeg_unchanged(tmp_path):
    source = "http://example.test/static/video%2Fclip.mp4"
    output = tmp_path / "clip.wav"
    extractor = AudioExtractor(ffmpeg_path="ffmpeg")

    with patch("whisperjav.modules.audio_extraction.subprocess.run", return_value=CompletedProcess([], 0)) as run:
        with patch.object(extractor, "_get_audio_duration", return_value=12.5):
            extracted, duration = extractor.extract(source, output)

    assert extracted == output
    assert duration == 12.5
    assert run.call_args.args[0][run.call_args.args[0].index("-i") + 1] == source
