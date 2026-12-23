"""The buttons' look: a copy of Zygote's 'light' 3D button (ui_ux/theme.py, Theme.button_rules)."""
BUTTON_RULES = '''QPushButton { color: #000000; background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #fdfdfd, stop:1 #d9d9d9);
              border: 1px solid #8a8a8a; border-radius: 4px; padding: 5px 14px; min-height: 20px; }
QPushButton:hover { background: #eaf3ff; border-color: #3b7bd4; }
QPushButton:pressed { background: #c4d6ee; padding-top: 6px; padding-bottom: 4px; }
QPushButton:disabled { color: #8a8a8a; }'''
