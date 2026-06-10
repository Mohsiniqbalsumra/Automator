"""Liquid-glass light / dark palettes and the global stylesheet builder."""

LIGHT = {
    "grad_top":   "#F7F4ED",
    "grad_bottom":"#E6E0D2",
    "sidebar":    "rgba(255,255,255,0.45)",
    "titlebar":   "rgba(255,255,255,0.35)",
    "glass_a":    "rgba(255,255,255,0.72)",
    "glass_b":    "rgba(255,255,255,0.50)",
    "glass_border":"rgba(255,255,255,0.85)",
    "hover":      "rgba(255,255,255,0.55)",
    "selected":   "rgba(224,120,47,0.16)",
    "text":       "#2E2C28",
    "text_muted": "#7C766B",
    "section":    "#A89F90",
    "icon":       "#54504A",
    "divider":    "rgba(0,0,0,0.08)",
    "accent":     "#E0782F",
    "accent_2":   "#F0954D",
    "accent_text":"#FFFFFF",
    "input_bg":   "rgba(255,255,255,0.75)",
    "input_line": "rgba(0,0,0,0.12)",
    "switch_off": "rgba(0,0,0,0.20)",
    "badge_bg":   "rgba(224,120,47,0.15)",
    "badge_text": "#B45A18",
    "danger":     "#C0492F",
    "shadow":     (0, 0, 0, 38),
}

DARK = {
    "grad_top":   "#26241F",
    "grad_bottom":"#141312",
    "sidebar":    "rgba(255,255,255,0.05)",
    "titlebar":   "rgba(255,255,255,0.04)",
    "glass_a":    "rgba(255,255,255,0.09)",
    "glass_b":    "rgba(255,255,255,0.05)",
    "glass_border":"rgba(255,255,255,0.13)",
    "hover":      "rgba(255,255,255,0.09)",
    "selected":   "rgba(240,138,67,0.26)",
    "text":       "#F0ECE3",
    "text_muted": "#A39D92",
    "section":    "#8A8478",
    "icon":       "#CFC9BE",
    "divider":    "rgba(255,255,255,0.10)",
    "accent":     "#F08A43",
    "accent_2":   "#FFA866",
    "accent_text":"#1A1916",
    "input_bg":   "rgba(255,255,255,0.08)",
    "input_line": "rgba(255,255,255,0.16)",
    "switch_off": "rgba(255,255,255,0.22)",
    "badge_bg":   "rgba(240,138,67,0.20)",
    "badge_text": "#F0A461",
    "danger":     "#E0735A",
    "shadow":     (0, 0, 0, 110),
}


def palette(name: str) -> dict:
    return DARK if name == "dark" else LIGHT


