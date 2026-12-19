"""Finding what a transcript is missing: the stretches of a recording with sound and no
words (kit.unheard), the transcriber filling them as it goes, `kit check` warning about
an older transcript that lacks them, and `kit transcripts` measuring and transcribing
again."""

from __future__ import annotations

import json
import subprocess

from conftest import needs_ffmpeg, tool, tool_file

from kit import unheard


def tenths(*stretches: tuple[float, float], length: float = 60.0) -> list[bool]:
    """Which tenths of a second have sound: sound in each (start, end), quiet elsewhere."""
    return [any(a <= i / 10 < b for a, b in stretches) for i in range(int(length * 10))]


def spoken(start: float, end: float, rate: float = 2.5) -> list[tuple[float, float, str]]:
    """Words said evenly from start to end."""
    count = int((end - start) * rate)
    return [(start + i / rate, start + (i + 0.8) / rate, " word") for i in range(count)]


def test_a_stretch_of_sound_with_no_words_is_found():
    heard = tenths((0, 60))
    words = spoken(0, 20) + spoken(32, 60)
    assert unheard.find(words, heard) == [[20.0, 32.0, 12.0]]


def test_quiet_and_short_stretches_are_not():
    heard = tenths((0, 20), (32, 60))  # the gap in the words is a quiet one
    assert unheard.find(spoken(0, 20) + spoken(32, 60), heard) == []
    heard = tenths((0, 60))
    assert unheard.find(spoken(0, 20) + spoken(23, 60), heard) == []  # three seconds is a pause


def test_a_word_stretched_over_dropped_speech_does_not_hide_it():
    heard = tenths((0, 60))
    words = spoken(0, 20) + [(20.0, 35.0, " In")] + spoken(35, 60)
    found = unheard.find(words, heard)
    assert len(found) == 1 and found[0][0] == 20.0 and found[0][1] >= 33.5


def test_a_sentence_covers_only_as_long_as_its_words_take():
    heard = tenths((0, 60))
    sentences = [[0.0, 20.0, "fifty " * 50], [20.5, 45.0, "And it says, Now a herd of pigs."], [45.0, 60.0, "word " * 37]]
    found = unheard.find(sentences, heard)
    assert len(found) == 1 and 20 <= found[0][0] <= 21 and found[0][2] >= 15


def test_describe_says_how_long_and_where():
    assert unheard.describe([[51.6, 84.7, 21.0], [3700.0, 3712.0, 12.0]]) == "21 seconds at 0:51, 12 seconds at 1:01:40"


def test_the_transcriber_fills_what_its_first_pass_left_out():
    whisper = tool_file("transcribe", "whisper")
    heard = tenths((0, 60))
    first = spoken(0, 20) + spoken(32, 60)
    asked = []

    def again(start, end):
        asked.append((start, end))
        return [(t, t + 0.3, " again") for t in (20.5, 25.0, 30.0)]

    words, filled, left = whisper.fill(first, heard, again)
    assert asked == [(20.0, 32.0)] and filled == [[20.0, 32.0]] and left == []
    assert [w[2] for w in words].count(" again") == 3 and words == sorted(words)


def test_a_single_sentence_dropped_is_transcribed_again_and_a_pause_is_not_reported():
    """K6: Whisper drops one sentence of two or three seconds; that stretch is transcribed
    again. One that gives nothing back is not reported: three seconds may be a pause."""
    whisper = tool_file("transcribe", "whisper")
    heard = tenths((0, 60))
    asked = []

    def again(start, end):
        asked.append((start, end))
        return [(20.6, 21.0, " There"), (21.0, 22.4, " reach.")] if start < 30 else []

    words, filled, left = whisper.fill(spoken(0, 20) + spoken(23, 40) + spoken(43, 60), heard, again)
    assert [round(a) for a, _ in asked] == [20, 40] and filled == [[20.0, 23.0]] and left == []
    assert " reach." in [w[2] for w in words]


def test_what_cannot_be_filled_is_kept_as_unheard():
    whisper = tool_file("transcribe", "whisper")
    heard = tenths((0, 60))
    words, filled, left = whisper.fill(spoken(0, 20) + spoken(32, 60), heard, lambda start, end: [])
    assert filled == [] and left == [[20.0, 32.0, 12.0]]


def test_a_stretched_word_is_moved_to_where_it_was_said():
    whisper = tool_file("transcribe", "whisper")
    assert whisper.settle((20.0, 35.0, " In")) == (33.9, 35.0, " In")
    assert whisper.settle((20.0, 20.4, " In")) == (20.0, 20.4, " In")


