from whisperjav.translate.filenames import generate_translated_output_path


def test_chinese_translation_uses_compact_whisperjav_filename(tmp_path):
    input_path = tmp_path / "hhd800.com@mvsd00696hhb.ja.merged.whisperjav.srt"

    output_path = generate_translated_output_path(input_path, "chinese")

    assert output_path == tmp_path / "hhd800.com@mvsd00696hhb.chi.whisperjav.srt"


def test_translation_preserves_non_whisperjav_source_stem(tmp_path):
    input_path = tmp_path / "video.japanese.srt"

    output_path = generate_translated_output_path(input_path, "english")

    assert output_path == tmp_path / "video.english.whisperjav.srt"
