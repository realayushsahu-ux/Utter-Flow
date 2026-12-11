"""When Windows privacy settings block the mic, Utter says so and opens the right settings page."""
from utter import system
from utter.app import MIC_BLOCKED_MSG, mic_error_message


def test_not_blocked_when_nothing_denies():
    assert system.microphone_blocked(read=lambda hive, sub: "Allow") is False
    assert system.microphone_blocked(read=lambda hive, sub: None) is False


def test_blocked_when_desktop_apps_denied():
    def read(hive, sub):
        return "Deny" if sub.endswith("NonPackaged") else "Allow"
    assert system.microphone_blocked(read=read) is True


def test_blocked_when_whole_pc_denied():
    def read(hive, sub):
        return "Deny" if hive == system.winreg.HKEY_LOCAL_MACHINE else "Allow"
    assert system.microphone_blocked(read=read) is True


def test_plain_message_when_not_blocked():
    opened = []
    assert mic_error_message(blocked=False, opener=opened.append) == "Microphone not available"
    assert opened == []


def test_blocked_message_opens_privacy_settings():
    opened = []
    assert mic_error_message(blocked=True, opener=opened.append) == MIC_BLOCKED_MSG
    assert [u.toString() for u in opened] == [system.MIC_PRIVACY_URL]


def test_opener_failure_still_gives_message():
    def boom(url):
        raise OSError("no shell")
    assert mic_error_message(blocked=True, opener=boom) == MIC_BLOCKED_MSG