def test_the_transcript_file_keeps_what_was_measured(church):
    record = church.sermon()
    value = {"model": "test", "duration": 60.0, "filled": [[20.0, 32.0]], "unheard": [[40.0, 47.0, 6.0]],
             "segments": [[0.0, 4.0, "Good morning."]]}
    assert church.contracts.validate("transcript", value) == []
    church.records.put(record, "transcript", value, by="tool", tool="transcribe")
    church.records.save(record)
    stored = json.loads((church.home / "data" / "transcripts" / f"{record['id']}.json").read_text(encoding="utf-8"))
    assert stored == value
    assert church.check.check().warnings == []  # made by the transcriber that fills: nothing to warn about


def test_check_notes_older_transcripts_never_measured(church, capsys):
    church.sermon(transcript=True)
    report = church.check.check()
    assert report.notes == ["1 transcript was made before 0.6 and has never been measured for words left out. "
                            "To measure them: uv run kit transcripts"]
    assert report.warnings == [] and report.errors == []  # a note, not a warning
    code, said = church.kit("check", capsys=capsys)
    assert code == 0 and "note: 1 transcript was made before 0.6" in said and "0 errors, 0 warnings" in said


def test_check_warns_about_an_older_transcript_missing_words(church):
    record = church.sermon(transcript=True)
    path = church.home / "data" / "transcripts" / f"{record['id']}.json"
    transcript = json.loads(path.read_text(encoding="utf-8"))
    church.records.write_transcript(record["id"], {**transcript, "unheard": []})
    assert church.check.check().warnings == [] and church.check.check().notes == []
    church.records.write_transcript(record["id"], {**transcript, "unheard": [[9.0, 70.0, 23.0]]})
    warnings = "\n".join(church.check.check().warnings)
    assert "is missing what was said where the recording has sound: 23 seconds at 0:09" in warnings
    assert f"uv run kit transcripts --fix {record['id']}" in warnings


def test_cutting_moves_what_was_measured():
    cut = tool("cut-recording")
    transcript = {"model": "test", "duration": 300.0, "segments": [[100.0, 104.0, "Hello."]],
                  "filled": [[50.0, 60.0], [120.0, 130.0]], "unheard": [[250.0, 270.0, 15.0]]}
    out = cut.shifted(transcript, 100.0, 260.0)
    assert out["filled"] == [[20.0, 30.0]] and out["unheard"] == [[150.0, 160.0, 15.0]]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


@needs_ffmpeg
def test_loudness_is_measured_a_tenth_of_a_second_at_a_time(tmp_path):
    sound = tmp_path / "sound.wav"
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=330:duration=4", "-f", "lavfi", "-i", "anullsrc=r=16000:cl=mono:d=3",
           "-filter_complex", "[0][1]concat=n=2:v=0:a=1", sound)
    heard = unheard.sound(unheard.loudness(sound))
    assert 69 <= len(heard) <= 71
    assert all(heard[2:38]) and not any(heard[42:])


@needs_ffmpeg
def test_kit_transcripts_measures_and_transcribes_again(church, capsys, monkeypatch):
    record = church.sermon(transcript=True)  # sentences at 0-9 s, 70 s, 140 s and 200 s
    folder = church.home / "work" / record["id"]
    folder.mkdir(parents=True)
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=330:duration=204", "-c:a", "libmp3lame", "-b:a", "32k", folder / "sermon.mp3")
    record["recording"] = {"file": "sermon.mp3", "kind": "audio"}
    church.records.save(record)

    code, said = church.kit("transcripts", capsys=capsys)
    assert code == 0 and "measured, missing words" in said and "To transcribe them again: uv run kit transcripts --fix" in said
    stored = json.loads((church.home / "data" / "transcripts" / f"{record['id']}.json").read_text(encoding="utf-8"))
    assert stored["unheard"] and stored["unheard"][0][0] >= 9 and "filled" not in stored
    assert any("is missing what was said" in w for w in church.check.check().warnings)

    module = church.tools.module(church.tools.get("transcribe"))
    from kit import tools as kit_tools

    monkeypatch.setattr(kit_tools.importlib.util, "find_spec", lambda name: object())  # as if Whisper were installed
    kit_tools._lacking.cache_clear()
    monkeypatch.setattr(module, "run", lambda job: {"transcript": {
        "model": "test", "duration": 204.0, "filled": [[9.0, 70.0]], "unheard": [],
        "segments": [[float(t), float(t) + 2.0, "Words said here."] for t in range(0, 204, 3)]}})
    code, said = church.kit("transcripts", "--fix", capsys=capsys)
    assert code == 0 and "transcribed 1 again" in said
    assert church.check.check().warnings == []
    code, said = church.kit("transcripts", capsys=capsys)
    assert "No transcript is missing words" in said


def test_kit_transcripts_says_what_it_cannot_measure(church, capsys):
    church.sermon(transcript=True)
    code, said = church.kit("transcripts", capsys=capsys)
    assert code == 0 and "1 could not be measured" in said and "nowhere it is posted" in said
