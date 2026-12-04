QSS = """
* { font-family: 'Segoe UI'; font-size: 13px; color: #1C1A22; }
QMainWindow, #Content { background: #FBFAF7; }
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
QComboBox QAbstractItemView { background: white; border: 1px solid #E0DCD3; selection-background-color: #F1ECFF;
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
QToolTip { background: #15131C; color: white; border: none; padding: 5px 8px; }
"""