def build_stylesheet(p: dict) -> str:
    return f"""
* {{ font-family: "Segoe UI", "Inter", sans-serif; color: {p['text']}; }}

#MainWindow {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 {p['grad_top']}, stop:1 {p['grad_bottom']});
}}
#RightWrap, #Content, #Page, QStackedWidget {{ background: transparent; }}
#Sidebar  {{ background: {p['sidebar']};  border-right: 1px solid {p['divider']}; }}
#TitleBar {{ background: {p['titlebar']}; border-bottom: 1px solid {p['divider']}; }}
#StatusBar {{ background: transparent; border-top: 1px solid {p['divider']}; }}

#SectionLabel {{ color: {p['section']}; font-size: 11px; font-weight: 700; letter-spacing: 1.6px; }}
QLabel#NavText    {{ color: {p['text']};       font-size: 13px; background: transparent; }}
QLabel#FooterText {{ color: {p['text_muted']}; font-size: 12px; background: transparent; }}

#Divider {{ background: {p['divider']}; border: none; }}

NavItem {{ background: transparent; border-radius: 11px; }}
NavItem:hover {{ background: {p['hover']}; }}
NavItem[selected="true"] {{ background: {p['selected']}; }}

/* glass panels */
#Section, #OptionCard, #GlassPanel {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {p['glass_a']}, stop:1 {p['glass_b']});
    border: 1px solid {p['glass_border']};
    border-radius: 16px;
}}
#OptionCard:hover {{ border: 1px solid {p['accent']}; }}
#Row {{ background: transparent; }}

QLabel#PageTitle    {{ font-size: 23px; font-weight: 800; color: {p['text']}; background: transparent; }}
QLabel#PageSubtitle {{ font-size: 13px; color: {p['text_muted']}; background: transparent; }}
QLabel#Body         {{ font-size: 13px; color: {p['text']}; background: transparent; }}
QLabel#Muted        {{ font-size: 12px; color: {p['text_muted']}; background: transparent; }}
QLabel#SectionTitle {{ font-size: 14px; font-weight: 700; color: {p['text']}; background: transparent; }}

QLabel#Badge {{
    background: {p['badge_bg']}; color: {p['badge_text']};
    font-size: 11px; font-weight: 700; border-radius: 9px; padding: 2px 9px;
}}
QLabel#Kbd {{
    background: {p['input_bg']}; color: {p['text']};
    border: 1px solid {p['input_line']}; border-radius: 7px;
    padding: 3px 9px; font-size: 12px; font-weight: 700;
}}

/* window + toggle buttons */
QPushButton#WinBtn, QPushButton#ToggleBtn {{ background: transparent; border: none; }}
QPushButton#ToggleBtn {{ border-radius: 8px; }}
QPushButton#WinBtn:hover, QPushButton#ToggleBtn:hover {{ background: {p['hover']}; }}
QPushButton#CloseBtn {{ background: transparent; border: none; }}
QPushButton#CloseBtn:hover {{ background: #E81123; }}

QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
        stop:0 {p['accent_2']}, stop:1 {p['accent']});
    color: {p['accent_text']};
    border: none; border-radius: 11px; padding: 9px 20px; font-size: 13px; font-weight: 700;
}}
QPushButton#Primary:hover {{ background: {p['accent_2']}; }}
QPushButton#Danger {{
    background: {p['danger']}; color: #FFFFFF;
    border: none; border-radius: 11px; padding: 9px 20px; font-size: 13px; font-weight: 700;
}}
QPushButton#Ghost {{
    background: {p['input_bg']}; color: {p['text']};
    border: 1px solid {p['input_line']}; border-radius: 10px; padding: 8px 16px; font-size: 13px;
}}
QPushButton#Ghost:hover {{ background: {p['hover']}; border: 1px solid {p['accent']}; }}

QLineEdit, QComboBox, QTimeEdit, QSpinBox {{
    background: {p['input_bg']}; color: {p['text']};
    border: 1px solid {p['input_line']}; border-radius: 10px; padding: 7px 11px; font-size: 13px;
    selection-background-color: {p['accent']}; min-height: 20px;
}}
QLineEdit:focus, QComboBox:focus, QTimeEdit:focus, QSpinBox:focus {{ border: 1px solid {p['accent']}; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox QAbstractItemView {{
    background: {p['grad_top']}; color: {p['text']};
    border: 1px solid {p['glass_border']}; border-radius: 10px; padding: 4px;
    selection-background-color: {p['accent']};
    selection-color: {p['accent_text']};
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    min-height: 26px; padding: 4px 8px; border-radius: 7px;
    color: {p['text']}; background: transparent;
}}
QComboBox QAbstractItemView::item:hover {{
    background: {p['selected']}; color: {p['text']};
}}
QComboBox QAbstractItemView::item:selected {{
    background: {p['accent']}; color: {p['accent_text']};
}}

/* QListWidget — used in program picker etc.  Must be visible in BOTH themes. */
QListWidget {{
    background: {p['input_bg']}; color: {p['text']};
    border: 1px solid {p['input_line']}; border-radius: 10px; padding: 4px;
    outline: none;
}}
QListWidget::item {{
    color: {p['text']}; background: transparent;
    padding: 6px 10px; border-radius: 7px;
}}
QListWidget::item:hover {{ background: {p['hover']}; color: {p['text']}; }}
QListWidget::item:selected {{
    background: {p['accent']}; color: {p['accent_text']};
}}

QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p['input_line']}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {p['accent']}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}

QMenu {{ background: {p['grad_top']}; color: {p['text']};
    border: 1px solid {p['glass_border']}; border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 7px 22px; border-radius: 7px; }}
QMenu::item:selected {{ background: {p['selected']}; }}
QMenu::separator {{ height: 1px; background: {p['divider']}; margin: 5px 8px; }}

QToolTip {{ background: {p['grad_top']}; color: {p['text']};
    border: 1px solid {p['glass_border']}; padding: 5px 9px; border-radius: 8px; }}
QSizeGrip {{ background: transparent; }}

/* flip-style time / timer picker (clock_editor.py) — NO hover effects */
#FlipCard {{
    background: {p['input_bg']};
    border: 1px solid {p['input_line']};
    border-radius: 14px;
}}
QLabel#FlipColon {{
    font-size: 30px; font-weight: 700; color: {p['text_muted']};
    background: transparent;
}}
QPushButton#FlipChevron {{ background: transparent; border: none; border-radius: 8px; }}
/* (no :hover — user asked for a clean picker, no highlight on hover) */
QSpinBox#FlipSpin {{
    font-size: 30px; font-weight: 800; color: {p['text']};
    background: transparent; border: none;
    border-radius: 10px; padding: 0; min-height: 0;
}}
QSpinBox#FlipSpin:focus {{
    background: {p['selected']};
}}

/* compact flip-style numeric input (CompactFlipSpin) — used for Loop intervals */
#CompactFlip {{
    background: {p['input_bg']};
    border: 1px solid {p['input_line']};
    border-radius: 10px;
}}
QSpinBox#CompactFlipSpin {{
    font-size: 14px; font-weight: 700; color: {p['text']};
    background: transparent; border: none;
    padding: 0; min-height: 0;
}}
QSpinBox#CompactFlipSpin:focus {{ background: {p['selected']}; border-radius: 6px; }}
QPushButton#CompactChev {{ background: transparent; border: none; border-radius: 4px; }}

/* social-media icon buttons on About page (clickable hyperlinks) */
QPushButton#Social {{
    background: {p['input_bg']}; border: 1px solid {p['input_line']};
    border-radius: 22px; padding: 6px;
}}
QPushButton#Social:hover {{ border: 1px solid {p['accent']}; background: {p['selected']}; }}

/* clickable toggle-row (LoopPage action rows — whole row toggles) */
#ToggleRow {{ background: transparent; border-radius: 10px; }}
#ToggleRow:hover {{ background: {p['hover']}; }}

/* AI chat: sticky input bar at the bottom of the page */
#ChatInputBar {{
    background: {p['titlebar']};
    border-top: 1px solid {p['divider']};
}}
#ChatScrollArea {{ background: transparent; border: none; }}

/* collapsible section header (widgets.py CollapsibleSection) */
QPushButton#CollapseHeader {{
    background: transparent; border: none; color: {p['text']};
    font-size: 14px; font-weight: 700;
    text-align: left; padding: 4px 0;
}}
QPushButton#CollapseHeader:hover {{ color: {p['accent']}; }}

/* hotkey recorder button (widgets.py HotkeyRecorder) */
QPushButton#HotkeyRecorder {{
    background: {p['input_bg']}; color: {p['text']};
    border: 1px solid {p['input_line']}; border-radius: 10px;
    padding: 7px 14px; font-size: 13px; font-weight: 600;
    text-align: left;
}}
QPushButton#HotkeyRecorder:hover {{ border: 1px solid {p['accent']}; }}
QPushButton#HotkeyRecorder[recording="true"] {{
    border: 1px solid {p['accent']};
    background: {p['selected']};
    color: {p['accent']};
}}

/* AI helper chat (pages.py AIHelperPage) */
#ChatBubble {{
    background: {p['glass_a']};
    border: 1px solid {p['glass_border']};
    border-radius: 14px;
    padding: 10px 14px;
}}
#ChatBubbleUser {{
    background: {p['accent']};
    color: {p['accent_text']};
    border: none; border-radius: 14px;
    padding: 10px 14px;
}}
#ChatChip {{
    background: {p['input_bg']}; color: {p['text']};
    border: 1px solid {p['input_line']}; border-radius: 16px;
    padding: 6px 12px; font-size: 12px;
}}
#ChatChip:hover {{ border: 1px solid {p['accent']}; background: {p['selected']}; }}
"""
