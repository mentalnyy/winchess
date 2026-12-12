from models import (get_total_solved_count, get_current_title_info, get_unlocked_titles, get_achievements_list, set_active_title, activate_sponsor_code, get_device_id, SPONSORS_HALL_OF_FAME)
from PyQt6.QtWidgets import (QApplication, QLineEdit, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QGridLayout, QScrollArea, QFrame, QSizePolicy)
from PyQt6.QtCore import Qt, QRectF, QSize, QPointF
from models import THEME, TOPICS, ProgressManager, SECTIONS, UI_THEMES, BOARD_THEMES, get_available_piece_sets, get_available_svg_boards, THEME_PRESETS, get_card_style
from board_widget import ChessBoardWidget
import os
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap, QPen, QBrush, QPolygonF
from PyQt6.QtSvg import QSvgRenderer
from icons import get_svg_icon


class CatalogScreen(QWidget):
    def __init__(self, progress_mgr, on_topic_click, parent=None):
        super().__init__(parent)
        self.progress_mgr = progress_mgr
        self.on_topic_click = on_topic_click
        self.current_section = "basics"
        self.opening_side = None
        self.tab_buttons = {}

        self.outer_layout = QVBoxLayout(self)
        self.outer_layout.setContentsMargins(0, 0, 0, 0)
        self.outer_layout.setSpacing(0)
        self.setup_ui()

    def setup_ui(self):
        # --- Верхняя панель вкладок разделов с горизонтальным скроллом ---
        self.tabs_scroll = QScrollArea()
        self.tabs_scroll.setWidgetResizable(True)
        self.tabs_scroll.setFixedHeight(50)
        self.tabs_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabs_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        self.tab_bar = QWidget()
        tab_layout = QHBoxLayout(self.tab_bar)
        tab_layout.setContentsMargins(32, 0, 32, 0)
        tab_layout.setSpacing(28)

        for sec in SECTIONS:
            btn = QPushButton(sec["title"])
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
            btn.clicked.connect(lambda checked, s_id=sec["id"]: self.switch_section(s_id))
            tab_layout.addWidget(btn)
            self.tab_buttons[sec["id"]] = btn

        tab_layout.addStretch()
        self.tabs_scroll.setWidget(self.tab_bar)

        def tabs_wheel_event(event):
            bar = self.tabs_scroll.horizontalScrollBar()
            bar.setValue(bar.value() - event.angleDelta().y())
        self.tabs_scroll.wheelEvent = tabs_wheel_event

        self.outer_layout.addWidget(self.tabs_scroll)

        # --- Основная область со скроллом для большого числа карточек ---
        self.content_scroll = QScrollArea()
        self.content_scroll.setWidgetResizable(True)
        self.content_scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.content = QWidget()
        self.layout = QVBoxLayout(self.content)
        self.layout.setContentsMargins(24, 24, 24, 24)

        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.subtitle_label = QLabel()
        self.subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.layout.addWidget(self.title_label)
        self.layout.addWidget(self.subtitle_label)
        self.layout.addSpacing(30)

        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background: transparent;")
        self.grid_container.setMaximumWidth(1100)
        self.grid_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.grid = QGridLayout(self.grid_container)
        self.grid.setSpacing(24)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setColumnStretch(3, 1)

        center_layout = QHBoxLayout()
        center_layout.addStretch()
        center_layout.addWidget(self.grid_container, 1)
        center_layout.addStretch()

        self.layout.addLayout(center_layout)
        self.layout.addStretch()

        self.content_scroll.setWidget(self.content)
        self.outer_layout.addWidget(self.content_scroll, 1)

        self.refresh()

    def switch_section(self, section_id):
        self.current_section = section_id
        self.refresh()

    def update_tabs_style(self):
        self.setStyleSheet("background: transparent;" if THEME.get("bg") == "#0d1a14" else f"background-color: {THEME['bg']};")
        self.tabs_scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {THEME['card_bg']};
                border: none;
                border-bottom: 1px solid {THEME['border']};
            }}
            QScrollBar:horizontal {{
                height: 4px;
                background: transparent;
            }}
            QScrollBar::handle:horizontal {{
                background: {THEME['border']};
                border-radius: 2px;
            }}
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
                width: 0px;
            }}
        """)
        self.tab_bar.setStyleSheet(f"background-color: {THEME['card_bg']};")
        self.content_scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {THEME['bg']};
                border: none;
            }}
            QScrollBar:vertical {{
                width: 8px;
                background: transparent;
            }}
            QScrollBar::handle:vertical {{
                background: {THEME['border']};
                border-radius: 4px;
            }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)
        self.content.setStyleSheet(f"background-color: {THEME['bg']};")
        self.title_label.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {THEME['text_main']};")
        self.subtitle_label.setStyleSheet(f"font-size: 14px; color: {THEME['text_muted']};")

        for sec_id, btn in self.tab_buttons.items():
            if sec_id == self.current_section:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        border: none;
                        border-bottom: 2px solid {THEME['accent']};
                        color: {THEME['accent']};
                        font-size: 14px;
                        font-weight: bold;
                        padding: 12px 4px;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        border: none;
                        border-bottom: 2px solid transparent;
                        color: {THEME['text_muted']};
                        font-size: 14px;
                        font-weight: 500;
                        padding: 12px 4px;
                    }}
                    QPushButton:hover {{
                        color: {THEME['text_main']};
                    }}
                """)

    def refresh(self):
        self.update_tabs_style()
        sec_info = next((s for s in SECTIONS if s["id"] == self.current_section), SECTIONS[0])
        self.title_label.setText(sec_info["title"])
        self.subtitle_label.setText(sec_info["subtitle"])

        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if self.current_section == "openings" and self.opening_side is None:
            def _open_side(sk):
                self.opening_side = sk
                self.refresh()

            def _make_king_badge(color_code):
                badge = QLabel()
                badge.setFixedSize(56, 56)
                badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                badge.setStyleSheet(f"background: {THEME['accent_light']}; border-radius: 14px; border: 1px solid {THEME['border']};")
                from models import get_app_dir as _gad; base_dir = _gad()
                piece_set = THEME.get("piece_set", "cburnett")
                if piece_set == "unicode":
                    piece_set = "cburnett"
                svg_path = os.path.join(base_dir, "assets", "pieces", piece_set, f"{color_code}K.svg")
                if os.path.isfile(svg_path):
                    renderer = QSvgRenderer(svg_path)
                    pm = QPixmap(42, 42)
                    pm.fill(Qt.GlobalColor.transparent)
                    p = QPainter(pm)
                    renderer.render(p)
                    p.end()
                    badge.setPixmap(pm)
                else:
                    badge.setText("♔" if color_code == "w" else "♚")
                    badge.setStyleSheet(f"font-size: 30px; color: {THEME['text_main']}; background: {THEME['accent_light']}; border-radius: 14px;")
                return badge

            side_choices = [
                ("white", "w", "Дебюты за белых", "Итальянская партия, Гамбит Эванса, Королевский и Северный гамбиты — играем первым номером!"),
                ("black", "b", "Дебюты за чёрных", "Защита Каро-Канн, ловушки против Итальянской партии (4... Nxe4!) и Сицилианская защита."),
            ]
            for col_idx, (side_key, k_code, s_title, s_desc) in enumerate(side_choices):
                box = QFrame()
                box.setCursor(Qt.CursorShape.PointingHandCursor)
                box.setStyleSheet(get_card_style())
                b_lay = QVBoxLayout(box)
                b_lay.setContentsMargins(24, 24, 24, 24)
                b_lay.setSpacing(14)

                top_row = QHBoxLayout()
                top_row.setSpacing(14)
                top_row.addWidget(_make_king_badge(k_code))
                lbl_t = QLabel(s_title)
                lbl_t.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {THEME['text_main']}; background: transparent; border: none;")
                top_row.addWidget(lbl_t, 1)
                b_lay.addLayout(top_row)

                lbl_d = QLabel(s_desc)
                lbl_d.setWordWrap(True)
                lbl_d.setStyleSheet(f"font-size: 14px; color: {THEME['text_muted']}; background: transparent; border: none;")
                b_lay.addWidget(lbl_d)
                b_lay.addStretch()

                btn_go = QPushButton("Открыть репертуар →")
                btn_go.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_go.setStyleSheet(f"background: {THEME['accent']}; color: white; font-weight: 700; padding: 10px 18px; border-radius: 10px; border: none;")
                btn_go.clicked.connect(lambda checked=False, sk=side_key: _open_side(sk))
                box.mousePressEvent = lambda ev, sk=side_key: _open_side(sk)
                b_lay.addWidget(btn_go)
                self.grid.addWidget(box, 0, col_idx)
            return

        if self.current_section == "openings" and self.opening_side is not None:
            back_btn = QPushButton("← Назад к выбору цвета (Белые / Чёрные)")
            back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            back_btn.setStyleSheet(f"background: {THEME['card_bg']}; color: {THEME['text_main']}; font-weight: 700; padding: 8px 16px; border-radius: 8px; border: 1px solid {THEME['border']};")
            back_btn.clicked.connect(lambda: (setattr(self, "opening_side", None), self.refresh()))
            self.grid.addWidget(back_btn, 0, 0, 1, 3, alignment=Qt.AlignmentFlag.AlignLeft)
            filtered_topics = [
                t for t in TOPICS
                if t.get("section", "basics") == "openings" and t.get("side", "white") == self.opening_side
            ]
            for i, topic in enumerate(filtered_topics):
                card = self.create_topic_card(topic)
                self.grid.addWidget(card, (i // 3) + 1, i % 3)
            return

        if self.current_section == "sparring" and getattr(self, "sparring_picker_mode", False):
            sp_side = getattr(self, "sparring_picker_side", None)
            if sp_side is None:
                back_sp = QPushButton("← Назад в меню спарринга")
                back_sp.setCursor(Qt.CursorShape.PointingHandCursor)
                back_sp.setStyleSheet(f"background: {THEME['card_bg']}; color: {THEME['text_main']}; font-weight: 700; padding: 8px 16px; border-radius: 8px; border: 1px solid {THEME['border']};")
                back_sp.clicked.connect(lambda: (setattr(self, "sparring_picker_mode", False), self.refresh()))
                self.grid.addWidget(back_sp, 0, 0, 1, 2, alignment=Qt.AlignmentFlag.AlignLeft)
                is_rgb = (THEME["bg"] == "#0b0816")
                for col_idx, (sk, s_title, s_desc) in enumerate([
                    ("white", "Спарринг за белых", "Выберите любой дебют за белых и отработайте его случайные ветки без подсказок!"),
                    ("black", "Спарринг за чёрных", "Выберите любую защиту за чёрных — соперник сделает 1-й ход, а вы проведёте свою схему!"),
                ]):
                    box = QFrame()
                    box.setCursor(Qt.CursorShape.PointingHandCursor)
                    box.setMinimumHeight(230)
                    b_css = "border-width: 2px; border-style: solid; border-top-color: #ff0055; border-right-color: #00f5d4; border-bottom-color: #22c55e; border-left-color: #a855f7;" if is_rgb else f"border: 1px solid {THEME['border']};"
                    box.setStyleSheet(f"QFrame {{ background: {THEME['card_bg']}; {b_css} border-radius: 16px; }}")
                    b_lay = QVBoxLayout(box)
                    b_lay.setContentsMargins(22, 20, 22, 20)
                    b_lay.setSpacing(12)
                    top_r = QHBoxLayout()
                    ico = QLabel("♔" if sk == "white" else "♚")
                    ico.setStyleSheet(f"font-size: 32px; color: {'#00f5d4' if sk == 'white' else '#ec4899'}; background: transparent; border: none;")
                    lbl_t = QLabel(s_title)
                    lbl_t.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {THEME['text_main']}; background: transparent; border: none;")
                    top_r.addWidget(ico)
                    top_r.addWidget(lbl_t, 1)
                    b_lay.addLayout(top_r)
                    lbl_d = QLabel(s_desc)
                    lbl_d.setWordWrap(True)
                    lbl_d.setStyleSheet(f"font-size: 14px; color: {THEME['text_muted']}; background: transparent; border: none;")
                    b_lay.addWidget(lbl_d)
                    b_lay.addStretch()
                    btn_go = QPushButton("Выбрать дебют →")
                    btn_go.setCursor(Qt.CursorShape.PointingHandCursor)
                    btn_go.setStyleSheet(f"background: {THEME['accent']}; color: white; font-weight: 700; padding: 10px 18px; border-radius: 10px; border: none;")
                    btn_go.clicked.connect(lambda checked=False, s=sk: (setattr(self, "sparring_picker_side", s), self.refresh()))
                    box.mousePressEvent = lambda ev, s=sk: (setattr(self, "sparring_picker_side", s), self.refresh(), None)[-1]
                    b_lay.addWidget(btn_go)
                    self.grid.addWidget(box, 1, col_idx)
                return

            back_sp = QPushButton("← Назад к выбору цвета (Белые / Чёрные)")
            back_sp.setCursor(Qt.CursorShape.PointingHandCursor)
            back_sp.setStyleSheet(f"background: {THEME['card_bg']}; color: {THEME['text_main']}; font-weight: 700; padding: 8px 16px; border-radius: 8px; border: 1px solid {THEME['border']};")
            back_sp.clicked.connect(lambda: (setattr(self, "sparring_picker_side", None), self.refresh()))
            self.grid.addWidget(back_sp, 0, 0, 1, 3, alignment=Qt.AlignmentFlag.AlignLeft)
            filtered_topics = [
                t for t in TOPICS
                if t.get("section") == "sparring" and t.get("is_sub_sparring") and t.get("side", "white") == sp_side
            ]
            for i, topic in enumerate(filtered_topics):
                card = self.create_topic_card(topic)
                self.grid.addWidget(card, (i // 3) + 1, i % 3)
            return

        filtered_topics = [
            t for t in TOPICS
            if t.get("section", "basics") == self.current_section and not t.get("is_sub_sparring")
        ]
        for i, topic in enumerate(filtered_topics):
            card = self.create_topic_card(topic)
            self.grid.addWidget(card, i // 3, i % 3)

    def create_topic_card(self, topic):
        card = QFrame()
        is_rgb = (THEME["bg"] == "#0b0816")
        if is_rgb:
            border_css = (
                "border-width: 2px; border-style: solid; "
                "border-top-color: #ff0055; border-right-color: #00f5d4; "
                "border-bottom-color: #22c55e; border-left-color: #a855f7;"
            )
            hover_css = (
                "border-width: 2px; border-style: solid; "
                "border-top-color: #00f5d4; border-right-color: #a855f7; "
                "border-bottom-color: #ff0055; border-left-color: #22c55e;"
            )
        else:
            border_css = f"border: 1px solid {THEME['border']};"
            hover_css = f"border: 1px solid {THEME['accent']};"

        card.setStyleSheet(f"""
            QFrame {{
                background: {THEME['card_bg']};
                {border_css}
                border-radius: 16px;
                padding: 20px;
            }}
            QFrame:hover {{
                {hover_css}
                background: {THEME['bg']};
            }}
        """)


        card.setFixedWidth(350)
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.mousePressEvent = lambda e, t=topic: self.on_topic_click(t)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(12)
        layout.setContentsMargins(0, 0, 0, 0)
        
        icon_frame = QLabel()
        icon_frame.setFixedSize(60, 60)
        icon_frame.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_frame.setStyleSheet(f"""
            background: {THEME['accent_light']};
            border: 1px solid {THEME['border']};
            border-radius: 14px;
            padding: 0px;
        """)

        t_id = topic.get("id", "").lower()
        t_title = topic.get("title", "").lower()
        from models import get_app_dir as _gad; base_dir = _gad()
        piece_set = THEME.get("piece_set", "cburnett")
        if piece_set == "unicode":
            piece_set = "cburnett"

        # 1. Единые мини-шахматные диаграммы 3x3 для раздела "Основы" и базовой тактики
        def _draw_mini_diagram(kind):
            size = 60
            pm = QPixmap(size, size)
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            cs = size / 3.0

            for r in range(3):
                for c in range(3):
                    p.fillRect(QRectF(c * cs, r * cs, cs, cs), QColor("#dbeafe" if (r + c) % 2 == 0 else "#93c5fd"))

            def _paste_piece(code_str, col_i, row_i, pad=1.5):
                sp = os.path.join(base_dir, "assets", "pieces", piece_set, f"{code_str}.svg")
                if os.path.isfile(sp):
                    QSvgRenderer(sp).render(p, QRectF(col_i * cs + pad, row_i * cs + pad, cs - pad * 2, cs - pad * 2))

            def _cell_box(col_i, row_i, color_hex):
                p.setPen(QPen(QColor(color_hex), 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRoundedRect(QRectF(col_i * cs + 1.5, row_i * cs + 1.5, cs - 3, cs - 3), 3, 3)

            def _arrow(c1, r1, c2, r2, color_hex):
                x1, y1 = (c1 + 0.5) * cs, (r1 + 0.5) * cs
                x2, y2 = (c2 + 0.5) * cs, (r2 + 0.5) * cs
                c = QColor(color_hex)
                p.setPen(QPen(c, 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(int(x1), int(y1), int(x2), int(y2))
                import math
                ang = math.atan2(y2 - y1, x2 - x1)
                ah = 5.5
                p.setBrush(QBrush(c))
                p.setPen(Qt.PenStyle.NoPen)
                pts = QPolygonF([
                    QPointF(x2, y2),
                    QPointF(x2 - ah * math.cos(ang - 0.5), y2 - ah * math.sin(ang - 0.5)),
                    QPointF(x2 - ah * math.cos(ang + 0.5), y2 - ah * math.sin(ang + 0.5)),
                ])
                p.drawPolygon(pts)

            if kind == "rook":
                _paste_piece("wR", 0, 2)
                _arrow(0, 2, 0, 0, "#16a34a")
                _arrow(0, 2, 2, 2, "#16a34a")
            elif kind == "pawn":
                _paste_piece("wP", 1, 2)
                _arrow(1, 2, 1, 1, "#16a34a")
                _cell_box(2, 1, "#ef4444")
                _arrow(1, 2, 2, 1, "#ef4444")
            elif kind == "knight":
                _paste_piece("wN", 0, 2)
                _cell_box(1, 0, "#16a34a")
                _arrow(0, 2, 1, 0, "#16a34a")
            elif kind == "bishop":
                _paste_piece("wB", 0, 2)
                _arrow(0, 2, 2, 0, "#16a34a")
            elif kind == "queen":
                _paste_piece("wQ", 0, 2)
                _arrow(0, 2, 0, 0, "#16a34a")
                _arrow(0, 2, 2, 0, "#16a34a")
                _arrow(0, 2, 2, 2, "#16a34a")
            elif kind == "king":
                _paste_piece("wK", 1, 1)
                for rr in range(3):
                    for cc in range(3):
                        if (rr, cc) != (1, 1):
                            _cell_box(cc, rr, "#16a34a")
            elif kind == "rules":
                _paste_piece("wP", 0, 2)
                _paste_piece("wN", 2, 2)
                _cell_box(0, 1, "#16a34a")
                _arrow(0, 2, 0, 1, "#16a34a")
                _arrow(2, 2, 1, 0, "#16a34a")
            elif kind == "hanging":
                _cell_box(1, 0, "#ef4444")
                _paste_piece("bQ", 1, 0)
                _paste_piece("wN", 0, 2)
                _arrow(0, 2, 1, 0, "#16a34a")
            elif kind == "square_battle":
                _cell_box(1, 1, "#16a34a")
                _paste_piece("bP", 1, 1)
                _paste_piece("wB", 0, 2)
                _paste_piece("wR", 1, 2)
                _paste_piece("bR", 1, 0)
                _arrow(0, 2, 1, 1, "#16a34a")
                _arrow(1, 2, 1, 1, "#16a34a")
                _arrow(1, 0, 1, 1, "#ef4444")
            elif kind == "defense":
                _cell_box(0, 2, "#ef4444")
                _cell_box(1, 1, "#16a34a")
                _paste_piece("bB", 2, 0)
                _paste_piece("wR", 0, 2)
                _paste_piece("wP", 1, 2)
                _arrow(2, 0, 0, 2, "#ef4444")
                _arrow(1, 2, 1, 1, "#16a34a")
            elif kind == "fork":
                _cell_box(1, 0, "#ef4444")
                _cell_box(2, 1, "#ef4444")
                _paste_piece("bK", 1, 0)
                _paste_piece("bQ", 2, 1)
                _paste_piece("wN", 0, 2)
                _arrow(0, 2, 1, 0, "#16a34a")
                _arrow(0, 2, 2, 1, "#16a34a")
            elif kind == "double":
                _cell_box(0, 0, "#ef4444")
                _cell_box(2, 0, "#ef4444")
                _paste_piece("bK", 2, 0)
                _paste_piece("bR", 0, 0)
                _paste_piece("wQ", 0, 2)
                _arrow(0, 2, 0, 0, "#16a34a")
                _arrow(0, 2, 2, 0, "#16a34a")
            elif kind == "pin":
                _cell_box(0, 1, "#ef4444")
                _paste_piece("bK", 0, 0)
                _paste_piece("bN", 0, 1)
                _paste_piece("wR", 0, 2)
                _arrow(0, 2, 0, 1, "#ef4444")
            elif kind == "mate1":
                _cell_box(1, 0, "#ef4444")
                _paste_piece("bK", 1, 0)
                _paste_piece("wQ", 1, 2)
                _paste_piece("wK", 2, 2)
                _arrow(1, 2, 1, 1, "#16a34a")
            elif kind == "mate2":
                _cell_box(0, 0, "#ef4444")
                _paste_piece("bK", 0, 0)
                _paste_piece("wR", 0, 2)
                _paste_piece("wQ", 2, 2)
                _arrow(2, 2, 2, 0, "#16a34a")
                _arrow(0, 2, 0, 1, "#16a34a")
            elif kind == "stalemate":
                _cell_box(0, 0, "#eab308")
                _paste_piece("bK", 0, 0)
                _paste_piece("wQ", 1, 2)
                _cell_box(1, 0, "#ef4444")
                _cell_box(0, 1, "#ef4444")
                _cell_box(1, 1, "#ef4444")
            elif kind == "skewer":
                _cell_box(1, 1, "#ef4444")
                _cell_box(2, 0, "#ef4444")
                _paste_piece("bK", 1, 1)
                _paste_piece("bR", 2, 0)
                _paste_piece("wB", 0, 2)
                _arrow(0, 2, 2, 0, "#16a34a")
            elif kind == "discovered":
                _cell_box(2, 0, "#ef4444")
                _paste_piece("bQ", 2, 0)
                _paste_piece("wB", 0, 2)
                _paste_piece("wN", 1, 1)
                _arrow(1, 1, 2, 2, "#16a34a")
                _arrow(0, 2, 2, 0, "#ef4444")
            elif kind == "discovered_check":
                _cell_box(1, 0, "#ef4444")
                _paste_piece("bK", 1, 0)
                _paste_piece("wR", 1, 2)
                _paste_piece("wB", 1, 1)
                _arrow(1, 1, 2, 0, "#16a34a")
                _arrow(1, 2, 1, 0, "#ef4444")
            elif kind == "overload":
                _cell_box(1, 1, "#ef4444")
                _paste_piece("bQ", 1, 1)
                _paste_piece("bR", 0, 0)
                _paste_piece("bP", 2, 0)
                _arrow(1, 1, 0, 0, "#ef4444")
                _arrow(1, 1, 2, 0, "#ef4444")
            elif kind == "quiet":
                _cell_box(1, 1, "#16a34a")
                _paste_piece("bK", 0, 0)
                _paste_piece("wQ", 1, 2)
                _arrow(1, 2, 1, 1, "#16a34a")
            elif kind == "trapped":
                _cell_box(0, 0, "#ef4444")
                _paste_piece("bB", 0, 0)
                _paste_piece("wP", 1, 1)
                _paste_piece("wP", 0, 2)
                _arrow(0, 2, 0, 1, "#16a34a")
            elif kind == "interference":
                _cell_box(1, 0, "#16a34a")
                _paste_piece("bR", 0, 0)
                _paste_piece("bQ", 2, 0)
                _paste_piece("wN", 2, 2)
                _arrow(2, 2, 1, 0, "#16a34a")
            elif kind == "destroy_defender":
                _cell_box(1, 1, "#ef4444")
                _paste_piece("bQ", 2, 0)
                _paste_piece("bN", 1, 1)
                _paste_piece("wB", 0, 2)
                _arrow(0, 2, 1, 1, "#16a34a")
            elif kind == "decoy":
                _cell_box(0, 0, "#16a34a")
                _paste_piece("bK", 1, 0)
                _paste_piece("wR", 0, 2)
                _arrow(0, 2, 0, 0, "#16a34a")
            elif kind == "italian":
                # Белый слон бьёт по диагонали на пункт f7 в красной рамке
                _cell_box(2, 0, "#ef4444")
                _paste_piece("bP", 2, 0)
                _paste_piece("wB", 0, 2)
                _arrow(0, 2, 2, 0, "#16a34a")
            elif kind == "italian_black":
                # Чёрный конь бьёт центральную пешку (4... Nxe4!) + пешка d5 в резерве
                _cell_box(2, 2, "#ef4444")
                _paste_piece("wP", 2, 2)
                _paste_piece("bN", 1, 0)
                _paste_piece("bP", 0, 0)
                _arrow(1, 0, 2, 2, "#16a34a")
            elif kind == "evans":
                # Белый слон на c4 и резкий выпад крайней пешки 4. b4!
                _cell_box(0, 1, "#16a34a")
                _paste_piece("wB", 1, 1)
                _paste_piece("wP", 0, 2)
                _arrow(0, 2, 0, 1, "#16a34a")
            elif kind == "kings_gambit":
                # Пешка e4 в центре и таранный удар 2. f4! по пешке e5
                _cell_box(1, 1, "#16a34a")
                _paste_piece("bP", 0, 0)
                _paste_piece("wP", 0, 1)
                _paste_piece("wP", 1, 2)
                _arrow(1, 2, 1, 1, "#16a34a")
                _arrow(1, 1, 0, 0, "#ef4444")
            elif kind == "danish":
                # Два слона-снайпера простреливают диагонали после жертвы пешек
                _paste_piece("wB", 0, 2)
                _paste_piece("wB", 1, 2)
                _arrow(0, 2, 2, 0, "#16a34a")
                _arrow(1, 2, 2, 1, "#16a34a")
            elif kind == "caro_kann":
                # Связка пешек c6 + удар d7-d5 против белой пешки e4
                _cell_box(1, 1, "#16a34a")
                _paste_piece("bP", 0, 1)
                _paste_piece("bP", 1, 0)
                _paste_piece("wP", 2, 2)
                _arrow(1, 0, 1, 1, "#16a34a")
                _arrow(1, 1, 2, 2, "#ef4444")
            elif kind == "sicilian":
                # Фланговая пешка c5 берёт под прицел центральное поле d4 против белой e4
                _cell_box(1, 1, "#16a34a")
                _paste_piece("bP", 0, 0)
                _paste_piece("wP", 2, 2)
                _arrow(0, 0, 1, 1, "#16a34a")
            elif kind == "ruy_lopez":
                # Испанская партия: слон b5 связывает коня c6 с чёрным королём
                _paste_piece("bK", 0, 2)
                _paste_piece("bN", 1, 1)
                _paste_piece("wB", 2, 0)
                _arrow(2, 0, 1, 1, "#16a34a")
                _arrow(1, 1, 0, 2, "#ef4444")
            elif kind == "london":
                # Лондонская система: слон f4 и крепкая пешечная пирамида d4-e3
                _cell_box(0, 1, "#16a34a")
                _paste_piece("wB", 1, 2)
                _paste_piece("wP", 1, 1)
                _paste_piece("wP", 2, 2)
                _arrow(1, 2, 0, 1, "#16a34a")
            elif kind == "french":
                # Французская защита: пешечный клин e6-d5 атакует белую пешку e4
                _cell_box(2, 2, "#ef4444")
                _paste_piece("bP", 0, 2)
                _paste_piece("bP", 1, 1)
                _paste_piece("wP", 2, 2)
                _arrow(1, 1, 2, 2, "#16a34a")
            elif kind == "morra":
                # Гамбит Морра: жертва пешки c3 ради вскрытия линий
                _paste_piece("bP", 1, 1)
                _paste_piece("wP", 2, 0)
                _paste_piece("wN", 2, 1)
                _arrow(2, 0, 1, 1, "#16a34a")
            elif kind == "vienna":
                # Венский гамбит: конь c3 прикрывает удар пешкой f4
                _paste_piece("wN", 2, 0)
                _paste_piece("wP", 1, 2)
                _paste_piece("bP", 0, 1)
                _arrow(1, 2, 0, 1, "#16a34a")
            elif kind == "scotch":
                # Шотландский гамбит: прорыв пешкой d4 при поддержке коня и слона
                _paste_piece("wN", 2, 2)
                _paste_piece("wB", 2, 0)
                _paste_piece("wP", 1, 1)
                _arrow(1, 1, 0, 1, "#16a34a")
            elif kind == "benko":
                # Волжский гамбит: фланговый таран пешками b5-a6
                _paste_piece("bP", 0, 0)
                _paste_piece("bP", 1, 1)
                _paste_piece("wP", 2, 2)
                _arrow(1, 1, 2, 2, "#16a34a")
                _arrow(0, 0, 1, 0, "#16a34a")
            elif kind == "budapest":
                # Будапештский гамбит: конь f6 и пешка e5 атакуют центр
                _paste_piece("bN", 0, 2)
                _paste_piece("bP", 1, 1)
                _paste_piece("wP", 2, 0)
                _arrow(1, 1, 2, 0, "#16a34a")
            elif kind == "albin":
                # Контргамбит Альбина: встречный прорыв чёрной пешки e5
                _paste_piece("bP", 0, 2)
                _paste_piece("wP", 1, 1)
                _paste_piece("wP", 1, 0)
                _arrow(0, 2, 1, 1, "#16a34a")
            elif kind == "sparring_white":
                # Спарринг за белых: атака белого коня и слона
                _paste_piece("wN", 2, 1)
                _paste_piece("wB", 2, 0)
                _paste_piece("bK", 0, 2)
                _arrow(2, 1, 0, 2, "#16a34a")
            elif kind == "sparring_black":
                # Спарринг за чёрных: контратака чёрного коня и слона
                _paste_piece("bN", 0, 1)
                _paste_piece("bB", 0, 2)
                _paste_piece("wK", 2, 0)
                _arrow(0, 1, 2, 0, "#ef4444")
            elif kind == "sparring_streak":
                # Рейтинговая серия: встречная дуэль ферзей в центре
                _cell_box(1, 1, "#f59e0b")
                _paste_piece("wQ", 2, 0)
                _paste_piece("bQ", 0, 2)
                _arrow(2, 0, 1, 1, "#16a34a")
                _arrow(0, 2, 1, 1, "#ef4444")
            elif kind == "sparring_pick":
                # Спарринг выбранного дебюта: точечный прицел по центру
                _cell_box(1, 1, "#16a34a")
                _paste_piece("wB", 2, 0)
                _paste_piece("wN", 2, 2)
                _arrow(2, 0, 1, 1, "#16a34a")
                _arrow(2, 2, 1, 1, "#16a34a")
            elif kind == "middlegame":
                # Основы миттельшпиля: захват открытой вертикали ладьёй
                _cell_box(0, 1, "#16a34a")
                _paste_piece("wR", 2, 1)
                _paste_piece("wP", 2, 0)
                _paste_piece("bP", 0, 2)
                _arrow(2, 1, 0, 1, "#16a34a")

            p.end()
            return pm

        rendered = False
        diag_kind = None
        if "незащищ" in t_title or "hanging" in t_id or "undefended" in t_id:
            diag_kind = "hanging"
        elif "бой за клетку" in t_title or "square" in t_id or "control" in t_id:
            diag_kind = "square_battle"
        elif "уничтож" in t_title or "destroy" in t_id:
            diag_kind = "destroy_defender"
        elif "защит" in t_title and ("фигур" in t_title or "defen" in t_id or "protect" in t_id):
            diag_kind = "defense"
        elif "вилк" in t_title or "fork" in t_id:
            diag_kind = "fork"
        elif "двойн" in t_title or "double" in t_id:
            diag_kind = "double"
        elif "связк" in t_title or "pin" in t_id:
            diag_kind = "pin"
        elif "мат в 1" in t_title or "mate_in_1" in t_id or "mate1" in t_id:
            diag_kind = "mate1"
        elif "мат в 2" in t_title or "mate_in_2" in t_id or "mate2" in t_id:
            diag_kind = "mate2"
        elif "пат" in t_title or "stalemate" in t_id:
            diag_kind = "stalemate"
        elif "рентген" in t_title or "сквозн" in t_title or "skewer" in t_id:
            diag_kind = "skewer"
        elif "открытый шах" in t_title or "discovered_check" in t_id:
            diag_kind = "discovered_check"
        elif "открытое нападение" in t_title or "discovered" in t_id:
            diag_kind = "discovered"
        elif "перегруз" in t_title or "overload" in t_id:
            diag_kind = "overload"
        elif "тихий" in t_title or "quiet" in t_id:
            diag_kind = "quiet"
        elif "ловл" in t_title or "trapped" in t_id:
            diag_kind = "trapped"
        elif "перекрыт" in t_title or "interference" in t_id:
            diag_kind = "interference"
        elif "завлечен" in t_title or "отвлечен" in t_title or "decoy" in t_id or "deflection" in t_id:
            diag_kind = "decoy"
        elif "эванс" in t_title or "evans" in t_id:
            diag_kind = "evans"
        elif "королевский гамбит" in t_title or "kings_gambit" in t_id:
            diag_kind = "kings_gambit"
        elif "северный" in t_title or "danish" in t_id:
            diag_kind = "danish"
        elif "каро" in t_title or "caro" in t_id:
            diag_kind = "caro_kann"
        elif "сицилиан" in t_title or "sicilian" in t_id:
            diag_kind = "sicilian"
        elif "испанск" in t_title or "ruy" in t_id:
            diag_kind = "ruy_lopez"
        elif "лондон" in t_title or "london" in t_id:
            diag_kind = "london"
        elif "француз" in t_title or "french" in t_id:
            diag_kind = "french"
        elif "морра" in t_title or "morra" in t_id:
            diag_kind = "morra"
        elif "венск" in t_title or "vienna" in t_id:
            diag_kind = "vienna"
        elif "шотланд" in t_title or "scotch" in t_id:
            diag_kind = "scotch"
        elif "волжск" in t_title or "benko" in t_id:
            diag_kind = "benko"
        elif "будапешт" in t_title or "budapest" in t_id:
            diag_kind = "budapest"
        elif "альбин" in t_title or "albin" in t_id:
            diag_kind = "albin"
        elif "sparring_random_white" in t_id:
            diag_kind = "sparring_white"
        elif "sparring_random_black" in t_id:
            diag_kind = "sparring_black"
        elif "sparring_rating_streak" in t_id or "серия" in t_title:
            diag_kind = "sparring_streak"
        elif "sparring_choose_opening" in t_id or "выбранного дебюта" in t_title:
            diag_kind = "sparring_pick"
        elif "миттельшпил" in t_title or "middlegame" in t_id:
            diag_kind = "middlegame"
        elif "итальян" in t_title and ("чёрн" in t_title or "black" in t_id):
            diag_kind = "italian_black"
        elif "итальян" in t_title or "italian" in t_id:
            diag_kind = "italian"
        elif "ладья" in t_title or "rook" in t_id:
            diag_kind = "rook"
        elif "пешк" in t_title or "pawn" in t_id:
            diag_kind = "pawn"
        elif "конь" in t_title or "knight" in t_id:
            diag_kind = "knight"
        elif "слон" in t_title or "bishop" in t_id:
            diag_kind = "bishop"
        elif "ферз" in t_title or "queen" in t_id:
            diag_kind = "queen"
        elif "корол" in t_title or "king" in t_id:
            diag_kind = "king"
        elif "правил" in t_title or "rules" in t_id or "principle" in t_id:
            diag_kind = "rules"

        if diag_kind:
            icon_frame.setPixmap(_draw_mini_diagram(diag_kind))
            rendered = True
        else:
            piece_code = None
            if "вилка" in t_title or "fork" in t_id:
                piece_code = "wN"
            elif "квадрат" in t_title:
                piece_code = "wP"
            elif "ладейн" in t_title:
                piece_code = "wR"
            elif "оппозиц" in t_title:
                piece_code = "wK"
            elif "caro" in t_id or "sicilian" in t_id or "black" in t_id:
                piece_code = "bN"
            elif "italian" in t_id:
                piece_code = "wB"

            if piece_code:
                svg_path = os.path.join(base_dir, "assets", "pieces", piece_set, f"{piece_code}.svg")
                if os.path.isfile(svg_path):
                    renderer = QSvgRenderer(svg_path)
                    pm = QPixmap(44, 44)
                    pm.fill(Qt.GlobalColor.transparent)
                    p = QPainter(pm)
                    renderer.render(p)
                    p.end()
                    icon_frame.setPixmap(pm)
                    rendered = True

        # 2. Чёткие векторные SVG-иконки для остальных разделов (тактика, правила, гамбиты, эндшпиль)
        if not rendered:
            accent_hex = THEME.get("accent", "#3b82f6")
            if "gambit" in t_id or "гамбит" in t_title or "атак" in t_title:
                svg_xml = f'<svg viewBox="0 0 24 24" fill="none" stroke="{accent_hex}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>'
            elif "pin" in t_id or "связк" in t_title or "skewer" in t_id:
                svg_xml = f'<svg viewBox="0 0 24 24" fill="none" stroke="{accent_hex}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><line x1="12" y1="2" x2="12" y2="5"/><line x1="12" y1="19" x2="12" y2="22"/></svg>'
            elif "mate" in t_id or "мат" in t_title:
                svg_xml = f'<svg viewBox="0 0 24 24" fill="none" stroke="{accent_hex}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4l3 12h14l3-12-6 7-4-7-4 7-6-7zm3 16h14"/></svg>'
            elif "rules" in t_id or "правил" in t_title or "principle" in t_id:
                svg_xml = f'<svg viewBox="0 0 24 24" fill="none" stroke="{accent_hex}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>'
            else:
                svg_xml = f'<svg viewBox="0 0 24 24" fill="none" stroke="{accent_hex}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>'

            renderer = QSvgRenderer(svg_xml.encode("utf-8"))
            pm = QPixmap(34, 34)
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            renderer.render(p)
            p.end()
            icon_frame.setPixmap(pm)

        name = QPushButton(topic["title"])
        name.setFlat(True)
        name.setEnabled(False)
        name.setStyleSheet(f"""
            QPushButton {{
                font-size: 16px; 
                font-weight: bold; 
                color: {THEME['text_main']}; 
                text-align: left; 
                background: transparent; 
                border: none; 
                padding: 0;
            }}
        """)
        
        count_text = "Бесконечный спарринг" if topic.get("section") == "sparring" else f"{len(topic['tasks'])} задач"
        count = QPushButton(count_text)
        count.setFlat(True)
        count.setEnabled(False)
        count.setStyleSheet(f"""
            QPushButton {{
                font-size: 13px; 
                color: {THEME['text_muted']}; 
                text-align: left; 
                background: transparent; 
                border: none; 
                padding: 0;
            }}
        """)
        
        percent = self.progress_mgr.get_progress_percent(topic)
        progress_layout = QHBoxLayout()
        progress_layout.setSpacing(8)
        
        progress_bg = QFrame()
        progress_bg.setFixedHeight(6)
        progress_bg.setStyleSheet(f"background: {THEME['border']}; border-radius: 3px;")
        progress_fill = QFrame(progress_bg)
        progress_fill.setFixedHeight(6)
        progress_fill.setStyleSheet(f"background: {THEME['accent']}; border-radius: 3px;")
        progress_fill.setFixedWidth(int(280 * percent / 100))
        
        percent_btn = QPushButton(f"{percent}%")
        percent_btn.setFlat(True)
        percent_btn.setEnabled(False)
        percent_btn.setStyleSheet(f"""
            QPushButton {{
                font-size: 12px; 
                font-weight: bold; 
                color: {THEME['accent']}; 
                background: transparent; 
                border: none; 
                padding: 0;
            }}
        """)
        
        progress_layout.addWidget(progress_bg, 1)
        progress_layout.addWidget(percent_btn)
        
        btn = QPushButton("Перейти →")
        btn.setStyleSheet(f"""
            QPushButton {{ 
                background: transparent; border: none; 
                color: {THEME['text_main']}; font-size: 14px; font-weight: 500;
                text-align: left; padding: 0;
            }} 
            QPushButton:hover {{ color: {THEME['accent']}; }}
        """)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(lambda: self.on_topic_click(topic))
        
        layout.addWidget(icon_frame, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addSpacing(8)
        layout.addWidget(name)
        layout.addWidget(count)
        layout.addSpacing(12)
        layout.addLayout(progress_layout)
        layout.addSpacing(8)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignLeft)
        
        return card


class TopicScreen(QWidget):
    def __init__(self, progress_mgr, on_task_click, on_back, parent=None):
        super().__init__(parent)
        self.progress_mgr = progress_mgr
        self.on_task_click = on_task_click
        self.on_back = on_back
        self.current_topic = None
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 24, 24, 24)
        self.layout.setSpacing(16)
        self.setup_ui()

    def setup_ui(self):
        back_btn = QPushButton("← Назад к фигурам")
        back_btn.setStyleSheet(f"background: transparent; border: none; color: {THEME['text_muted']}; font-size: 14px;")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.clicked.connect(self.on_back)
        self.layout.addWidget(back_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        
        self.topic_header = QLabel()
        self.topic_header.setStyleSheet(f"font-size: 24px; font-weight: bold; color: {THEME['text_main']};")
        self.layout.addWidget(self.topic_header)
        
        self.topic_subtitle = QLabel()
        self.topic_subtitle.setStyleSheet(f"font-size: 14px; color: {THEME['text_muted']};")
        self.layout.addWidget(self.topic_subtitle)
        
        self.layout.addSpacing(10)
        
        self.task_list_container = QWidget()
        self.task_list_layout = QVBoxLayout(self.task_list_container)
        self.task_list_layout.setSpacing(12)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.setWidget(self.task_list_container)
        self.layout.addWidget(scroll)

    def load_topic(self, topic):
        self.current_topic = topic
        is_rgb = (self.progress_mgr.get_settings().get("ui_theme") == "neon")
        self.topic_header.setText(topic["title"])
        self.topic_subtitle.setText(topic["description"])

        # Очищаем старый список
        while self.task_list_layout.count():
            item = self.task_list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        grid_widget = QWidget()
        grid = QGridLayout(grid_widget)
        grid.setSpacing(16)
        grid.setContentsMargins(0, 0, 0, 0)
        for col in range(5):
            grid.setColumnStretch(col, 1)

        icon_map = {"P": "♙", "R": "♖", "N": "♘", "B": "♗", "Q": "♕", "K": "♔"}

        for idx, task in enumerate(topic["tasks"]):
            is_solved = self.progress_mgr.is_solved(topic["id"], task["id"])

            row = QFrame()
            row.setObjectName("taskCard")
            row.setStyleSheet(f"QFrame#taskCard {{ {get_card_style(radius=14)} }}")

            row.setMinimumWidth(240)
            row.setFixedHeight(170)
            row.setCursor(Qt.CursorShape.PointingHandCursor)
            row.mousePressEvent = lambda e, t=task: self.on_task_click(t)

            row_layout = QVBoxLayout(row)
            row_layout.setSpacing(8)
            row_layout.setContentsMargins(14, 14, 14, 14)

            top_layout = QHBoxLayout()
            top_layout.setSpacing(10)

            icon_text = "📖" if task["id"] in ("rule_setup", "rule_values") else icon_map.get(task.get("piece", ""), topic["icon"])
            mini_board = QLabel(icon_text)
            mini_board.setStyleSheet(f"""
                font-size: 20px;
                background: {THEME['board_light']};
                border: 1px solid {THEME['border']};
                border-radius: 8px;
            """)
            mini_board.setFixedSize(40, 40)
            mini_board.setAlignment(Qt.AlignmentFlag.AlignCenter)

            info_layout = QVBoxLayout()
            info_layout.setSpacing(2)

            if is_solved:
                badge = QLabel("✓ Решена")
                badge.setStyleSheet(f"""
                    background: {THEME['success_bg']};
                    color: {THEME['success']};
                    border: 1px solid {THEME['success']};
                    border-radius: 6px;
                    padding: 1px 6px;
                    font-size: 10px;
                    font-weight: bold;
                """)
                badge.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
                info_layout.addWidget(badge)

            task_name = QLabel(task["title"])
            task_name.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {THEME['text_main']};")
            task_name.setWordWrap(True)
            info_layout.addWidget(task_name)

            top_layout.addWidget(mini_board)
            top_layout.addLayout(info_layout, 1)

            raw_desc = task["rule_text"].split('\n')[0] if "rule_text" in task else f"Минимум ходов: {task['par']}"
            short_desc = raw_desc[:48] + "..." if len(raw_desc) > 48 else raw_desc

            desc_label = QLabel(short_desc)
            desc_label.setStyleSheet(f"font-size: 12px; color: {THEME['text_muted']};")
            desc_label.setWordWrap(True)

            action_label = QLabel("Открыть задачу →")
            action_label.setStyleSheet(f"font-size: 12px; font-weight: bold; color: {THEME['accent']};")

            row_layout.addLayout(top_layout)
            row_layout.addWidget(desc_label)
            row_layout.addStretch()
            row_layout.addWidget(action_label)

            grid.addWidget(row, idx // 5, idx % 5)

        grid.setRowStretch(grid.rowCount(), 1)
        self.task_list_layout.addWidget(grid_widget)





class BoardScreen(QWidget):
    def __init__(self, progress_mgr, on_back, on_next, parent=None):
        super().__init__(parent)
        self.progress_mgr = progress_mgr
        self.on_back = on_back
        self.on_next = on_next
        self.current_topic = None
        self.current_task = None
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 24, 24, 24)
        self.setup_ui()

        
    def setup_ui(self):
            # 1. Кнопка "Назад"
            self.back_btn = QPushButton("← Назад к задачам")
            self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.back_btn.clicked.connect(self.on_back)
            self.layout.addWidget(self.back_btn, alignment=Qt.AlignmentFlag.AlignLeft)

            # 2. Создаем доску
            self.board_widget = ChessBoardWidget(
                on_win_callback=self.handle_win,
                on_lose_callback=self.handle_lose,
                on_move_made=self.handle_move_made
            )

            # 3. Правая панель (широкая и высокая)
            self.right_panel = QFrame()
            self.right_panel.setObjectName("boardRightPanel")
            self.right_panel.setFixedWidth(480)
            self.right_panel.setFixedHeight(900)

            # 3.1. Внутренний контент панели
            right_content = QWidget()
            right_content.setStyleSheet("background: transparent;")
            right_content_layout = QVBoxLayout(right_content)
            right_content_layout.setSpacing(12)
            right_content_layout.setContentsMargins(20, 20, 20, 20)

            # --- Заголовок ---
            header_layout = QHBoxLayout()
            self.task_icon = QLabel("♖")
            self.task_title_label = QLabel("Задача 1")
            self.task_title_label.setWordWrap(True)
            header_layout.addWidget(self.task_icon, alignment=Qt.AlignmentFlag.AlignTop)
            header_layout.addWidget(self.task_title_label, 1)
            right_content_layout.addLayout(header_layout)

            self.task_goal_label = QLabel("Соберите все звёздочки.")
            right_content_layout.addWidget(self.task_goal_label)

            # --- Облачко с правилами ---
            self.rule_scroll = QScrollArea()
            self.rule_scroll.setWidgetResizable(True)
            self.rule_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.rule_scroll.setFixedHeight(230)
            self.rule_scroll.hide()

            self.rule_label = QLabel()
            self.rule_label.setWordWrap(True)
            self.rule_label.setMaximumWidth(410)
            self.rule_label.setAlignment(Qt.AlignmentFlag.AlignTop)
            self.rule_scroll.setWidget(self.rule_label)
            self.rule_scroll.setFixedHeight(190)
            self.rule_scroll.setStyleSheet(f"""
                QScrollArea {{
                    background: {THEME['bg']};
                    border: 1px solid {THEME['border']};
                    border-left: 3px solid {THEME['accent']};
                    border-radius: 10px;
                }}
                QScrollArea > QWidget > QWidget {{
                    background: transparent;
                }}
            """)
            self.rule_label.setStyleSheet(f"""
                QLabel {{
                    background: transparent;
                    color: {THEME['text_main']};
                    font-size: 14px;
                    line-height: 1.45;
                    padding: 12px 14px;
                    border: none;
                }}
            """)
            self.rule_scroll.setFixedHeight(190)
            self.rule_scroll.setStyleSheet(f"""
                QScrollArea {{
                    background: {THEME['bg']};
                    border: 1px solid {THEME['border']};
                    border-left: 3px solid {THEME['accent']};
                    border-radius: 10px;
                }}
                QScrollArea > QWidget > QWidget {{
                    background: transparent;
                }}
            """)
            self.rule_label.setStyleSheet(f"""
                QLabel {{
                    background: transparent;
                    color: {THEME['text_main']};
                    font-size: 14px;
                    line-height: 1.45;
                    padding: 12px 14px;
                    border: none;
                }}
            """)
            right_content_layout.addWidget(self.rule_scroll)

            # --- Счётчики ---
            self.par_label = QLabel("Минимум ходов: 2")
            self.stars_left_label = QLabel("Осталось звёзд: 2")
            self.moves_left_label = QLabel("Осталось ходов: 3")

            right_content_layout.addWidget(self.par_label)
            right_content_layout.addWidget(self.stars_left_label)
            right_content_layout.addWidget(self.moves_left_label)

            # --- Компактные векторные стрелки навигации (без текста) ---
            nav_row = QHBoxLayout()
            nav_row.setSpacing(12)
            nav_row.addStretch()

            def _make_nav_svg(direction):
                c = THEME.get("text_main", "#f3f4f6")
                pts = "15 18 9 12 15 6" if direction == "left" else "9 18 15 12 9 6"
                xml = f'<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="{pts}"/></svg>'
                pm = QPixmap(20, 20)
                pm.fill(Qt.GlobalColor.transparent)
                p = QPainter(pm)
                QSvgRenderer(xml.encode("utf-8")).render(p)
                p.end()
                return QIcon(pm)

            arrow_btn_css = f"""
                QPushButton {{
                    background: {THEME['card_bg']};
                    border: 1px solid {THEME['border']};
                    border-radius: 10px;
                    padding: 0px;
                }}
                QPushButton:hover {{
                    border: 1px solid {THEME['accent']};
                    background: {THEME['bg']};
                }}
            """

            self.prev_move_btn = QPushButton()
            self.prev_move_btn.setFixedSize(48, 38)
            self.prev_move_btn.setIcon(_make_nav_svg("left"))
            self.prev_move_btn.setIconSize(QSize(20, 20))
            self.prev_move_btn.setToolTip("Предыдущий ход (←)")
            self.prev_move_btn.setStyleSheet(arrow_btn_css)
            self.prev_move_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.prev_move_btn.clicked.connect(self.board_widget.step_back)

            self.next_move_btn = QPushButton()
            self.next_move_btn.setFixedSize(48, 38)
            self.next_move_btn.setIcon(_make_nav_svg("right"))
            self.next_move_btn.setIconSize(QSize(20, 20))
            self.next_move_btn.setToolTip("Следующий ход (→)")
            self.next_move_btn.setStyleSheet(arrow_btn_css)
            self.next_move_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.next_move_btn.clicked.connect(self.board_widget.step_forward)

            nav_row.addWidget(self.prev_move_btn)
            nav_row.addWidget(self.next_move_btn)
            nav_row.addStretch()
            right_content_layout.addLayout(nav_row)

            # --- Кнопки "Подсказка" и "Сбросить" ---
            action_row = QHBoxLayout()
            action_row.setSpacing(10)
            self.hint_btn = QPushButton("💡 Подсказка")
            self.hint_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.hint_btn.clicked.connect(self.board_widget.request_hint)

            self.reset_btn = QPushButton("Сбросить")
            self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.reset_btn.clicked.connect(self.reset_task)

            action_row.addWidget(self.hint_btn, 1)
            action_row.addWidget(self.reset_btn, 1)
            right_content_layout.addLayout(action_row)

            right_content_layout.addStretch()

            # --- Победа / Поражение ---
            self.win_label = QLabel("✅ Задача пройдена!")
            self.win_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.win_label.hide()

            self.lose_label = QLabel("❌ Ходы закончились!\nПопробуйте снова.")
            self.lose_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.lose_label.hide()

            self.next_btn = QPushButton("Продолжить →")
            self.next_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.next_btn.hide()
            self.next_btn.clicked.connect(self.on_next)

            self.bot_play_btn = QPushButton("Доиграть партию с ботом 🤖")
            self.bot_play_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.bot_play_btn.hide()
            self.bot_play_btn.clicked.connect(self.start_bot_freeplay)

            right_content_layout.addWidget(self.win_label)
            right_content_layout.addWidget(self.lose_label)
            right_content_layout.addWidget(self.next_btn)
            right_content_layout.addWidget(self.bot_play_btn)

            # 3.2. Оборачиваем контент в QScrollArea
            right_scroll = QScrollArea()
            right_scroll.setWidgetResizable(True)
            right_scroll.setWidget(right_content)
            right_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

            right_panel_layout = QVBoxLayout(self.right_panel)
            right_panel_layout.setContentsMargins(0, 0, 0, 0)
            right_panel_layout.addWidget(right_scroll)

            # 4. Контейнер для доски
            board_container = QWidget()
            board_container.setStyleSheet("background: transparent;")
            board_container.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            board_container_layout = QVBoxLayout(board_container)
            board_container_layout.setContentsMargins(0, 0, 0, 0)
            board_container_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
            board_container_layout.addWidget(self.board_widget)

            # 5. Горизонтальный слой
            board_layout = QHBoxLayout()
            board_layout.setSpacing(24)
            board_layout.addWidget(board_container, 1)
            board_layout.addWidget(self.right_panel, 0, alignment=Qt.AlignmentFlag.AlignTop)
            self.layout.addLayout(board_layout)

            self.refresh_theme()
            
    def refresh_theme(self):
            self.setStyleSheet("background: transparent;" if THEME.get("bg") == "#0d1a14" else f"background-color: {THEME['bg']};")
            self.back_btn.setStyleSheet(f"background: transparent; border: none; color: {THEME['text_muted']}; font-size: 14px;")
            self.right_panel.setStyleSheet(f"QFrame#boardRightPanel {{ {get_card_style(radius=12)} }}")

            self.task_icon.setStyleSheet(f"font-size: 24px; color: {THEME['text_main']}; background: transparent; border: none;")
            self.task_title_label.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {THEME['text_main']}; background: transparent; border: none;")
            self.task_goal_label.setStyleSheet(f"font-size: 14px; color: {THEME['text_muted']}; background: transparent; border: none;")

            self.rule_scroll.setStyleSheet(f"""
                QScrollArea {{
                    background: {THEME['bg']};
                    border: 1px solid {THEME['border']};
                    border-left: 3px solid {THEME['accent']};
                    border-radius: 10px;
                }}
                QScrollArea > QWidget > QWidget {{
                    background: transparent;
                }}
                QScrollBar:vertical {{
                    border: none;
                    background: transparent;
                    width: 6px;
                    margin: 4px 2px 4px 0px;
                }}
                QScrollBar::handle:vertical {{
                    background: {THEME['accent']};
                    min-height: 20px;
                    border-radius: 3px;
                }}
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
                    height: 0px;
                }}
                QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
                    background: none;
                }}
            """)
            self.rule_label.setStyleSheet(f"""
                background: transparent;
                border: none;
                padding: 12px 16px;
                font-size: 13px;
                color: {THEME['text_main']};
                line-height: 1.6;
            """)

            self.par_label.setStyleSheet(f"font-size: 14px; color: {THEME['text_main']}; background: transparent; border: none;")
            self.stars_left_label.setStyleSheet("font-size: 14px; font-weight: bold; color: #f59e0b; background: transparent; border: none;")
            self.moves_left_label.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {THEME['accent']}; background: transparent; border: none;")

            self.reset_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    border: 1px solid {THEME['border']};
                    border-radius: 6px;
                    padding: 8px 16px;
                    color: {THEME['text_main']};
                    font-weight: bold;
                }}
                QPushButton:hover {{ border-color: {THEME['accent']}; color: {THEME['accent']}; }}
            """)
            self.hint_btn.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    border: 1px solid {THEME['border']};
                    border-radius: 6px;
                    padding: 8px 16px;
                    color: {THEME['text_main']};
                    font-weight: bold;
                }}
                QPushButton:hover {{ border-color: {THEME['accent']}; color: {THEME['accent']}; }}
            """)

            self.win_label.setStyleSheet(
                f"QLabel {{ background: {THEME['accent_light']}; color: {THEME['text_main']}; "
                f"border: 1px solid {THEME['accent']}; border-left: 5px solid {THEME['accent']}; "
                "border-radius: 12px; padding: 14px 16px; font-size: 15px; font-weight: 800; line-height: 1.45; }"
            )
            self.lose_label.setStyleSheet(f"background: {THEME['error_bg']}; color: {THEME['error']}; border: 1px solid {THEME['error']}; border-radius: 8px; padding: 16px; font-size: 14px; font-weight: bold;")
            self.next_btn.setStyleSheet(f"QPushButton {{ background: {THEME['accent']}; color: white; border: none; border-radius: 6px; padding: 10px 16px; font-weight: bold; }} QPushButton:hover {{ background: {THEME['accent_hover']}; }}")            


    def load_task(self, topic, task):
         
        
        end_badge=task.get("end_badge")
        self.refresh_theme()
        self.current_topic = topic
        self.current_task = task
        self.task_title_label.setText(task["title"])
        
        
        piece_type = task.get("piece", "R")
        icon_map = {"R": "♖", "P": "♙", "N": "♘", "B": "♗", "Q": "♕", "K": "♔"}
        self.task_icon.setText(icon_map.get(piece_type, "♖"))
        player_color = task.get("player_color", "white")
        if player_color == "black":
            self.task_icon.setStyleSheet("font-size: 24px; color: #111827;")
        else:
            self.task_icon.setStyleSheet(f"font-size: 24px; color: {THEME['text_main']};")
        
        stars = task.get("stars", [])
        if len(stars) > 0:
            self.task_goal_label.setText("Соберите все звёздочки.")
        else:
            self.task_goal_label.setText("Найдите лучший ход.")
        
        # Проверяем, есть ли текст правил
        rule_text = task.get("rule_text", "")
        if rule_text:
            self.rule_label.setText(rule_text)
            self.rule_scroll.show()
        else:
            self.rule_scroll.hide()
        
        # Если это чистая теория (setup без звёзд), скрываем счётчики
        if "setup" in task and not task["stars"]:
            self.par_label.hide()
            self.stars_left_label.hide()
            self.moves_left_label.hide()
            self.reset_btn.hide()
            self.task_goal_label.hide()
            self.win_label.hide()
            self.lose_label.hide()
            self.next_btn.show()
        else:
            # Обычная задача (или задача с правилами и звёздами)
            self.par_label.show()
            if len(stars) > 0:
                self.stars_left_label.show()
            else:
                self.stars_left_label.hide()
            self.moves_left_label.show()
            self.reset_btn.show()
            self.task_goal_label.show()
            self.win_label.hide()
            self.lose_label.hide()
            self.next_btn.hide()
            
            self.par_label.setText(f"Минимум ходов: {task['par']}")
            self.update_moves_label(task["max_moves"])
            self.update_stars_label(len(task["stars"]))
        if topic.get("section") == "sparring":
            self.board_widget.bot_freeplay_mode = True
            self.board_widget.max_moves = 999
            self.board_widget.show_coach_arrow = False
            self.board_widget._memory_round_pending = False
            self.par_label.hide()
            self.moves_left_label.hide()
            self.stars_left_label.hide()
            self.next_btn.setText("Следующий спарринг →")
            self.next_btn.hide()
            if hasattr(self, "bot_play_btn"):
                self.bot_play_btn.hide()
            self.rule_label.setText(
                f"⚔️ {topic.get('title', 'Дебютный спарринг')}\n\n"
                "Свободная боевая партия против тренера! Ходите любыми своими фигурами по правилам шахмат."
            )
        
        # Передаём в доску
        self.board_widget.set_task(
            start=task.get("start", (7, 4)),
            stars=task.get("stars", []),
            max_moves=task.get("max_moves", 0),
            piece_type=piece_type,
            extra_pieces=task.get("extra_pieces", []),
            enemies=task.get("enemies", []),
            en_passant=task.get("en_passant", False),
            setup=task.get("setup", None),
            script=task.get("script"),
            end_badge=task.get("end_badge"),
            player_color=task.get("player_color", "white"),
            flipped=task.get("player_color", "white") == "black"
        )


    def update_moves_label(self, moves_left):
        self.moves_left_label.setText(f"Осталось ходов: {moves_left}")

    def update_stars_label(self, stars_left):
        self.stars_left_label.setText(f"Осталось звёзд: {stars_left}")

    def handle_move_made(self, moves_made):
        left = self.current_task["max_moves"] - moves_made
        self.update_moves_label(left)
        stars_left = len(self.current_task["stars"]) - len(self.board_widget.collected)
        self.update_stars_label(stars_left)
        
        if len(self.board_widget.stars) > 0:
            rem_stars = len(self.board_widget.stars) - len(self.board_widget.collected)
            self.stars_left_label.setText(f"Осталось звёзд: {rem_stars}")

    def handle_win(self, moves):
        par = self.current_task["par"]
        win_css = (
            f"QLabel {{ background: {THEME['accent_light']}; color: {THEME['text_main']}; "
            f"border: 1px solid {THEME['accent']}; border-left: 5px solid {THEME['accent']}; "
            "border-radius: 12px; padding: 14px 16px; font-size: 15px; font-weight: 800; line-height: 1.45; }"
        )
        if moves <= par:
            self.win_label.setText(f"Идеально! Задача пройдена!\nТочность: {moves} из {par} ходов")
        else:
            self.win_label.setText(f"Задача пройдена!\nВыполнено за {moves} ходов (минимум: {par})")
        self.win_label.setStyleSheet(win_css)
        self.win_label.show()
        self.next_btn.show()
        self.update_moves_label(0)
        self.update_stars_label(0)
        if self.current_topic and self.current_task:
            self.progress_mgr.mark_solved(self.current_topic["id"], self.current_task["id"])
            if self.current_topic.get("section") == "sparring":
                streak = getattr(self, "_sparring_streak", 0) + 1
                self._sparring_streak = streak
                op_name = self.current_task.get("sparring_opening_name", "Дебютная ветка")
                self.win_label.setText(f"🎯 Дебют пройден! (Серия: {streak})\nВариант: {op_name}")
                self.next_btn.setText("Следующий спарринг →")
                if hasattr(self, "bot_play_btn"):
                    self.bot_play_btn.setStyleSheet(f"QPushButton {{ background: {THEME['card_bg']}; color: {THEME['text_main']}; border: 2px solid {THEME['accent']}; border-radius: 6px; padding: 10px 16px; font-weight: bold; }} QPushButton:hover {{ background: {THEME['accent_light']}; }}")
                    self.bot_play_btn.show()

    def show_sparring_branch_choice(self, op_name=""):
        self.board_widget.is_finished = True
        self.win_label.setText(f"🎯 Ветка дебюта пройдена!\n{op_name}")
        self.win_label.show()
        self.next_btn.setText("Следующий спарринг →")
        self.next_btn.show()
        if hasattr(self, "bot_play_btn"):
            self.bot_play_btn.setStyleSheet(f"QPushButton {{ background: {THEME['card_bg']}; color: {THEME['text_main']}; border: 2px solid {THEME['accent']}; border-radius: 6px; padding: 10px 16px; font-weight: bold; }} QPushButton:hover {{ background: {THEME['accent_light']}; }}")
            self.bot_play_btn.show()

    def start_bot_freeplay(self):
        if hasattr(self, "bot_play_btn"):
            self.bot_play_btn.hide()
        self.next_btn.hide()
        self.win_label.hide()
        self.lose_label.hide()
        self.board_widget.is_finished = False
        self.board_widget.is_lost = False
        self.board_widget.bot_freeplay_mode = True
        self.board_widget._sparring_bot_phase = True
        self.rule_label.setText("🤖 Режим доигрывания с ботом!\n\nДебют завершён — доведите полученную позицию до победы!")
        self.board_widget.update()

    def handle_lose(self):
        if self.current_topic and self.current_topic.get("section") == "sparring" and self.current_task:
            self._sparring_streak = 0
            op_name = self.current_task.get("sparring_opening_name", "")
            self.lose_label.setText(f"Ошибка в дебюте! Серия сброшена.\nРазыгрывался: {op_name}")
            self.next_btn.setText("Следующий спарринг →")
            self.next_btn.hide()
        self.lose_label.show()
        self.update_moves_label(0)

    def reset_task(self):
        if self.current_task:
            self.load_task(self.current_topic, self.current_task)
            
class SettingsScreen(QWidget):
    def __init__(self, progress_mgr, on_back, on_theme_changed, parent=None):
        super().__init__(parent)
        self.progress_mgr = progress_mgr
        self.on_back = on_back
        self.on_theme_changed = on_theme_changed

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(24, 10, 24, 12)
        self.layout.setSpacing(8)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignTop)

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _make_icon_title(self, icon_name: str, text: str, font_size: int = 15, icon_size: int = 17):
        box = QWidget()
        box.setStyleSheet("background: transparent; border: none;")
        lay = QHBoxLayout(box)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        ico = QLabel()
        ico.setStyleSheet("background: transparent; border: none;")
        ico.setPixmap(get_svg_icon(icon_name, THEME["accent"], icon_size).pixmap(icon_size, icon_size))

        lbl = QLabel(text)
        lbl.setStyleSheet(f"font-size: {font_size}px; font-weight: bold; color: {THEME['text_main']}; background: transparent; border: none;")

        lay.addWidget(ico)
        lay.addWidget(lbl)
        lay.addStretch()
        return box

    def refresh(self):
        self._clear_layout(self.layout)
        self.setStyleSheet("background: transparent;" if THEME.get("bg") == "#0d1a14" else f"background-color: {THEME['bg']};")

        settings = self.progress_mgr.get_settings()
        cur_ui = settings.get("ui_theme", "light")
        cur_board = settings.get("board_theme", "blue")
        cur_board_svg = settings.get("board_svg", "")
        cur_pieces = settings.get("piece_set", "unicode")

        # Шапка настроек в одну компактную строку
        top_bar = QHBoxLayout()
        top_bar.addWidget(self._make_icon_title("settings", "Настройки оформления", font_size=20, icon_size=22))
        top_bar.addStretch()

        back_btn = QPushButton("← Назад в каталог")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {THEME['text_muted']};
                font-size: 14px;
                font-weight: 600;
                border: none;
            }}
            QPushButton:hover {{ color: {THEME['accent']}; }}
        """)
        back_btn.clicked.connect(self.on_back)
        top_bar.addWidget(back_btn)
        self.layout.addLayout(top_bar)

        # 0. Готовые стили
        preset_card = self._make_section_card("sparkles", "Готовые стили (меняют весь дизайн сразу)")
        preset_row = QHBoxLayout()
        preset_row.setSpacing(12)

        for p_key, p_info in THEME_PRESETS.items():
            is_match = (
                cur_ui == p_info["ui_theme"]
                and cur_board_svg == p_info["board_svg"]
                and (cur_board_svg or cur_board == p_info["board_theme"])
                and cur_pieces == p_info["piece_set"]
            )
            p_btn = QFrame()
            p_btn.setFixedWidth(210)
            p_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            p_btn.setStyleSheet(f"""
                QFrame {{
                    background-color: {THEME['accent_light'] if is_match else THEME['bg']};
                    border: 2px solid {p_info['accent'] if is_match else THEME['border']};
                    border-radius: 12px;
                    padding: 8px;
                }}
                QFrame:hover {{
                    border-color: {p_info['accent']};
                }}
            """)
            p_btn.mousePressEvent = lambda e, pr=p_info: self.apply_preset(pr)

            p_lay = QVBoxLayout(p_btn)
            p_lay.setContentsMargins(2, 2, 2, 2)
            p_lay.setSpacing(4)

            title_row = QHBoxLayout()
            title_row.setContentsMargins(0, 0, 0, 0)
            title_row.setSpacing(6)
            if is_match:
                chk = QLabel()
                chk.setStyleSheet("border: none; background: transparent;")
                chk.setPixmap(get_svg_icon("check", p_info["accent"], 13).pixmap(13, 13))
                title_row.addWidget(chk)

            p_title = QLabel(p_info["name"])
            p_title.setStyleSheet(f"font-size: 13px; font-weight: bold; color: {p_info['accent']}; border: none; background: transparent;")
            title_row.addWidget(p_title)
            title_row.addStretch()
            p_lay.addLayout(title_row)

            p_desc = QLabel(p_info["desc"])
            p_desc.setWordWrap(True)
            p_desc.setStyleSheet(f"font-size: 11px; color: {THEME['text_muted']}; border: none; background: transparent;")
            p_lay.addWidget(p_desc)

            preset_row.addWidget(p_btn)

        preset_row.addStretch()
        preset_card.layout().addLayout(preset_row)
        self.layout.addWidget(preset_card)

        # 1. Тема интерфейса
        ui_card = self._make_section_card("palette", "Тема интерфейса")
        ui_row = QHBoxLayout()
        ui_row.setSpacing(10)
        for key, info in UI_THEMES.items():
            clean_name = info["name"].split(" ", 1)[-1] if any(ord(ch) > 10000 for ch in info["name"][:2]) else info["name"]
            btn = QPushButton(f" {clean_name}")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            active = (key == cur_ui)
            icon_name = info.get("icon", "palette")
            btn.setIcon(get_svg_icon(icon_name, THEME["accent"] if active else THEME["text_muted"], 15))
            btn.setIconSize(QSize(15, 15))
            btn.setStyleSheet(self._option_btn_style(active))
            btn.clicked.connect(lambda checked, k=key: self.select_setting("ui_theme", k))
            ui_row.addWidget(btn)
        ui_row.addStretch()
        ui_card.layout().addLayout(ui_row)
        self.layout.addWidget(ui_card)

        # 2. Шахматная доска (в 1 ряд без вертикального скролла)
        board_card = self._make_section_card("board", "Шахматная доска (цвета и SVG-текстуры)")
        board_scroll = QScrollArea()
        board_scroll.setWidgetResizable(True)
        board_scroll.setFixedHeight(150)
        board_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        board_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        board_scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:horizontal { height: 5px; background: transparent; }
            QScrollBar::handle:horizontal { background: rgba(148, 163, 184, 0.45); border-radius: 2px; }
        """)

        board_wrap = QWidget()
        board_wrap.setStyleSheet("background: transparent;")
        board_row = QHBoxLayout(board_wrap)
        board_row.setContentsMargins(0, 0, 0, 0)
        board_row.setSpacing(10)

        all_boards = []
        for key, info in BOARD_THEMES.items():
            all_boards.append({"kind": "color", "id": key, "name": info["name"], "light": info["light"], "dark": info["dark"]})
        for svg_b in get_available_svg_boards():
            all_boards.append({"kind": "svg", "id": svg_b["id"], "name": svg_b["name"], "path": svg_b["path"]})

        for b_item in all_boards:
            active = (not cur_board_svg and b_item["id"] == cur_board) if b_item["kind"] == "color" else (cur_board_svg == b_item["id"])
            b_box = QFrame()
            b_box.setFixedWidth(106)
            b_box.setCursor(Qt.CursorShape.PointingHandCursor)
            b_box.setStyleSheet(f"""
                QFrame {{
                    background-color: {THEME['accent_light'] if active else THEME['bg']};
                    border: 2px solid {THEME['accent'] if active else THEME['border']};
                    border-radius: 10px;
                    padding: 5px;
                }}
                QFrame:hover {{ border-color: {THEME['accent']}; }}
            """)
            b_box.mousePressEvent = lambda e, item=b_item: self.select_board_item(item)

            b_lay = QVBoxLayout(b_box)
            b_lay.setContentsMargins(2, 2, 2, 2)
            b_lay.setSpacing(4)

            sq = 17
            dpr = 2.0
            pix = QPixmap(int(sq * 4 * dpr), int(sq * 4 * dpr))
            pix.fill(Qt.GlobalColor.transparent)
            pix.setDevicePixelRatio(dpr)
            p = QPainter(pix)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)

            if b_item["kind"] == "svg":
                ren = QSvgRenderer(b_item["path"])
                if ren.isValid():
                    ren.render(p, QRectF(0, 0, sq * 4, sq * 4))
            else:
                for r in range(4):
                    for c in range(4):
                        p.fillRect(c * sq, r * sq, sq, sq, QColor(b_item["light"] if (r + c) % 2 == 0 else b_item["dark"]))

            p.setFont(QFont("Segoe UI Symbol", 11))
            p.setPen(QColor("#ffffff"))
            p.drawText(sq * 1, 0, sq, sq, Qt.AlignmentFlag.AlignCenter, "♘")
            p.setPen(QColor("#111827"))
            p.drawText(sq * 2, sq * 3, sq, sq, Qt.AlignmentFlag.AlignCenter, "♛")
            p.end()

            prev_lbl = QLabel()
            prev_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            prev_lbl.setStyleSheet("border: none; background: transparent;")
            prev_lbl.setPixmap(pix)
            b_lay.addWidget(prev_lbl)

            short_b_name = b_item["name"].replace("SVG: ", "").replace(" (Lichess)", "")
            name_lbl = QLabel(short_b_name)
            name_lbl.setWordWrap(True)
            name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_lbl.setStyleSheet(f"font-size: 10px; font-weight: {'bold' if active else '500'}; color: {THEME['accent'] if active else THEME['text_main']}; border: none; background: transparent;")
            b_lay.addWidget(name_lbl)

            board_row.addWidget(b_box)

        board_row.addStretch()
        board_scroll.setWidget(board_wrap)
        board_card.layout().addWidget(board_scroll)
        self.layout.addWidget(board_card)

        # 3. Стиль шахматных фигур (в 1 ряд без вертикального скролла)
        piece_card = self._make_section_card("knight", "Стиль шахматных фигур")
        piece_scroll = QScrollArea()
        piece_scroll.setWidgetResizable(True)
        piece_scroll.setFixedHeight(86)
        piece_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        piece_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        piece_scroll.setStyleSheet("""
            QScrollArea { border: none; background: transparent; }
            QScrollBar:horizontal { height: 5px; background: transparent; }
            QScrollBar::handle:horizontal { background: rgba(148, 163, 184, 0.45); border-radius: 2px; }
        """)

        piece_wrap = QWidget()
        piece_wrap.setStyleSheet("background: transparent;")
        piece_row = QHBoxLayout(piece_wrap)
        piece_row.setContentsMargins(0, 0, 0, 0)
        piece_row.setSpacing(10)

        for p_set in get_available_piece_sets():
            active = (p_set["id"] == cur_pieces)
            p_box = QFrame()
            p_box.setFixedWidth(148)
            p_box.setCursor(Qt.CursorShape.PointingHandCursor)
            p_box.setStyleSheet(f"""
                QFrame {{
                    background-color: {THEME['accent_light'] if active else THEME['bg']};
                    border: 2px solid {THEME['accent'] if active else THEME['border']};
                    border-radius: 10px;
                    padding: 5px;
                }}
                QFrame:hover {{ border-color: {THEME['accent']}; }}
            """)
            p_box.mousePressEvent = lambda e, pid=p_set["id"]: self.select_setting("piece_set", pid)

            p_lay = QVBoxLayout(p_box)
            p_lay.setContentsMargins(2, 2, 2, 2)
            p_lay.setSpacing(4)

            sq = 19
            dpr = 2.0
            pix = QPixmap(int(sq * 6 * dpr), int(sq * 2 * dpr))
            pix.fill(Qt.GlobalColor.transparent)
            pix.setDevicePixelRatio(dpr)

            pt = QPainter(pix)
            pt.setRenderHint(QPainter.RenderHint.Antialiasing)
            pt.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

            is_neon_set = (p_set["id"] == "rgb_neon")
            c_light = QColor("#1e263d" if is_neon_set else "#dee3e6")
            c_dark = QColor("#0d111c" if is_neon_set else "#8ca2ad")

            for r in range(2):
                for c in range(6):
                    pt.fillRect(c * sq, r * sq, sq, sq, c_light if (r + c) % 2 == 0 else c_dark)

            if p_set["id"] == "unicode":
                rows_unicode = [
                    (["♔", "♕", "♖", "♗", "♘", "♙"], "#ffffff"),
                    (["♚", "♛", "♜", "♝", "♞", "♟"], "#0f172a"),
                ]
                pt.setFont(QFont("Segoe UI Symbol", 12))
                for r, (syms, col_hex) in enumerate(rows_unicode):
                    pt.setPen(QColor(col_hex))
                    for c, sym in enumerate(syms):
                        pt.drawText(c * sq, r * sq, sq, sq, Qt.AlignmentFlag.AlignCenter, sym)
            else:
                rows_codes = [
                    ["wK", "wQ", "wR", "wB", "wN", "wP"],
                    ["bK", "bQ", "bR", "bB", "bN", "bP"],
                ]
                pad = 2
                for r, codes in enumerate(rows_codes):
                    for c, code in enumerate(codes):
                        svg_file = os.path.join(p_set["path"], f"{code}.svg")
                        if os.path.isfile(svg_file):
                            ren = QSvgRenderer(svg_file)
                            if ren.isValid():
                                ren.render(pt, QRectF(c * sq + pad, r * sq + pad, sq - pad * 2, sq - pad * 2))

            pt.end()

            prev_lbl = QLabel()
            prev_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            prev_lbl.setStyleSheet("border: none; background: transparent;")
            prev_lbl.setPixmap(pix)
            p_lay.addWidget(prev_lbl)

            short_p_name = p_set["name"].replace("SVG: ", "").replace("Классические символы (Unicode)", "Unicode")
            p_name = QLabel(short_p_name)
            p_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
            p_name.setStyleSheet(f"font-size: 10px; font-weight: {'bold' if active else '500'}; color: {THEME['accent'] if active else THEME['text_main']}; border: none; background: transparent;")
            p_lay.addWidget(p_name)

            piece_row.addWidget(p_box)

        piece_row.addStretch()
        piece_scroll.setWidget(piece_wrap)
        board_scroll.wheelEvent = lambda e: board_scroll.horizontalScrollBar().setValue(
            board_scroll.horizontalScrollBar().value() - e.angleDelta().y()
        )
        piece_scroll.wheelEvent = lambda e: piece_scroll.horizontalScrollBar().setValue(
            piece_scroll.horizontalScrollBar().value() - e.angleDelta().y()
        )

        piece_card.layout().addWidget(piece_scroll)
        self.layout.addWidget(piece_card)

    def _make_section_card(self, icon_name, title_text):
        card = QFrame()
        card.setObjectName("settingsSectionCard")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        card.setStyleSheet(f"QFrame#settingsSectionCard {{ {get_card_style(radius=14, padding=10)} }}")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(6)
        lay.addWidget(self._make_icon_title(icon_name, title_text, font_size=15, icon_size=17))
        return card

    def _option_btn_style(self, active):
        return f"""
            QPushButton {{
                background-color: {THEME['accent_light'] if active else THEME['bg']};
                color: {THEME['accent'] if active else THEME['text_main']};
                border: 2px solid {THEME['accent'] if active else THEME['border']};
                border-radius: 10px;
                padding: 6px 14px;
                font-size: 13px;
                font-weight: {'bold' if active else '500'};
            }}
            QPushButton:hover {{ border-color: {THEME['accent']}; }}
        """

    def apply_preset(self, preset):
        settings = self.progress_mgr.get_settings()
        cur_ui = settings.get("ui_theme", "light")
        cur_board = settings.get("board_theme", "blue")
        cur_board_svg = settings.get("board_svg", "")
        cur_pieces = settings.get("piece_set", "unicode")

        is_already_active = (
            cur_ui == preset["ui_theme"]
            and cur_board_svg == preset["board_svg"]
            and (cur_board_svg or cur_board == preset["board_theme"])
            and cur_pieces == preset["piece_set"]
        )

        if is_already_active:
            self.progress_mgr.update_setting("ui_theme", "light")
            self.progress_mgr.update_setting("board_theme", "blue")
            self.progress_mgr.update_setting("board_svg", "")
            self.progress_mgr.update_setting("piece_set", "cburnett")
        else:
            self.progress_mgr.update_setting("ui_theme", preset["ui_theme"])
            self.progress_mgr.update_setting("board_theme", preset["board_theme"])
            self.progress_mgr.update_setting("board_svg", preset["board_svg"])
            self.progress_mgr.update_setting("piece_set", preset["piece_set"])

        self.refresh()
        if self.on_theme_changed:
            self.on_theme_changed()

    def select_board_item(self, b_item):
        settings = self.progress_mgr.get_settings()
        cur_board = settings.get("board_theme", "blue")
        cur_board_svg = settings.get("board_svg", "")

        if b_item["kind"] == "color":
            if not cur_board_svg and cur_board == b_item["id"]:
                self.progress_mgr.update_setting("board_theme", "blue")
            else:
                self.progress_mgr.update_setting("board_svg", "")
                self.progress_mgr.update_setting("board_theme", b_item["id"])
        else:
            if cur_board_svg == b_item["id"]:
                self.progress_mgr.update_setting("board_svg", "")
            else:
                self.progress_mgr.update_setting("board_svg", b_item["id"])

        self.refresh()
        if self.on_theme_changed:
            self.on_theme_changed()

    def select_setting(self, key, value):
        settings = self.progress_mgr.get_settings()
        defaults = {
            "ui_theme": "light",
            "board_theme": "blue",
            "piece_set": "unicode",
        }
        if settings.get(key) == value and value != defaults.get(key):
            self.progress_mgr.update_setting(key, defaults[key])
        else:
            self.progress_mgr.update_setting(key, value)

        self.refresh()
        if self.on_theme_changed:
            self.on_theme_changed()

class AchievementsScreen(QWidget):
    def __init__(self, progress_mgr, on_back, on_title_changed=None, parent=None):
        super().__init__(parent)
        self.progress_mgr = progress_mgr
        self.on_back = on_back
        self.on_title_changed = on_title_changed

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: none; }")
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(self.scroll)

        self.container = QWidget()
        self.main_layout = QVBoxLayout(self.container)
        self.main_layout.setContentsMargins(32, 24, 32, 32)
        self.main_layout.setSpacing(18)
        self.scroll.setWidget(self.container)

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def refresh(self):
        self._clear_layout(self.main_layout)
        self.setStyleSheet("background: transparent;" if THEME.get("bg") == "#0d1a14" else f"background-color: {THEME['bg']};")
        self.container.setStyleSheet("background: transparent;" if THEME.get("bg") == "#0d1a14" else f"background-color: {THEME['bg']};")

        top_bar = QHBoxLayout()
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        ic = QLabel()
        ic.setPixmap(get_svg_icon("trophy", THEME["accent"], 24).pixmap(24, 24))
        ic.setStyleSheet("background: transparent; border: none;")
        lbl = QLabel("Достижения и титулы")
        lbl.setStyleSheet(f"font-size: 22px; font-weight: 800; color: {THEME['text_main']}; background: transparent; border: none;")
        title_row.addWidget(ic)
        title_row.addWidget(lbl)
        top_bar.addLayout(title_row)
        top_bar.addStretch()

        back_btn = QPushButton("← Назад в каталог")
        back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                border: 1px solid {THEME['border']};
                border-radius: 8px;
                padding: 8px 14px;
                color: {THEME['text_main']};
                font-weight: bold;
            }}
            QPushButton:hover {{ border-color: {THEME['accent']}; color: {THEME['accent']}; }}
        """)
        back_btn.clicked.connect(self.on_back)
        top_bar.addWidget(back_btn)
        self.main_layout.addLayout(top_bar)

        total = get_total_solved_count(self.progress_mgr)
        cur_title, cur_col, is_sp = get_current_title_info(self.progress_mgr)
        unlocked_titles = get_unlocked_titles(self.progress_mgr)
        achs = get_achievements_list(self.progress_mgr)
        done_achs = sum(1 for a in achs if a["unlocked"])

        profile_card = QFrame()
        profile_card.setStyleSheet(f"QFrame {{ {get_card_style(radius=14, padding=18)} }}")
        p_lay = QVBoxLayout(profile_card)
        p_lay.setSpacing(12)

        p_top = QHBoxLayout()
        stat_lbl = QLabel(f"Решено задач и веток: {total}   •   Открыто достижений: {done_achs} из {len(achs)}")
        stat_lbl.setStyleSheet(f"font-size: 15px; font-weight: 700; color: {THEME['text_main']}; background: transparent; border: none;")
        p_top.addWidget(stat_lbl)
        p_top.addStretch()

        badge_lbl = QLabel(f"Активный титул: {cur_title}")
        if is_sp and cur_title == "СОЗДАТЕЛЬ":
            badge_lbl.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:0.5 #e879f9, stop:1 #ec4899);"
                "color: #ffffff; font-weight: 900; font-size: 13px; border-radius: 8px; padding: 6px 12px; border: 1px solid #f5d0fe;"
            )
        elif is_sp:
            badge_lbl.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #b45309, stop:0.5 #f59e0b, stop:1 #d97706);"
                "color: #ffffff; font-weight: 900; font-size: 13px; border-radius: 8px; padding: 6px 12px; border: 1px solid #fde68a;"
            )
        else:
            badge_lbl.setStyleSheet(
                f"background: {THEME['bg']}; color: {cur_col}; font-weight: 800; font-size: 13px; "
                f"border: 1px solid {cur_col}; border-radius: 8px; padding: 6px 12px;"
            )
        p_top.addWidget(badge_lbl)
        p_lay.addLayout(p_top)

        titles_row = QHBoxLayout()
        titles_row.setSpacing(8)
        t_hint = QLabel("Ваши титулы:")
        t_hint.setStyleSheet(f"font-size: 13px; color: {THEME['text_muted']}; background: transparent; border: none;")
        titles_row.addWidget(t_hint)

        for t_name, t_col, t_sp in unlocked_titles:
            t_btn = QPushButton(t_name)
            t_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            selected = (t_name == cur_title)
            if t_sp and t_name == "СОЗДАТЕЛЬ":
                t_btn.setStyleSheet(
                    "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:0.5 #e879f9, stop:1 #ec4899); "
                    "color: #ffffff; font-weight: 900; font-size: 12px; border-radius: 7px; padding: 5px 11px; "
                    f"border: {'2px solid #ffffff' if selected else '1px solid #f5d0fe'}; }}"
                )
            elif t_sp:
                t_btn.setStyleSheet(
                    "QPushButton { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #b45309, stop:1 #f59e0b); "
                    "color: #ffffff; font-weight: 900; font-size: 12px; border-radius: 7px; padding: 5px 11px; "
                    f"border: {'2px solid #ffffff' if selected else '1px solid #fcd34d'}; }}"
                )
            else:
                t_btn.setStyleSheet(
                    f"QPushButton {{ background: {THEME['accent_light'] if selected else THEME['bg']}; "
                    f"color: {t_col}; font-weight: 800; font-size: 12px; border-radius: 7px; padding: 5px 11px; "
                    f"border: {'2px solid ' + t_col if selected else '1px solid ' + THEME['border']}; }}"
                )
            t_btn.clicked.connect(lambda checked=False, tn=t_name: self._select_title(tn))
            titles_row.addWidget(t_btn)
        titles_row.addStretch()
        p_lay.addLayout(titles_row)

        sp_row = QHBoxLayout()
        sp_row.setSpacing(10)
        dev_id = get_device_id()
        sp_lbl = QLabel(f"ID вашего ПК: {dev_id}")
        sp_lbl.setStyleSheet(f"font-size: 13px; font-weight: 800; color: {THEME['accent']}; background: transparent; border: none;")
        copy_id_btn = QPushButton("Скопировать ID")
        copy_id_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        copy_id_btn.setStyleSheet(
            f"QPushButton {{ background: {THEME['bg']}; color: {THEME['text_main']}; font-weight: bold; "
            f"border: 1px solid {THEME['border']}; border-radius: 7px; padding: 5px 10px; font-size: 12px; }}"
        )
        copy_id_btn.clicked.connect(lambda checked=False, d=dev_id: (QApplication.clipboard().setText(d), self.code_status.setText("ID скопирован!")))

        self.code_input = QLineEdit()
        self.code_input.setPlaceholderText("Введите ключ SP-XXXX-...")
        self.code_input.setFixedWidth(220)
        self.code_input.setStyleSheet(
            f"QLineEdit {{ background: {THEME['bg']}; color: {THEME['text_main']}; border: 1px solid {THEME['border']}; "
            "border-radius: 7px; padding: 6px 10px; font-size: 13px; }}"
        )
        act_btn = QPushButton("Активировать")
        act_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        act_btn.setStyleSheet(
            f"QPushButton {{ background: {THEME['accent']}; color: #ffffff; font-weight: bold; border: none; "
            "border-radius: 7px; padding: 6px 14px; font-size: 13px; }}"
        )
        self.code_status = QLabel("")
        self.code_status.setStyleSheet("font-size: 13px; font-weight: bold; color: #10b981; background: transparent; border: none;")
        act_btn.clicked.connect(self._on_activate_code)

        sp_row.addWidget(sp_lbl)
        sp_row.addWidget(copy_id_btn)
        sp_row.addWidget(self.code_input)
        sp_row.addWidget(act_btn)
        sp_row.addWidget(self.code_status)
        sp_row.addStretch()
        p_lay.addLayout(sp_row)

        self.main_layout.addWidget(profile_card)

        grid = QGridLayout()
        grid.setSpacing(14)

        for idx, item in enumerate(achs):
            card = QFrame()
            unlocked = item["unlocked"]
            if unlocked:
                card.setStyleSheet(f"QFrame {{ {get_card_style(radius=12, padding=14)} }}")
            else:
                card.setStyleSheet(
                    f"QFrame {{ background: {THEME['bg']}; border: 1px solid {THEME['border']}; border-radius: 12px; padding: 14px; }}"
                )

            c_lay = QHBoxLayout(card)
            c_lay.setSpacing(12)

            icon_lbl = QLabel()
            icon_col = "#f59e0b" if (item["id"] == "sponsor_hero" and unlocked) else (THEME["accent"] if unlocked else THEME["text_muted"])
            icon_lbl.setPixmap(get_svg_icon(item["icon"], icon_col, 26).pixmap(26, 26))
            icon_lbl.setStyleSheet("background: transparent; border: none;")

            c_lay.addWidget(icon_lbl, alignment=Qt.AlignmentFlag.AlignTop)

            text_box = QVBoxLayout()
            text_box.setSpacing(4)
            t_lbl = QLabel(item["title"])
            t_lbl.setStyleSheet(
                f"font-size: 15px; font-weight: 800; color: {THEME['text_main'] if unlocked else THEME['text_muted']}; background: transparent; border: none;"
            )
            d_lbl = QLabel(item["desc"])
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(f"font-size: 12px; color: {THEME['text_muted']}; background: transparent; border: none;")
            text_box.addWidget(t_lbl)
            text_box.addWidget(d_lbl)
            c_lay.addLayout(text_box, 1)

            prog_lbl = QLabel("Получено" if unlocked else item["progress"])
            prog_lbl.setStyleSheet(
                f"font-size: 12px; font-weight: 800; color: {'#10b981' if unlocked else THEME['text_muted']}; "
                f"background: transparent; border: 1px solid {'#10b981' if unlocked else THEME['border']}; "
                "border-radius: 6px; padding: 4px 8px;"
            )
            c_lay.addWidget(prog_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

            grid.addWidget(card, idx // 2, idx % 2)

        self.main_layout.addLayout(grid)

        # === ЗАЛ СПОНСОРОВ ПРОЕКТА ===
        hall_card = QFrame()
        hall_card.setStyleSheet(f"QFrame {{ {get_card_style(radius=14, padding=18)} }}")
        hall_lay = QVBoxLayout(hall_card)
        hall_lay.setSpacing(12)

        hall_head = QHBoxLayout()
        hall_head.setSpacing(8)
        h_icon = QLabel()
        h_icon.setPixmap(get_svg_icon("crown", "#f59e0b", 22).pixmap(22, 22))
        h_icon.setStyleSheet("background: transparent; border: none;")
        h_title = QLabel("Официальный Зал Спонсоров и Создатель")
        h_title.setStyleSheet(f"font-size: 17px; font-weight: 800; color: {THEME['text_main']}; background: transparent; border: none;")
        hall_head.addWidget(h_icon)
        hall_head.addWidget(h_title)
        hall_head.addStretch()
        hall_lay.addLayout(hall_head)

        for entry in SPONSORS_HALL_OF_FAME:
            row_frame = QFrame()
            is_creator_entry = (entry.get("role") == "СОЗДАТЕЛЬ")
            border_c = "#e879f9" if is_creator_entry else "#f59e0b"
            row_frame.setStyleSheet(
                f"QFrame {{ background: {THEME['bg']}; border: 1px solid {border_c}; border-radius: 10px; padding: 10px 14px; }}"
            )
            r_lay = QHBoxLayout(row_frame)
            r_lay.setSpacing(10)

            role_badge = QLabel(entry.get("role", "СПОНСОР"))
            if is_creator_entry:
                role_badge.setStyleSheet(
                    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:0.5 #e879f9, stop:1 #ec4899);"
                    "color: #ffffff; font-weight: 900; font-size: 11px; border-radius: 6px; padding: 3px 9px; border: none;"
                )
            else:
                role_badge.setStyleSheet(
                    "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #b45309, stop:0.5 #f59e0b, stop:1 #d97706);"
                    "color: #ffffff; font-weight: 900; font-size: 11px; border-radius: 6px; padding: 3px 9px; border: none;"
                )

            name_lbl = QLabel(entry.get("name", ""))
            name_lbl.setStyleSheet(f"font-size: 14px; font-weight: 800; color: {THEME['text_main']}; background: transparent; border: none;")

            note_lbl = QLabel(entry.get("note", ""))
            note_lbl.setStyleSheet(f"font-size: 12px; color: {THEME['text_muted']}; background: transparent; border: none;")

            r_lay.addWidget(role_badge)
            r_lay.addWidget(name_lbl)
            r_lay.addStretch()
            r_lay.addWidget(note_lbl)
            hall_lay.addWidget(row_frame)

        if len(SPONSORS_HALL_OF_FAME) <= 1:
            invite_lbl = QLabel(
                "Свободные места для первых меценатов! Поддержите развитие WinChess, отправьте свой ID ПК "
                "в GitHub Discussions и пожертвуйте любую сумму — и ваше имя навсегда появится здесь в официальном обновлении."
            )
            invite_lbl.setWordWrap(True)
            invite_lbl.setStyleSheet(f"font-size: 12px; color: {THEME['text_muted']}; background: transparent; border: none; padding-top: 4px;")
            hall_lay.addWidget(invite_lbl)

        self.main_layout.addWidget(hall_card)
        self.main_layout.addStretch()

    def _select_title(self, title_name):
        set_active_title(self.progress_mgr, title_name)
        self.refresh()
        if self.on_title_changed:
            self.on_title_changed()

    def _on_activate_code(self):
        res = activate_sponsor_code(self.progress_mgr, self.code_input.text())
        if res == "ok":
            self.refresh()
            self.code_status.setStyleSheet("font-size: 13px; font-weight: bold; color: #10b981; background: transparent; border: none;")
            self.code_status.setText("Титул СПОНСОР активирован!")
            if self.on_title_changed:
                self.on_title_changed()
        elif res == "already_used":
            self.code_status.setStyleSheet("font-size: 13px; font-weight: bold; color: #f59e0b; background: transparent; border: none;")
            self.code_status.setText("Титул СПОНСОР уже получен!")
        else:
            self.code_status.setStyleSheet("font-size: 13px; font-weight: bold; color: #ef4444; background: transparent; border: none;")
            self.code_status.setText("Неверный код")
