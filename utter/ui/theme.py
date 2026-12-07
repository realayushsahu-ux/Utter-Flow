"""Light and dark styling for the main window. Dark follows Windows' "app mode" setting."""
import re

QSS = """
* { font-family: 'Segoe UI'; font-size: 13px; color: #1C1A22; }
QMainWindow, QDialog, #Content { background: #FBFAF7; }
#Sidebar { background: #F3F1EC; border-right: 1px solid #E7E4DC; }
#Brand { font-size: 17px; font-weight: 700; color: #15131C; }
#NavBtn { text-align: left; padding: 9px 12px; border: none; border-radius: 9px;
          background: transparent; color: #4A4754; font-weight: 600; }
#NavBtn:hover { background: #EAE7E0; }
#NavBtn:checked { background: #FFFFFF; color: #15131C; border: 1px solid #E3E0D8; }
#H1 { font-family: Georgia; font-size: 28px; color: #15131C; }
#H2 { font-size: 15px; font-weight: 700; color: #15131C; }
#H3 { font-weight: 600; color: #1C1A22; }
#Muted { color: #7A7684; }
#Small { color: #8E8A97; font-size: 12px; }
#Sample { color: #4A4754; font-size: 12px; }
#Card { background: #FFFFFF; border: 1px solid #ECE9E2; border-radius: 14px; }
#StatNum { font-family: Georgia; font-size: 26px; color: #15131C; }
#Banner { background: #15131C; border-radius: 14px; }
#Banner QLabel { color: #F4F2FA; }
#Kbd { background: #2A2733; color: #FFFFFF; border-radius: 6px; padding: 3px 8px; font-weight: 700; }
#KbdLight { background: #F1EEE8; border: 1px solid #E0DCD3; border-bottom: 2px solid #D6D1C6;
            border-radius: 6px; padding: 3px 9px; font-weight: 700; color: #2A2733; }
QLineEdit, QComboBox, QPlainTextEdit { background: #FFFFFF; border: 1px solid #E0DCD3; border-radius: 9px;
            padding: 7px 10px; selection-background-color: #D9CCFF; }
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus { border: 1px solid #8B5CF6; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: #FFFFFF; border: 1px solid #E0DCD3; selection-background-color: #F1ECFF;
            selection-color: #15131C; outline: 0; }
QPushButton { background: #FFFFFF; border: 1px solid #E0DCD3; border-radius: 9px; padding: 7px 14px; font-weight: 600; }
QPushButton:hover { background: #F6F4EF; }
QPushButton#Primary { background: #15131C; color: #FFFFFF; border: none; }
QPushButton#Primary:hover { background: #2C2936; }
QPushButton#Ghost { background: transparent; border: none; color: #7A7684; padding: 4px 8px; }
QPushButton#Ghost:hover { color: #15131C; background: #F1EEE8; }
QPushButton#Chip { background: #F4F1FF; border: 1px solid #E2DAFF; color: #4C2DB8; border-radius: 14px; padding: 5px 12px; }
QPushButton#Chip:hover { background: #FFE9E4; border-color: #FFC9BB; color: #B23A1C; }
QPushButton#Option { text-align: left; padding: 12px 14px; border-radius: 12px; background: #FFFFFF; }
QPushButton#Option:checked { border: 2px solid #15131C; background: #FFFFFF; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { width: 8px; background: transparent; }
QScrollBar::handle:vertical { background: #DCD8CF; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QProgressBar { background: #EDEAE3; border: none; border-radius: 4px; height: 8px; }
QProgressBar::chunk { border-radius: 4px; background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #FF7A59, stop:1 #8B5CF6); }
QToolTip { background: #15131C; color: #FFFFFF; border: none; padding: 5px 8px; }
"""

# light colour -> dark colour. Every colour in QSS (and the few painted by hand) is listed here.
DARK = {
    "#1C1A22": "#E9E7EF", "#FBFAF7": "#141318", "#F3F1EC": "#1B1A20", "#E7E4DC": "#2B2932",
    "#15131C": "#F4F2FA", "#4A4754": "#B9B5C4", "#EAE7E0": "#26242D", "#FFFFFF": "#201F26",
    "#E3E0D8": "#34313C", "#7A7684": "#9A96A6", "#8E8A97": "#8A8696", "#ECE9E2": "#2B2932",
    "#2A2733": "#D8D4E2", "#F1EEE8": "#2A2930", "#E0DCD3": "#34313C", "#D6D1C6": "#3D3A46",
    "#D9CCFF": "#4C3A8C", "#F1ECFF": "#2E2647", "#F6F4EF": "#28262F", "#2C2936": "#DCD9E6",
    "#F4F1FF": "#2A2440", "#E2DAFF": "#3D3363", "#4C2DB8": "#C4B5FD", "#FFE9E4": "#3A2420",
    "#FFC9BB": "#6B3A2E", "#B23A1C": "#FF9C85", "#DCD8CF": "#3D3A46", "#EDEAE3": "#2B2932",
    "#D9D5CC": "#3D3A46",
}
# the banner and tooltips stay dark in both themes
DARK_EXTRA = """
#Banner { background: #24212E; }
#Banner QLabel { color: #F4F2FA; }
QToolTip { background: #2A2733; color: #FFFFFF; }
"""

_dark = False


def windows_dark() -> bool:
    """True when Windows is set to dark mode for apps (Settings > Personalisation > Colours)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except (OSError, ImportError):
        return False


def is_dark() -> bool:
    return _dark


def c(hex_color: str) -> str:
    """The colour to use in the current theme for a light-theme colour."""
    return DARK.get(hex_color.upper(), hex_color) if _dark else hex_color


def stylesheet(dark: bool) -> str:
    if not dark:
        return QSS
    return re.sub(r"#[0-9A-Fa-f]{6}\b", lambda m: DARK.get(m.group(0).upper(), m.group(0)), QSS) + DARK_EXTRA


def apply(qapp, dark: bool | None = None) -> bool:
    """Style the whole app; with dark=None follow Windows. Returns whether dark is on."""
    global _dark
    _dark = windows_dark() if dark is None else dark
    qapp.setStyleSheet(stylesheet(_dark))
    for w in qapp.allWidgets():
        w.update()
    return _dark
