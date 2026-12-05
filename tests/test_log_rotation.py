"""Log rotation: the log never grows past the limit and one old copy is kept."""
from utter.app import rotate_log


def test_small_log_is_left_alone(tmp_path):
    log = tmp_path / "utter.log"
    log.write_text("short\n")
    assert rotate_log(log, max_bytes=100) is False
    assert log.read_text() == "short\n"


def test_big_log_moves_to_old(tmp_path):
    log = tmp_path / "utter.log"
    log.write_text("x" * 200)
    assert rotate_log(log, max_bytes=100) is True
    assert not log.exists()
    assert (tmp_path / "utter.log.old").read_text() == "x" * 200


def test_only_one_old_copy_is_kept(tmp_path):
    log = tmp_path / "utter.log"
    (tmp_path / "utter.log.old").write_text("previous")
    log.write_text("y" * 200)
    rotate_log(log, max_bytes=100)
    assert (tmp_path / "utter.log.old").read_text() == "y" * 200
    assert sorted(p.name for p in tmp_path.iterdir()) == ["utter.log.old"]


def test_missing_log_is_fine(tmp_path):
    assert rotate_log(tmp_path / "nope.log", max_bytes=1) is False
