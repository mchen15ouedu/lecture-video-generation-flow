from lecture_video import captions, script
from lecture_video.script import Line, clean, parse
from lecture_video.voice import Word, mark_times, word_offsets


def test_clean_removes_marks_and_places_them_on_the_next_word():
    text, marks = clean("Three hundred [[h]] eighty-six. [[end]]")
    assert text == "Three hundred eighty-six."
    assert marks == [("h", 14), ("end", len(text))]
    assert text[14:].startswith("eighty")


def test_mark_at_start_of_line():
    text, marks = clean("[[go]] Seven.")
    assert text == "Seven." and marks == [("go", 0)]


def test_mark_times_use_the_voiced_word_start():
    line = Line("c", "Nowhere does it say [[h]] hundred. Then [[t]] ten.")
    words = [Word("Nowhere", 0.0, 0.4), Word("does", 0.4, 0.6), Word("it", 0.6, 0.8), Word("say", 0.8, 1.1),
             Word("hundred", 1.1, 1.9), Word("Then", 2.0, 2.3), Word("ten", 2.4, 2.8)]
    times = mark_times(line, words, 3.0)
    assert times == {"h": 1.1, "t": 2.4}


def test_word_offsets_survive_hyphens_and_punctuation():
    text = "Three hundred eighty-six, plus ten."
    words = [Word("Three", 0, 1), Word("hundred", 1, 2), Word("eighty-six", 2, 3), Word("plus", 3, 4), Word("ten", 4, 5)]
    offs = word_offsets(text, words)
    assert [text[o:].split()[0] for o in offs] == ["Three", "hundred", "eighty-six,", "plus", "ten."]


def test_check_flags_digits_in_spoken_text():
    s = parse({"lecture": "L999", "credit": "x", "master": [{"id": "s01", "refs": ["p1"], "lines": [{"id": "a", "say": "It is 386."}]}]})
    issues = script.check(s)
    assert any(i.level == "error" and "386" not in i.message and "write" in i.message for i in issues)


def test_check_passes_a_clean_script():
    s = parse({"lecture": "L999", "credit": "x", "master": [{"id": "s01", "refs": ["p1"], "lines": [{"id": "a", "say": "Three hundred [[h]] eighty-six."}]}]})
    assert [i for i in script.check(s) if i.level == "error"] == []


def test_caption_chunks_break_at_sentence_end_and_limit():
    words = [(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate("One two three. Four five six seven eight nine ten eleven twelve.".split())]
    caps = captions.chunks(words, 20)
    assert caps[0][0] == "One two three."
    assert all(len(c[0]) <= 20 or " " not in c[0] for c in caps)
    assert caps[-1][0].endswith("twelve.")


def test_plain_credit_for_descriptions():
    from lecture_video.package import plain

    latex = r"\emph{Introductory Algebra: A Principle-based Approach} \\ Chapter 1, by Meijun Zhu \\ Everyone Math Institute"
    assert plain(latex) == "Introductory Algebra: A Principle-based Approach, Chapter 1, by Meijun Zhu, Everyone Math Institute"


def test_caption_keeps_a_short_sentence_end_with_its_sentence():
    words = [(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate("Here's a number you've read a thousand times.".split())]
    caps = captions.chunks(words, 42)
    assert [c[0] for c in caps] == ["Here's a number you've read a thousand times."]


def test_blank_stretch_is_reported_only_while_the_voice_talks(tmp_path):
    import shutil
    import subprocess

    import pytest

    from lecture_video.qa import blank_stretches
    from lecture_video.render import ffmpeg

    if not shutil.which(ffmpeg()):
        pytest.skip("ffmpeg not on PATH")
    video = tmp_path / "v.mp4"
    # 4 s of background; a white box from 2.5 s on
    subprocess.run(
        [ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x0F1114:s=640x360:d=4:r=30",
         "-vf", "drawbox=x=200:y=120:w=240:h=120:color=white:t=fill:enable='gte(t,2.5)'", "-pix_fmt", "yuv420p", str(video)],
        check=True,
    )
    talking = {"lines": [{"start": 0.6, "end": 3.5, "words": [["Let's", 0.6, 0.9], ["count", 1.0, 1.3], ["something", 1.4, 2.0]]}]}
    notes = blank_stretches(video, talking)
    assert len(notes) == 1 and notes[0]["kind"] == "blank" and "count" in notes[0]["message"]
    quiet = {"lines": [{"start": 2.4, "end": 3.5, "words": [["Now", 2.4, 2.6]]}]}
    assert blank_stretches(video, quiet) == []
