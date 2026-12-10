from PyQt6.QtGui import QIcon, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtCore import QByteArray, QRectF, Qt

SVG_PATHS = {
    "settings": """
        <circle cx="12" cy="12" r="3" fill="none" stroke="{c}" stroke-width="2"/>
        <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1.02 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    """,
    "sparkles": """
        <path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3z" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>
        <path d="M19 16l.9 2.1L22 19l-2.1.9L19 22l-.9-2.1L16 19l2.1-.9L19 16z" fill="{c}"/>
    """,
    "palette": """
        <circle cx="12" cy="12" r="9" fill="none" stroke="{c}" stroke-width="2"/>
        <circle cx="9" cy="10" r="1.3" fill="{c}"/>
        <circle cx="12" cy="8" r="1.3" fill="{c}"/>
        <circle cx="15" cy="10" r="1.3" fill="{c}"/>
        <circle cx="15" cy="14" r="1.3" fill="{c}"/>
    """,
    "board": """
        <rect x="3" y="3" width="18" height="18" rx="2" fill="none" stroke="{c}" stroke-width="2"/>
        <rect x="3" y="3" width="6" height="6" fill="{c}"/>
        <rect x="15" y="3" width="6" height="6" fill="{c}"/>
        <rect x="9" y="9" width="6" height="6" fill="{c}"/>
        <rect x="3" y="15" width="6" height="6" fill="{c}"/>
        <rect x="15" y="15" width="6" height="6" fill="{c}"/>
    """,
    "knight": """
        <path d="M19 20H5v-2c0-2 2-3.5 4.5-4.5L8 10l-3 1-1-3 4-4h3l2 2c2 0 4 1.5 4 4.5 0 2.5-1.5 4.5-3 6l5 1.5V20z" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>
    """,
    "sun": """
        <circle cx="12" cy="12" r="4" fill="none" stroke="{c}" stroke-width="2"/>
        <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" stroke="{c}" stroke-width="2" stroke-linecap="round"/>
    """,
    "moon": """
        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    """,
    "bolt": """
        <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>
    """,
    "ice": """
        <path d="M12 2v20M2 12h20M4.93 4.93l14.14 14.14M19.07 4.93L4.93 19.07" stroke="{c}" stroke-width="2" stroke-linecap="round"/>
    """,
    "terminal": """
        <rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="{c}" stroke-width="2"/>
        <polyline points="7 9 10 12 7 15" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <line x1="12" y1="15" x2="17" y2="15" stroke="{c}" stroke-width="2" stroke-linecap="round"/>
    """,
    "tree": """
        <polygon points="12 3 5 12 9 12 4 18 20 18 15 12 19 12 12 3" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>
        <line x1="12" y1="18" x2="12" y2="21" stroke="{c}" stroke-width="2" stroke-linecap="round"/>
    """,
    "refresh": """
        <polyline points="23 4 23 10 17 10" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    """,
    "bulb": """
        <path d="M9 18h6M10 22h4M12 2a7 7 0 0 0-4 12.7V17h8v-2.3A7 7 0 0 0 12 2z" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    """,
    "check": """
        <polyline points="20 6 9 17 4 12" fill="none" stroke="{c}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
    """,
    "trophy": """
        <path d="M6 9H4.5a2.5 2.5 0 0 1 0-5H6M18 9h1.5a2.5 2.5 0 0 0 0-5H18M4 22h16M10 14.66V17c0 .55-.47.98-.97 1.21C7.85 18.75 7 20.24 7 22M14 14.66V17c0 .55.47.98.97 1.21C16.15 18.75 17 20.24 17 22M18 2H6v7a6 6 0 0 0 12 0V2z" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
    """,
    "crown": """
        <path d="M2 18h20v2H2v-2zm2-3l2-9 6 5 6-5 2 9H4z" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>
    """,
    "book": """
        <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"/>
        <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>
    """,
}


def get_svg_icon(name: str, color: str = "#ffffff", size: int = 18, hover_color: str = None) -> QIcon:
    if hover_color is None:
        hover_color = color
    icon = QIcon()
    for mode, col in [(QIcon.Mode.Normal, color), (QIcon.Mode.Active, hover_color)]:
        body = SVG_PATHS.get(name, SVG_PATHS["settings"]).format(c=col)
        svg_str = f'<svg xmlns="http://w3.org" viewBox="0 0 24 24" width="{size*2}" height="{size*2}">{body}</svg>'
        renderer = QSvgRenderer(QByteArray(svg_str.encode("utf-8")))
        pixmap = QPixmap(size * 2, size * 2)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(painter, QRectF(0, 0, size * 2, size * 2))
        painter.end()
        pixmap.setDevicePixelRatio(2.0)
        icon.addPixmap(pixmap, mode)
    return icon

