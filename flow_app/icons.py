"""Feather-style line icons rendered from inline SVG to crisp QPixmaps/QIcons."""

from PyQt6.QtCore import Qt, QByteArray
from PyQt6.QtGui import QPixmap, QPainter, QIcon
from PyQt6.QtSvg import QSvgRenderer

ICONS = {
    # brand
    "logo": ('<line x1="4" y1="14" x2="4" y2="17"/>'
             '<line x1="8" y1="9"  x2="8" y2="17"/>'
             '<line x1="12" y1="5" x2="12" y2="17"/>'
             '<line x1="16" y1="11" x2="16" y2="17"/>'
             '<line x1="20" y1="8" x2="20" y2="17"/>'),

    # navigation
    "target": ('<circle cx="12" cy="12" r="10"/>'
               '<circle cx="12" cy="12" r="6"/>'
               '<circle cx="12" cy="12" r="2"/>'),
    "loop": ('<polyline points="23 4 23 10 17 10"/>'
             '<polyline points="1 20 1 14 7 14"/>'
             '<path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>'),
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "database": ('<ellipse cx="12" cy="5" rx="9" ry="3"/>'
                 '<path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/>'
                 '<path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/>'),
    "settings": ('<circle cx="12" cy="12" r="3"/>'
                 '<path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 '
                 '2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 '
                 '1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 '
                 '1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 '
                 '1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 '
                 '1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 '
                 '2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 '
                 '2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 '
                 '0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 '
                 '1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/>'),
    "file": ('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
             '<polyline points="14 2 14 8 20 8"/>'
             '<line x1="16" y1="13" x2="8" y2="13"/>'
             '<line x1="16" y1="17" x2="8" y2="17"/>'
             '<polyline points="10 9 9 9 8 9"/>'),
    "info": ('<circle cx="12" cy="12" r="10"/>'
             '<line x1="12" y1="16" x2="12" y2="12"/>'
             '<line x1="12" y1="8" x2="12.01" y2="8"/>'),

    # title bar / controls
    "menu": ('<line x1="3" y1="12" x2="21" y2="12"/>'
             '<line x1="3" y1="6"  x2="21" y2="6"/>'
             '<line x1="3" y1="18" x2="21" y2="18"/>'),
    "min": '<line x1="5" y1="12" x2="19" y2="12"/>',
    "max": '<rect x="5" y="5" width="14" height="14" rx="1.5"/>',
    "restore": ('<path d="M8 8V6.5A1.5 1.5 0 0 1 9.5 5h8A1.5 1.5 0 0 1 19 6.5v8a1.5 1.5 0 0 1-1.5 1.5H16"/>'
                '<rect x="5" y="8" width="11" height="11" rx="1.5"/>'),
    "close": ('<line x1="6" y1="6" x2="18" y2="18"/>'
              '<line x1="6" y1="18" x2="18" y2="6"/>'),

    # misc / pages
    "sun": ('<circle cx="12" cy="12" r="4.5"/>'
            '<line x1="12" y1="2" x2="12" y2="4.5"/><line x1="12" y1="19.5" x2="12" y2="22"/>'
            '<line x1="2" y1="12" x2="4.5" y2="12"/><line x1="19.5" y1="12" x2="22" y2="12"/>'
            '<line x1="4.9" y1="4.9" x2="6.7" y2="6.7"/><line x1="17.3" y1="17.3" x2="19.1" y2="19.1"/>'
            '<line x1="4.9" y1="19.1" x2="6.7" y2="17.3"/><line x1="17.3" y1="6.7" x2="19.1" y2="4.9"/>'),
    "moon": '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 16 14"/>',
    "timer": ('<line x1="10" y1="2" x2="14" y2="2"/>'
              '<line x1="12" y1="14" x2="15" y2="11"/>'
              '<circle cx="12" cy="14" r="8"/>'),
    "power": '<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/><line x1="12" y1="2" x2="12" y2="12"/>',
    "folder": '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>',
    "play": '<polygon points="6 4 20 12 6 20 6 4"/>',
    "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "trash": ('<polyline points="3 6 5 6 21 6"/>'
              '<path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'
              '<line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/>'
              '<path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>'),
    "download": ('<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
                 '<polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>'),
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "chevron": '<polyline points="9 6 15 12 9 18"/>',
    "chevron_down": '<polyline points="6 9 12 15 18 9"/>',
    "chevron_up": '<polyline points="18 15 12 9 6 15"/>',
    "automator": '<polygon points="13 2 4 14 11 14 11 22 20 10 13 10 13 2"/>',
    "bell": ('<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/>'
             '<path d="M13.73 21a2 2 0 0 1-3.46 0"/>'),
    "power_off": ('<path d="M18.36 6.64a9 9 0 1 1-12.73 0"/>'
                  '<line x1="12" y1="2" x2="12" y2="12"/>'),
    "back": '<line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/>',
    "book": ('<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/>'
             '<path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>'),
    "user": ('<path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/>'
             '<circle cx="12" cy="7" r="4"/>'),
    "chat": ('<path d="M21 11.5a8.38 8.38 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 '
             '8.38 8.38 0 0 1-3.8-.9L3 21l1.9-5.7a8.38 8.38 0 0 1-.9-3.8 8.5 '
             '8.5 0 0 1 4.7-7.6 8.38 8.38 0 0 1 3.8-.9h.5a8.48 8.48 0 0 1 '
             '8 8v.5z"/>'),
    "spark": ('<polygon points="12 2 14.5 9 22 12 14.5 15 12 22 9.5 15 2 12 9.5 9 12 2"/>'),
    "send":  ('<line x1="22" y1="2" x2="11" y2="13"/>'
              '<polygon points="22 2 15 22 11 13 2 9 22 2"/>'),
    "monitor": ('<rect x="2" y="3" width="20" height="14" rx="2"/>'
                '<line x1="8" y1="21" x2="16" y2="21"/>'
                '<line x1="12" y1="17" x2="12" y2="21"/>'),

    # social / contact icons (used by author.py / AboutPage)
    "twitter":   ('<path d="M22 5.8a8.5 8.5 0 0 1-2.4.7 4.2 4.2 0 0 0 1.8-2.3 8.4 '
                  '8.4 0 0 1-2.7 1A4.2 4.2 0 0 0 11.5 9a11.9 11.9 0 0 1-8.6-4.4 '
                  '4.2 4.2 0 0 0 1.3 5.6 4.2 4.2 0 0 1-1.9-.5v.1a4.2 4.2 0 0 0 '
                  '3.4 4.1 4.2 4.2 0 0 1-1.9.1 4.2 4.2 0 0 0 3.9 2.9A8.4 8.4 0 0 '
                  '1 2 18.6 11.9 11.9 0 0 0 8.4 20.5c7.7 0 11.9-6.4 11.9-11.9 '
                  'v-.5A8.4 8.4 0 0 0 22 5.8z"/>'),
    "youtube":   ('<rect x="2" y="5" width="20" height="14" rx="3"/>'
                  '<polygon points="10 9 16 12 10 15" fill="currentColor"/>'),
    "instagram": ('<rect x="3" y="3" width="18" height="18" rx="5"/>'
                  '<circle cx="12" cy="12" r="4"/>'
                  '<circle cx="17.5" cy="6.5" r="1" fill="currentColor"/>'),
    "github":    ('<path d="M9 19c-4 1-4-2-6-2m12 5v-3a2.6 2.6 0 0 0-.8-2c2.8-.3 '
                  '5.7-1.4 5.7-6a4.7 4.7 0 0 0-1.3-3.2 4.4 4.4 0 0 0-.1-3.2s-1.1-'
                  '.3-3.5 1.3a12 12 0 0 0-6.3 0C6.3 1.6 5.2 1.9 5.2 1.9a4.4 4.4 '
                  '0 0 0-.1 3.2A4.7 4.7 0 0 0 3.8 8.3c0 4.6 2.9 5.7 5.7 6A2.6 '
                  '2.6 0 0 0 8.7 16v3"/>'),
    "linkedin":  ('<path d="M16 8a6 6 0 0 1 6 6v7h-4v-7a2 2 0 0 0-4 0v7h-4v-7a6 '
                  '6 0 0 1 6-6z"/>'
                  '<rect x="2" y="9" width="4" height="12"/>'
                  '<circle cx="4" cy="4" r="2"/>'),
    "discord":   ('<path d="M5 6c4-2 10-2 14 0a17 17 0 0 1 3 12 13 13 0 0 1-4 '
                  '2l-1-2c-3 1-6 1-9 0l-1 2a13 13 0 0 1-4-2 17 17 0 0 1 3-12z"/>'
                  '<circle cx="9" cy="13" r="1" fill="currentColor"/>'
                  '<circle cx="15" cy="13" r="1" fill="currentColor"/>'),
    "mail":      ('<path d="M4 4h16a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2'
                  'V6a2 2 0 0 1 2-2z"/>'
                  '<polyline points="22 6 12 13 2 6"/>'),
    "globe":     ('<circle cx="12" cy="12" r="10"/>'
                  '<line x1="2" y1="12" x2="22" y2="12"/>'
                  '<path d="M12 2a15 15 0 0 1 4 10 15 15 0 0 1-4 10 15 15 0 0 1-'
                  '4-10 15 15 0 0 1 4-10z"/>'),
}


def svg_pixmap(name: str, color: str, size: int = 20, stroke: float = 2.0) -> QPixmap:
    # Gracefully fall back to the generic "user" glyph when an unknown name
    # is requested (e.g. someone edited author.py with a custom avatar tag).
    inner = ICONS.get(name) or ICONS.get("user", "")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round">{inner}</svg>'
    )
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    renderer.render(p)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def svg_icon(name: str, color: str, size: int = 16, stroke: float = 1.7) -> QIcon:
    return QIcon(svg_pixmap(name, color, size, stroke))
