from models import get_current_title_info, get_achievements_list
import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QStackedWidget
from PyQt6.QtCore import QTimer, Qt, QSize
from models import THEME, ProgressManager
from ui_screens import CatalogScreen, TopicScreen, BoardScreen, SettingsScreen, AchievementsScreen
from sound_manager import init_sounds
from icons import get_svg_icon




class NewYearGarlandBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self.phase = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._next_phase)
        self.timer.setInterval(700)

    def set_active(self, active: bool):
        if active:
            self.show()
            if not self.timer.isActive():
                self.timer.start()
        else:
            self.timer.stop()
            self.hide()

    def _next_phase(self):
        self.phase = (self.phase + 1) % 4
        self.update()
        w = self.window()
        if w and hasattr(w, 'side_overlay'):
            w.side_overlay.phase = self.phase
            w.side_overlay.update()
        if w and hasattr(w, 'tree_console'):
            w.tree_console.phase = self.phase
            w.tree_console.update()

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QPen, QColor, QPainterPath
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        step = 38

        # Провод гирлянды волной
        path = QPainterPath()
        path.moveTo(0, 4)
        x = 0
        while x < w + step:
            path.quadTo(x + step * 0.5, 11, x + step, 4)
            x += step
        painter.setPen(QPen(QColor("#1f3d2e"), 2))
        painter.drawPath(path)

        # Разноцветные огоньки
        colors = [
            QColor("#ef4444"),  # Рубиновый
            QColor("#facc15"),  # Золотой
            QColor("#22c55e"),  # Изумрудный
            QColor("#38bdf8"),  # Ледяной голубой
        ]
        idx = 0
        bx = 19
        while bx < w:
            col = colors[(idx + self.phase) % 4]
            # Мягкое свечение вокруг лампочки
            glow = QColor(col)
            glow.setAlpha(75)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow)
            painter.drawEllipse(bx - 7, 6, 14, 14)

            # Сама лампочка
            painter.setBrush(col)
            painter.drawEllipse(bx - 4, 9, 8, 8)
            bx += step
            idx += 1


class NewYearSideOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.phase = 0
        import random
        rng = random.Random(2026)
        self.flakes = []
        for i in range(220):
            x_frac = rng.random()
            y_frac = rng.random()
            speed = rng.uniform(0.65, 1.75)
            radius = rng.choice([2, 3, 4, 5, 6, 8, 9])
            sway_phase = rng.uniform(0, 6.28)
            alpha = rng.randint(75, 165)
            self.flakes.append([x_frac, y_frac, speed, radius, sway_phase, alpha])

        self.snow_timer = QTimer(self)
        self.snow_timer.setInterval(33)
        self.snow_timer.timeout.connect(self._tick_snow)

    def showEvent(self, event):
        super().showEvent(event)
        if not self.snow_timer.isActive():
            self.snow_timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.snow_timer.stop()

    def _tick_snow(self):
        h = max(600, self.height())
        for fl in self.flakes:
            fl[1] += fl[2] / h
            fl[4] += 0.04
            if fl[1] > 1.03:
                fl[1] = -0.03
        self.update()

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QPen, QColor, QPainterPath
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w, h = self.width(), self.height()
        bulb_colors = [
            QColor("#ef4444"),
            QColor("#facc15"),
            QColor("#22c55e"),
            QColor("#38bdf8"),
        ]

        # 1. Вертикальные гирлянды по левому и правому краям
        for side_x, sign in ((18, 1), (w - 18, -1)):
            path = QPainterPath()
            path.moveTo(side_x, 82)
            y = 82
            step_y = 44
            while y < h + step_y:
                path.quadTo(side_x + sign * 9, y + step_y * 0.5, side_x, y + step_y)
                y += step_y
            painter.setPen(QPen(QColor("#1f3d2e"), 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)

            by = 104
            idx = 0
            while by < h - 10:
                col = bulb_colors[(idx + self.phase) % 4]
                glow = QColor(col)
                glow.setAlpha(85)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(glow)
                bx = side_x + sign * 4
                painter.drawEllipse(int(bx - 7), int(by - 7), 14, 14)

                painter.setBrush(col)
                painter.drawEllipse(int(bx - 4), int(by - 4), 8, 8)
                by += step_y
                idx += 1

        # 2. Ёлочные шарики на широких экранах
        if w > 1100:
            ornaments = [
                (56, 148, 14, QColor("#ef4444"), QColor("#facc15")),
                (96, 195, 11, QColor("#facc15"), QColor("#ffffff")),
                (138, 132, 12, QColor("#38bdf8"), QColor("#facc15")),
                (int(w * 0.41), 124, 11, QColor("#ef4444"), QColor("#facc15")),
                (int(w * 0.45), 146, 9, QColor("#facc15"), QColor("#ffffff")),
                (int(w * 0.55), 142, 10, QColor("#22c55e"), QColor("#facc15")),
                (int(w * 0.59), 122, 12, QColor("#e879f9"), QColor("#ffffff")),
                (w - 138, 136, 12, QColor("#facc15"), QColor("#ffffff")),
                (w - 96, 188, 11, QColor("#38bdf8"), QColor("#facc15")),
                (w - 56, 152, 14, QColor("#22c55e"), QColor("#facc15")),
                (54, h - 90, 13, QColor("#e879f9"), QColor("#facc15")),
                (w - 54, h - 90, 13, QColor("#ef4444"), QColor("#facc15")),
            ]
            for ox, oy, rad, body_col, cap_col in ornaments:
                painter.setPen(QPen(QColor(250, 204, 21, 140), 1.4))
                start_y = (oy - 75) if oy > h - 180 else 82
                painter.drawLine(ox, start_y, ox, oy - rad)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(cap_col)
                painter.drawRect(ox - 3, oy - rad - 3, 6, 4)
                painter.setBrush(body_col)
                painter.drawEllipse(ox - rad, oy - rad, rad * 2, rad * 2)
                shine = QColor("#ffffff")
                shine.setAlpha(130)
                painter.setBrush(shine)
                painter.drawEllipse(ox - rad // 2, oy - rad // 2, rad // 2, rad // 2)

        # 2.5. Аккуратные новогодние подарки на снежных сугробах по бокам нижнего ряда
        w_win = self.window()
        on_cat = bool(w_win and hasattr(w_win, "stack") and w_win.stack.currentIndex() == 0)
        if w > 1280 and on_cat:
            scroll_val = 0
            if hasattr(w_win, "catalog_screen"):
                from PyQt6.QtWidgets import QScrollArea
                for _sa in w_win.catalog_screen.findChildren(QScrollArea):
                    scroll_val = max(scroll_val, _sa.verticalScrollBar().value())

            base_floor = h + 215 - scroll_val
            if base_floor < h + 150:
                left_cx = 195
                right_cx = w - 195

                # Мягкие снежные сугробы под подарками
                if 160 < base_floor < h + 40:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor(186, 230, 253, 45))
                    painter.drawEllipse(left_cx - 125, int(base_floor - 12), 250, 26)
                    painter.drawEllipse(right_cx - 125, int(base_floor - 12), 250, 26)

                gift_boxes = [
                    # Левая гармоничная композиция (благородные новогодние цвета)
                    (left_cx - 95, base_floor - 56, 68, 52, QColor("#dc2626"), QColor("#facc15")),
                    (left_cx - 20, base_floor - 46, 58, 42, QColor("#15803d"), QColor("#fef08a")),
                    (left_cx + 44, base_floor - 38, 48, 34, QColor("#eab308"), QColor("#ffffff")),
                    (left_cx - 66, base_floor - 98, 54, 40, QColor("#166534"), QColor("#facc15")),
                    (left_cx - 4, base_floor - 86, 48, 36, QColor("#b91c1c"), QColor("#ffffff")),

                    # Правая симметричная композиция
                    (right_cx + 27, base_floor - 56, 68, 52, QColor("#dc2626"), QColor("#facc15")),
                    (right_cx - 38, base_floor - 46, 58, 42, QColor("#15803d"), QColor("#fef08a")),
                    (right_cx - 92, base_floor - 38, 48, 34, QColor("#eab308"), QColor("#ffffff")),
                    (right_cx + 12, base_floor - 98, 54, 40, QColor("#166534"), QColor("#facc15")),
                    (right_cx - 44, base_floor - 86, 48, 36, QColor("#b91c1c"), QColor("#ffffff")),
                ]
                for gx, gy, gw, gh, box_col, rib_col in gift_boxes:
                    if gy < 160 or gy > h + 20:
                        continue
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(box_col)
                    painter.drawRoundedRect(int(gx), int(gy), int(gw), int(gh), 7, 7)
                    # Объёмная крышка с лёгкой тенью под ней
                    painter.setBrush(QColor(0, 0, 0, 45))
                    painter.drawRect(int(gx), int(gy + 4), int(gw), 3)
                    painter.setBrush(box_col)
                    painter.drawRoundedRect(int(gx - 3), int(gy - 5), int(gw + 6), 10, 4, 4)
                    # Ленты и пышный бант
                    painter.setBrush(rib_col)
                    painter.drawRect(int(gx + gw // 2 - 3), int(gy - 5), 6, int(gh + 5))
                    painter.drawRect(int(gx), int(gy + gh // 2 - 2), int(gw), 5)
                    cx_b = int(gx + gw // 2)
                    painter.drawEllipse(cx_b - 11, int(gy - 13), 11, 9)
                    painter.drawEllipse(cx_b, int(gy - 13), 11, 9)

        # 3. Пушистый снегопад по всему экрану
        import math
        for x_frac, y_frac, _, sr, sw_ph, alpha in self.flakes:
            sway = int(math.sin(sw_ph) * 14)
            sx = int(x_frac * w) + sway
            sy = int(62 + y_frac * max(100, h - 62))
            painter.setPen(QPen(QColor(224, 242, 254, alpha), 1.4))
            painter.drawLine(sx - sr, sy, sx + sr, sy)
            painter.drawLine(sx, sy - sr, sx, sy + sr)
            d = int(sr * 0.7)
            painter.drawLine(sx - d, sy - d, sx + d, sy + d)
            painter.drawLine(sx - d, sy + d, sx + d, sy - d)


class NewYearTreeConsole(QWidget):
    MODES = [
        ("wave", "Волна", 700, 220),
        ("disco", "Мерцание", 260, 300),
        ("cozy", "Уют", 1200, 85),
        ("still", "Тихо", 0, 0),
    ]

    TREE_SVG = b"""<svg xmlns="http://w3.org" viewBox="0 0 320 440">
      <defs>
        <linearGradient id="g1" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#22c55e"/>
          <stop offset="100%" stop-color="#15803d"/>
        </linearGradient>
        <linearGradient id="g2" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#16a34a"/>
          <stop offset="100%" stop-color="#166534"/>
        </linearGradient>
        <linearGradient id="g3" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#15803d"/>
          <stop offset="100%" stop-color="#14532d"/>
        </linearGradient>
        <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#fef08a"/>
          <stop offset="100%" stop-color="#eab308"/>
        </linearGradient>
      </defs>
      <ellipse cx="160" cy="408" rx="115" ry="16" fill="#06120c" opacity="0.65"/>
      <rect x="140" y="346" width="40" height="58" rx="8" fill="#78350f"/>
      <rect x="148" y="346" width="12" height="58" rx="4" fill="#92400e" opacity="0.6"/>
      <rect x="64" y="362" width="54" height="40" rx="7" fill="#ef4444"/>
      <rect x="87" y="362" width="8" height="40" fill="#facc15"/>
      <rect x="64" y="378" width="54" height="8" fill="#facc15"/>
      <rect x="202" y="368" width="50" height="34" rx="7" fill="#38bdf8"/>
      <rect x="223" y="368" width="8" height="34" fill="#ffffff"/>
      <rect x="202" y="381" width="50" height="8" fill="#ffffff"/>
      <path d="M160 220 C120 270, 75 315, 34 345 C75 358, 120 362, 160 360 C200 362, 245 358, 286 345 C245 315, 200 270, 160 220 Z" fill="url(#g3)"/>
      <path d="M160 155 C128 198, 92 238, 56 266 C92 278, 128 282, 160 280 C192 282, 228 278, 264 266 C228 238, 192 198, 160 155 Z" fill="url(#g2)"/>
      <path d="M160 95 C136 132, 108 165, 80 190 C108 200, 136 204, 160 202 C184 204, 212 200, 240 190 C212 165, 184 132, 160 95 Z" fill="url(#g1)"/>
      <path d="M160 44 C144 74, 124 100, 104 120 C124 128, 144 130, 160 129 C176 130, 196 128, 216 120 C196 100, 176 74, 160 44 Z" fill="#22c55e"/>
      <path d="M122 115 Q165 135 202 118" stroke="#fde047" stroke-width="3" fill="none" stroke-linecap="round" opacity="0.8"/>
      <path d="M95 182 Q160 212 228 184" stroke="#fde047" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.8"/>
      <path d="M68 258 Q160 296 254 260" stroke="#fde047" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.8"/>
      <path d="M46 336 Q160 376 274 338" stroke="#fde047" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.8"/>
      <circle cx="145" cy="96" r="8" fill="#ef4444"/><circle cx="142" cy="93" r="2.5" fill="#ffffff" opacity="0.8"/>
      <circle cx="182" cy="104" r="7.5" fill="#38bdf8"/><circle cx="179" cy="101" r="2.2" fill="#ffffff" opacity="0.8"/>
      <circle cx="118" cy="158" r="9.5" fill="#facc15"/><circle cx="115" cy="155" r="3" fill="#ffffff" opacity="0.85"/>
      <circle cx="162" cy="166" r="9" fill="#e879f9"/><circle cx="159" cy="163" r="2.8" fill="#ffffff" opacity="0.85"/>
      <circle cx="204" cy="160" r="8.5" fill="#ef4444"/><circle cx="201" cy="157" r="2.5" fill="#ffffff" opacity="0.8"/>
      <circle cx="94" cy="232" r="10.5" fill="#38bdf8"/><circle cx="90" cy="228" r="3.2" fill="#ffffff" opacity="0.85"/>
      <circle cx="144" cy="242" r="10" fill="#ef4444"/><circle cx="140" cy="238" r="3" fill="#ffffff" opacity="0.85"/>
      <circle cx="192" cy="240" r="10.5" fill="#facc15"/><circle cx="188" cy="236" r="3.2" fill="#ffffff" opacity="0.85"/>
      <circle cx="232" cy="228" r="9" fill="#e879f9"/><circle cx="229" cy="225" r="2.8" fill="#ffffff" opacity="0.8"/>
      <circle cx="72" cy="308" r="11.5" fill="#facc15"/><circle cx="68" cy="304" r="3.5" fill="#ffffff" opacity="0.85"/>
      <circle cx="122" cy="318" r="11" fill="#38bdf8"/><circle cx="118" cy="314" r="3.2" fill="#ffffff" opacity="0.85"/>
      <circle cx="172" cy="322" r="11.5" fill="#ef4444"/><circle cx="168" cy="318" r="3.5" fill="#ffffff" opacity="0.85"/>
      <circle cx="220" cy="316" r="10.5" fill="#e879f9"/><circle cx="216" cy="312" r="3.2" fill="#ffffff" opacity="0.85"/>
      <circle cx="258" cy="304" r="9.5" fill="#38bdf8"/><circle cx="255" cy="301" r="2.8" fill="#ffffff" opacity="0.8"/>
      <polygon points="160,136 163,143 170,144 165,149 166,156 160,152 154,156 155,149 150,144 157,143" fill="#fef08a"/>
      <polygon points="116,210 119,217 126,218 121,223 122,230 116,226 110,230 111,223 106,218 113,217" fill="#fef08a"/>
      <polygon points="208,212 211,219 218,220 213,225 214,232 208,228 202,232 203,225 198,220 205,219" fill="#fef08a"/>
      <polygon points="160,288 164,296 172,297 166,303 167,311 160,307 153,311 154,303 148,297 156,296" fill="#fef08a"/>
      <polygon points="160,12 168,32 190,34 173,48 178,69 160,57 142,69 147,48 130,34 152,32" fill="url(#gold)"/>
    </svg>"""

    def __init__(self, on_mode_changed, parent=None):
        super().__init__(parent)
        from PyQt6.QtSvg import QSvgRenderer
        self.renderer_green = QSvgRenderer(self.TREE_SVG)
        snow_svg = (
            self.TREE_SVG
            .replace(b"#22c55e", b"#f0f9ff")
            .replace(b"#16a34a", b"#e0f2fe")
            .replace(b"#15803d", b"#bae6fd")
            .replace(b"#166534", b"#7dd3fc")
            .replace(b"#14532d", b"#38bdf8")
        )
        self.renderer_snow = QSvgRenderer(snow_svg)
        self.is_snowy = False
        self.on_mode_changed = on_mode_changed
        self.mode_idx = 0
        self.phase = 0
        self.setFixedSize(430, 670)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Кликните или покрутите колёсико мыши по Ёлке для смены режима гирлянд!")

    def current_mode(self):
        return self.MODES[self.mode_idx]

    def _step_mode(self, delta=1):
        self.mode_idx = (self.mode_idx + delta) % len(self.MODES)
        self.update()
        if self.on_mode_changed:
            self.on_mode_changed(*self.current_mode())

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._step_mode(1)
        elif event.button() == Qt.MouseButton.RightButton:
            self.is_snowy = not self.is_snowy
            self.update()

    def wheelEvent(self, event):
        delta = -1 if event.angleDelta().y() > 0 else 1
        self._step_mode(delta)
        event.accept()

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QPen, QColor, QFont
        from PyQt6.QtCore import QPointF, QRectF

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Масштабируем векторную SVG-ёлку до крупного размера 420x575
        sx = 420.0 / 320.0
        sy = 575.0 / 440.0
        active_renderer = self.renderer_snow if self.is_snowy else self.renderer_green
        active_renderer.render(painter, QRectF(5, 0, 420, 575))

        bulb_colors = [
            QColor("#ef4444"),
            QColor("#facc15"),
            QColor("#22c55e"),
            QColor("#38bdf8"),
        ]
        bulbs_raw = [
            (130, 117), (166, 125), (202, 120),
            (103, 184), (136, 194), (170, 197), (202, 193), (230, 185),
            (76, 260), (110, 271), (146, 276), (182, 277), (218, 272), (254, 261),
            (54, 338), (90, 349), (128, 355), (166, 357), (204, 355), (242, 349), (274, 339),
        ]
        painter.setPen(Qt.PenStyle.NoPen)
        for idx, (rx, ry) in enumerate(bulbs_raw):
            bx = 5.0 + rx * sx
            by = ry * sy
            col = bulb_colors[(idx + self.phase) % 4]
            glow = QColor(col)
            glow.setAlpha(115)
            painter.setBrush(glow)
            painter.drawEllipse(QPointF(bx, by), 13.0, 13.0)
            painter.setBrush(col)
            painter.drawEllipse(QPointF(bx, by), 6.8, 6.8)

        # Пульт управления внизу под крупной ёлкой
        painter.setPen(QPen(QColor("#2d5240"), 1.8))
        painter.setBrush(QColor(16, 33, 25, 228))
        painter.drawRoundedRect(QRectF(45, 580, 340, 78), 15, 15)

        _, mode_title, _, _ = self.current_mode()
        painter.setPen(QColor("#fefce8"))
        painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        painter.drawText(QRectF(45, 587, 340, 24), Qt.AlignmentFlag.AlignCenter, f"Гирлянда: {mode_title}")

        painter.setPen(QColor("#fde047"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(QRectF(45, 612, 340, 18), Qt.AlignmentFlag.AlignCenter, "ЛКМ/Колесо: режим • ПКМ: снег")

        cx = self.width() / 2.0
        for m_i in range(len(self.MODES)):
            dot_x = cx - 27 + m_i * 18
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#facc15") if m_i == self.mode_idx else QColor("#2d5240"))
            painter.drawEllipse(QPointF(dot_x, 642), 4.5 if m_i == self.mode_idx else 3.2, 4.5 if m_i == self.mode_idx else 3.2)



class NewYearSnowmanWidget(QWidget):
    WISHES = [
        "С Новым годом!",
        "Мат без зевков!",
        "Ход за тобой!",
        "Удачи в партиях!",
    ]

    SNOWMAN_SVG = b"""<svg xmlns="http://w3.org" viewBox="0 0 300 420">
      <defs>
        <radialGradient id="snow" cx="40%" cy="35%" r="65%">
          <stop offset="0%" stop-color="#ffffff"/>
          <stop offset="70%" stop-color="#e0f2fe"/>
          <stop offset="100%" stop-color="#bae6fd"/>
        </radialGradient>
        <linearGradient id="hat" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#1e293b"/>
          <stop offset="100%" stop-color="#0f172a"/>
        </linearGradient>
      </defs>
      <ellipse cx="150" cy="392" rx="115" ry="20" fill="#bae6fd" opacity="0.25"/>
      <ellipse cx="150" cy="388" rx="95" ry="14" fill="#e0f2fe" opacity="0.5"/>
      <circle cx="150" cy="312" r="74" fill="url(#snow)"/>
      <circle cx="150" cy="206" r="54" fill="url(#snow)"/>
      <circle cx="150" cy="124" r="38" fill="url(#snow)"/>
      <circle cx="150" cy="192" r="5" fill="#1e293b"/>
      <circle cx="150" cy="214" r="5" fill="#1e293b"/>
      <circle cx="150" cy="236" r="5" fill="#1e293b"/>
      <path d="M114 156 Q150 172 186 156 L192 170 Q150 186 108 170 Z" fill="#ef4444"/>
      <rect x="164" y="164" width="18" height="58" rx="6" fill="#ef4444"/>
      <rect x="164" y="178" width="18" height="6" fill="#facc15"/>
      <rect x="164" y="196" width="18" height="6" fill="#22c55e"/>
      <circle cx="137" cy="116" r="4.2" fill="#0f172a"/>
      <circle cx="163" cy="116" r="4.2" fill="#0f172a"/>
      <polygon points="150,123 182,129 150,134" fill="#f97316"/>
      <path d="M136 141 Q150 151 164 141" stroke="#0f172a" stroke-width="2.5" fill="none" stroke-linecap="round"/>
      <rect x="108" y="84" width="84" height="10" rx="5" fill="url(#hat)"/>
      <rect x="122" y="42" width="56" height="44" rx="6" fill="url(#hat)"/>
      <rect x="122" y="72" width="56" height="9" fill="#ef4444"/>
      <rect x="145" y="72" width="10" height="9" fill="#facc15"/>
      <path d="M98 202 L52 174 M66 182 L56 164 M62 180 L44 186" stroke="#78350f" stroke-width="5" stroke-linecap="round"/>
      <path d="M202 202 L248 176 M234 184 L244 166 M238 182 L256 188" stroke="#78350f" stroke-width="5" stroke-linecap="round"/>
      <rect x="28" y="142" width="44" height="44" rx="5" fill="#facc15"/>
      <rect x="32" y="146" width="18" height="18" fill="#fef3c7"/>
      <rect x="50" y="146" width="18" height="18" fill="#15803d"/>
      <rect x="32" y="164" width="18" height="18" fill="#15803d"/>
      <rect x="50" y="164" width="18" height="18" fill="#fef3c7"/>
    </svg>"""

    def __init__(self, parent=None):
        super().__init__(parent)
        from PyQt6.QtSvg import QSvgRenderer
        self.renderer = QSvgRenderer(self.SNOWMAN_SVG)
        self.wish_idx = 0
        self.setFixedSize(330, 520)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("Нажмите на Снеговика для новогоднего пожелания!")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicks = getattr(self, "clicks", 0) + 1
            if self.clicks == 10:
                self.WISHES = ["Дух Шахмат пробуждён! +1000 Elo!"] + self.WISHES
                self.wish_idx = 0
                w = self.window()
                if w and hasattr(w, "_trigger_easter_egg"):
                    w._trigger_easter_egg("easter_snowman", "ПАСХАЛКА НАЙДЕНА: Повелитель метели! (+1000 к новогоднему настроению)")
            else:
                self.wish_idx = (self.wish_idx + 1) % len(self.WISHES)
            self.update()

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QPen, QColor, QFont
        from PyQt6.QtCore import QRectF

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        self.renderer.render(painter, QRectF(15, 0, 300, 420))

        painter.setPen(QPen(QColor("#2d5240"), 1.8))
        painter.setBrush(QColor(16, 33, 25, 225))
        painter.drawRoundedRect(QRectF(35, 428, 260, 66), 14, 14)

        painter.setPen(QColor("#fefce8"))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(QRectF(35, 435, 260, 24), Qt.AlignmentFlag.AlignCenter, self.WISHES[self.wish_idx])

        painter.setPen(QColor("#38bdf8"))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(QRectF(35, 460, 260, 18), Qt.AlignmentFlag.AlignCenter, "Нажмите на снеговика")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.progress_mgr = ProgressManager()
        self.setWindowTitle("WinChess (Python)")
        self.resize(1200, 800)
        self.setStyleSheet(f"background-color: {THEME['bg']};")

        
        init_sounds()        
        self.current_topic = None
        self.current_task = None

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        self.setup_header()

        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)

        self.catalog_screen = CatalogScreen(self.progress_mgr, self.open_topic)
        self.topic_screen = TopicScreen(self.progress_mgr, self.open_task, self.go_back_to_catalog)
        self.board_screen = BoardScreen(self.progress_mgr, self.go_back_to_topic, self.next_task)
        self.settings_screen = SettingsScreen(self.progress_mgr, self.go_back_to_catalog, self.apply_live_theme)
        self.achievements_screen = AchievementsScreen(self.progress_mgr, self.go_back_to_catalog, self.update_header_title)

        self.stack.addWidget(self.catalog_screen)
        from PyQt6.QtWidgets import QScrollArea
        _cat_sa = self.catalog_screen.findChild(QScrollArea)
        if _cat_sa is not None:
            _cat_sa.verticalScrollBar().valueChanged.connect(lambda _: self._update_tree_console_visibility())
        self.stack.addWidget(self.topic_screen)
        self.stack.addWidget(self.board_screen)
        self.stack.addWidget(self.settings_screen)
        self.stack.addWidget(self.achievements_screen)
        QApplication.instance().installEventFilter(self)
        self.apply_live_theme()



    def _apply_garland_mode(self, mode_id, mode_title, interval_ms, snow_target):
        if hasattr(self, "garland_bar"):
            if interval_ms > 0:
                self.garland_bar.timer.setInterval(interval_ms)
                if not self.garland_bar.timer.isActive():
                    self.garland_bar.timer.start()
            else:
                self.garland_bar.timer.stop()
        if hasattr(self, "side_overlay"):
            import random
            rng = random.Random(2026)
            flakes = self.side_overlay.flakes
            while len(flakes) < snow_target:
                flakes.append([rng.random(), rng.random(), rng.uniform(0.65, 1.75), rng.choice([2, 3, 4, 5, 6, 8, 9]), rng.uniform(0, 6.28), rng.randint(75, 165)])
            if len(flakes) > snow_target:
                del flakes[snow_target:]
            self.side_overlay.update()

    def _update_tree_console_visibility(self):
        if not hasattr(self, "tree_console"):
            return
        from PyQt6.QtGui import QRegion
        is_ny = (self.progress_mgr.get_settings().get("ui_theme") == "new_year")
        on_catalog = (hasattr(self, "stack") and self.stack.currentIndex() == 0)
        scroll_val = 0
        if hasattr(self, "catalog_screen"):
            from PyQt6.QtWidgets import QScrollArea
            for _sa in self.catalog_screen.findChildren(QScrollArea):
                scroll_val = max(scroll_val, _sa.verticalScrollBar().value())
        if is_ny and on_catalog and self.width() >= 1440:
            base_y = max(160, (self.height() + 95 - self.tree_console.height()) // 2)
            curr_y = base_y - scroll_val
            top_boundary = 148
            if curr_y + self.tree_console.height() <= top_boundary:
                self.tree_console.hide()
                return
            self.tree_console.move(14, curr_y)
            clip_top = max(0, top_boundary - curr_y)
            self.tree_console.setMask(QRegion(0, clip_top, self.tree_console.width(), self.tree_console.height() - clip_top))
            self.tree_console.show()
            self.tree_console.raise_()
            if hasattr(self, "snowman_widget"):
                sm_y = base_y + 70 - scroll_val
                if sm_y + self.snowman_widget.height() <= top_boundary:
                    self.snowman_widget.hide()
                else:
                    self.snowman_widget.move(self.width() - self.snowman_widget.width() - 28, sm_y)
                    sm_clip = max(0, top_boundary - sm_y)
                    self.snowman_widget.setMask(QRegion(0, sm_clip, self.snowman_widget.width(), self.snowman_widget.height() - sm_clip))
                    self.snowman_widget.show()
                    self.snowman_widget.raise_()
        else:
            self.tree_console.clearMask()
            self.tree_console.hide()
            if hasattr(self, "snowman_widget"):
                self.snowman_widget.clearMask()
                self.snowman_widget.hide()


    def eventFilter(self, obj, event):
        from PyQt6.QtCore import QEvent
        import time
        if event.type() == QEvent.Type.KeyRelease and not event.isAutoRepeat():
            if hasattr(self, "stack") and self.stack.currentIndex() == 0:
                k = event.key()
                if k in (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_Left, Qt.Key.Key_Right):
                    now = time.time()
                    if now - getattr(self, "_konami_last_t", 0.0) > 0.04:
                        self._konami_last_t = now
                        seq = getattr(self, "_konami_buf", [])
                        seq.append(k)
                        seq = seq[-8:]
                        self._konami_buf = seq
                        if seq == [
                            Qt.Key.Key_Up, Qt.Key.Key_Up,
                            Qt.Key.Key_Down, Qt.Key.Key_Down,
                            Qt.Key.Key_Left, Qt.Key.Key_Right,
                            Qt.Key.Key_Left, Qt.Key.Key_Right,
                        ]:
                            self._konami_buf = []
                            self._trigger_easter_egg("easter_konami", "ЧИТ-КОД КОНАМИ АКТИВИРОВАН! Открыт секретный титул «ЛЕГЕНДА КОНАМИ»!")
        if event.type() in (QEvent.Type.Wheel, QEvent.Type.MouseMove, QEvent.Type.MouseButtonRelease, QEvent.Type.KeyRelease):
            if hasattr(self, "stack") and self.stack.currentIndex() == 0:
                if hasattr(self, "tree_console") and not self.tree_console.underMouse():
                    QTimer.singleShot(0, self._update_tree_console_visibility)
        return super().eventFilter(obj, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "side_overlay"):
            self.side_overlay.setGeometry(self.rect())
            self.side_overlay.raise_()
        self._update_tree_console_visibility()


    def _on_logo_clicked(self, event):
        import time
        now = time.time()
        last = getattr(self, "_logo_last_click", 0.0)
        cnt = getattr(self, "_logo_click_cnt", 0)
        cnt = (cnt + 1) if (now - last) < 1.2 else 1
        self._logo_last_click = now
        self._logo_click_cnt = cnt
        if cnt == 7:
            self._logo_click_cnt = 0
            self._trigger_easter_egg("easter_logo", "СЕКРЕТ НАЙДЕН: Тайный клуб создателя WinChess (blxckblu3) открыт!")
        self.go_back_to_catalog()

    def _trigger_easter_egg(self, flag_key, message):
        self.progress_mgr.data[flag_key] = True
        if flag_key == "easter_konami":
            self.progress_mgr.data["active_title"] = "ЛЕГЕНДА КОНАМИ"
        self.progress_mgr.save()
        self.update_header_title()

        if not hasattr(self, "_easter_toast"):
            self._easter_toast = QLabel(self)
            self._easter_toast.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._easter_toast.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:0.5 #f59e0b, stop:1 #ec4899);"
                "color: #ffffff; font-size: 14px; font-weight: 900; border: 2px solid #fef08a;"
                "border-radius: 12px; padding: 12px 22px;"
            )
        self._easter_toast.setText(message)
        self._easter_toast.adjustSize()
        tx = max(20, (self.width() - self._easter_toast.width()) // 2)
        self._easter_toast.move(tx, 76)
        self._easter_toast.show()
        self._easter_toast.raise_()
        QTimer.singleShot(4200, self._easter_toast.hide)

    def keyPressEvent(self, event):
        if hasattr(self, "stack") and self.stack.currentIndex() == 0:
            seq = getattr(self, "_konami_buf", [])
            seq.append(event.key())
            seq = seq[-8:]
            self._konami_buf = seq
            target = [
                Qt.Key.Key_Up, Qt.Key.Key_Up,
                Qt.Key.Key_Down, Qt.Key.Key_Down,
                Qt.Key.Key_Left, Qt.Key.Key_Right,
                Qt.Key.Key_Left, Qt.Key.Key_Right,
            ]
            if seq == target:
                self._konami_buf = []
                self._trigger_easter_egg("easter_konami", "ЧИТ-КОД КОНАМИ АКТИВИРОВАН! Открыт секретный титул «ЛЕГЕНДА КОНАМИ»!")
        super().keyPressEvent(event)

    def setup_header(self):
        header = QWidget()
        header.setObjectName("MainHeader")
        header.setFixedHeight(60)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 0, 24, 0)

        logo_box = QWidget()
        logo_box.setStyleSheet("background: transparent; border: none;")
        logo_box.setCursor(Qt.CursorShape.PointingHandCursor)
        logo_box.mousePressEvent = self._on_logo_clicked
        logo_lay = QHBoxLayout(logo_box)
        logo_lay.setContentsMargins(0, 0, 0, 0)
        logo_lay.setSpacing(8)

        self.logo_icon = QLabel()
        self.logo_icon.setStyleSheet("background: transparent; border: none;")
        self.logo_icon.setPixmap(get_svg_icon("crown", THEME["accent"], 22).pixmap(22, 22))

        logo = QLabel("WinChess")
        logo.setObjectName("HeaderLogo")

        logo_lay.addWidget(self.logo_icon)
        logo_lay.addWidget(logo)
        self.logo_label = logo

        logo.setObjectName("HeaderLogo")
        logo.setCursor(Qt.CursorShape.PointingHandCursor)
        logo.mousePressEvent = lambda e: self.go_back_to_catalog()

        settings_btn = QPushButton(" Настройки")
        settings_btn.setIcon(get_svg_icon("settings", THEME["accent"], 17))
        settings_btn.setIconSize(QSize(17, 17))

        settings_btn.setObjectName("HeaderSettingsBtn")
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.clicked.connect(self.open_settings)

        self.header = header
        self.logo_label = logo
        self.settings_btn = settings_btn

        self.title_badge = QLabel("Новичок")
        self.title_badge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_badge.mousePressEvent = lambda e: self.open_achievements()

        self.ach_btn = QPushButton(" Достижения")
        self.ach_btn.setIcon(get_svg_icon("trophy", THEME["accent"], 17))
        self.ach_btn.setIconSize(QSize(17, 17))
        self.ach_btn.setObjectName("HeaderAchBtn")
        self.ach_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.ach_btn.clicked.connect(self.open_achievements)

        layout.addWidget(logo_box)
        layout.addSpacing(12)
        layout.addWidget(self.title_badge)
        layout.addStretch()
        layout.addWidget(self.ach_btn)
        layout.addSpacing(10)
        settings_btn.enterEvent = lambda e: settings_btn.setIcon(
            get_svg_icon(
                "settings",
                "#e879f9" if self.progress_mgr.get_settings().get("ui_theme") == "neon" else "#ffffff",
                17,
            )
        )

        def on_settings_enter(e):
            is_neon = self.progress_mgr.get_settings().get("ui_theme") == "neon"
            settings_btn.setIcon(get_svg_icon("settings", "#e879f9" if is_neon else "#ffffff", 17))
            QPushButton.enterEvent(settings_btn, e)

        def on_settings_leave(e):
            is_neon = self.progress_mgr.get_settings().get("ui_theme") == "neon"
            settings_btn.setIcon(get_svg_icon("settings", "#00f5d4" if is_neon else THEME["accent"], 17))
            QPushButton.leaveEvent(settings_btn, e)

        settings_btn.enterEvent = on_settings_enter
        settings_btn.leaveEvent = on_settings_leave

        layout.addWidget(settings_btn)
        self.main_layout.addWidget(header)
        self.garland_bar = NewYearGarlandBar(self)
        self.garland_bar.hide()
        self.main_layout.addWidget(self.garland_bar)
        self.side_overlay = NewYearSideOverlay(self)
        self.side_overlay.setGeometry(self.rect())
        self.side_overlay.hide()
        self.tree_console = NewYearTreeConsole(self._apply_garland_mode, self)
        self.tree_console.move(38, 115)
        self.tree_console.hide()
        self.snowman_widget = NewYearSnowmanWidget(self)
        self.snowman_widget.hide()


    def open_topic(self, topic):
        self.current_topic = topic
        if topic.get("id") == "sparring_choose_opening":
            self.catalog_screen.sparring_picker_mode = True
            self.catalog_screen.sparring_picker_side = None
            self.catalog_screen.refresh()
            return
        if topic.get("section") == "sparring" and topic.get("tasks"):
            import random
            self.board_screen.back_btn.setText("← Назад в спарринг")
            self.open_task(random.choice(topic["tasks"]))
            return
        self.board_screen.back_btn.setText("← Назад к задачам")
        self.topic_screen.load_topic(topic)
        self.stack.setCurrentIndex(1); self._update_tree_console_visibility()

    def open_task(self, task):
        self.current_task = task
        self.board_screen.load_task(self.current_topic, task)
        self.stack.setCurrentIndex(2)
        self._update_tree_console_visibility()

    def open_settings(self):
        self.settings_screen.refresh()
        self.stack.setCurrentIndex(3); self._update_tree_console_visibility()

    def open_achievements(self):
        self.achievements_screen.refresh()
        self.stack.setCurrentIndex(4); self._update_tree_console_visibility()

    def update_header_title(self):
        if not hasattr(self, "title_badge"):
            return
        t_name, t_col, is_sp = get_current_title_info(self.progress_mgr)
        self.title_badge.setText(t_name)
        if is_sp and t_name == "СОЗДАТЕЛЬ":
            self.title_badge.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7e22ce, stop:0.5 #e879f9, stop:1 #ec4899);"
                "color: #ffffff; font-weight: 900; font-size: 12px; border-radius: 7px; padding: 4px 10px; border: 1px solid #f5d0fe;"
            )
        elif is_sp:
            self.title_badge.setStyleSheet(
                "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #b45309, stop:0.5 #f59e0b, stop:1 #d97706);"
                "color: #ffffff; font-weight: 900; font-size: 12px; border-radius: 7px; padding: 4px 10px; border: 1px solid #fde68a;"
            )
        else:
            self.title_badge.setStyleSheet(
                f"background: {THEME['card_bg']}; color: {t_col}; font-weight: 800; font-size: 12px; "
                f"border: 1px solid {t_col}; border-radius: 7px; padding: 4px 10px;"
            )
        if hasattr(self, "ach_btn"):
            achs = get_achievements_list(self.progress_mgr)
            done = sum(1 for a in achs if a["unlocked"])
            self.ach_btn.setText(f" Достижения ({done}/{len(achs)})")
            self.ach_btn.setIcon(get_svg_icon("trophy", THEME["accent"], 17))
            self.ach_btn.setStyleSheet(
                f"#HeaderAchBtn {{ background-color: {THEME['card_bg']}; color: {THEME['text_main']}; "
                f"font-size: 14px; font-weight: bold; border: 1px solid {THEME['border']}; "
                "border-radius: 8px; padding: 8px 14px; } "
                f"#HeaderAchBtn:hover {{ border-color: {THEME['accent']}; color: {THEME['accent']}; }}"
            )

    def go_back_to_catalog(self):
        self.update_header_title()
        self.catalog_screen.refresh()
        self.stack.setCurrentIndex(0); self._update_tree_console_visibility()

    def go_back_to_topic(self):
        if self.current_topic and self.current_topic.get("section") == "sparring":
            self.go_back_to_catalog()
            return
        self.topic_screen.load_topic(self.current_topic)
        self.stack.setCurrentIndex(1); self._update_tree_console_visibility()

    def next_task(self):
        if self.current_topic and self.current_topic.get("section") == "sparring" and self.current_topic.get("tasks"):
            import random
            pool = [t for t in self.current_topic["tasks"] if t is not self.current_task] or self.current_topic["tasks"]
            self.open_task(random.choice(pool))
            return
        if not self.current_topic or not self.current_task:
            return
        tasks = self.current_topic["tasks"]
        idx = next((i for i, t in enumerate(tasks) if t["id"] == self.current_task["id"]), -1)
        if idx != -1 and idx + 1 < len(tasks):
            self.open_task(tasks[idx + 1])
        else:
            self.go_back_to_topic()

    def apply_live_theme(self):
        self.update_header_title()
        settings = self.progress_mgr.get_settings()
        ui_t = settings.get("ui_theme", "light")
        is_rgb_mode = (ui_t == "neon")
        is_ny_mode = (ui_t == "new_year")
        if hasattr(self, "garland_bar"):
            self.garland_bar.set_active(is_ny_mode)
        if hasattr(self, "side_overlay"):
            self.side_overlay.setGeometry(self.rect())
            self.side_overlay.setVisible(is_ny_mode)
            self.side_overlay.raise_()
        self._update_tree_console_visibility()

        logo_ic_name = "tree" if is_ny_mode else "crown"
        logo_ic_col = "#22c55e" if is_ny_mode else ("#e879f9" if is_rgb_mode else THEME["accent"])
        self.logo_icon.setPixmap(get_svg_icon(logo_ic_name, logo_ic_col, 22).pixmap(22, 22))
        self.setStyleSheet(f"QMainWindow {{ background-color: {THEME['bg']}; }}")
        self.central_widget.setStyleSheet("background: transparent;" if is_ny_mode else f"background-color: {THEME['bg']};")

        if is_rgb_mode:
            rgb_border_css = (
                "border-width: 2px; border-style: solid; "
                "border-top-color: #ff0055; border-right-color: #00f5d4; "
                "border-bottom-color: #22c55e; border-left-color: #a855f7;"
            )
            self.header.setStyleSheet("""
                #MainHeader {
                    background-color: #0d0a1a;
                    border: none;
                    border-bottom: 2px solid #a855f7;
                }
            """)
            self.logo_label.setStyleSheet("""
                #HeaderLogo {
                    font-size: 22px;
                    font-weight: 900;
                    background: transparent;
                    border: none;
                    color: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #ff0055,
                        stop:0.25 #facc15,
                        stop:0.5 #22c55e,
                        stop:0.75 #00f5d4,
                        stop:1 #e879f9
                    );
                }
            """)
            self.settings_btn.setStyleSheet(f"""
                #HeaderSettingsBtn {{
                    background-color: #16102b;
                    color: #f5f3ff;
                    font-size: 14px;
                    font-weight: bold;
                    {rgb_border_css}
                    border-radius: 8px;
                    padding: 8px 16px;
                }}
                #HeaderSettingsBtn:hover {{
                    background-color: #281a4d;
                }}
            """)
        elif is_ny_mode:
            ny_border_css = (
                "border-width: 2px; border-style: solid; "
                "border-top-color: #ef4444; border-right-color: #facc15; "
                "border-bottom-color: #22c55e; border-left-color: #38bdf8;"
            )
            self.header.setStyleSheet("""
                #MainHeader {
                    background-color: #102119;
                    border: none;
                }
            """)
            self.logo_label.setStyleSheet("""
                #HeaderLogo {
                    font-size: 22px;
                    font-weight: 900;
                    background: transparent;
                    border: none;
                    color: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #ef4444,
                        stop:0.35 #ffffff,
                        stop:0.65 #facc15,
                        stop:1 #22c55e
                    );
                }
            """)
            self.settings_btn.setStyleSheet(f"""
                #HeaderSettingsBtn {{
                    background-color: #162b21;
                    color: #fefce8;
                    font-size: 14px;
                    font-weight: bold;
                    {ny_border_css}
                    border-radius: 8px;
                    padding: 8px 16px;
                }}
                #HeaderSettingsBtn:hover {{
                    background-color: #1f3d2e;
                }}
            """)
            if hasattr(self, "ach_btn"):
                self.ach_btn.setStyleSheet(f"""
                    #HeaderAchBtn {{
                        background-color: #162b21;
                        color: #fefce8;
                        font-size: 14px;
                        font-weight: bold;
                        {ny_border_css}
                        border-radius: 8px;
                        padding: 8px 14px;
                    }}
                    #HeaderAchBtn:hover {{
                        background-color: #1f3d2e;
                    }}
                """)
        else:
            # Полный чистый сброс шапки, логотипа и кнопки для всех не-RGB тем
            self.header.setStyleSheet(f"""
                #MainHeader {{
                    background-color: {THEME['card_bg']};
                    border: none;
                    border-bottom: 1px solid {THEME['border']};
                }}
            """)
            self.logo_label.setStyleSheet(f"""
                #HeaderLogo {{
                    font-size: 20px;
                    font-weight: bold;
                    color: {THEME['text_main']};
                    background: transparent;
                    border: none;
                }}
            """)
            self.settings_btn.setStyleSheet(f"""
                #HeaderSettingsBtn {{
                    background-color: {THEME['accent_light']};
                    color: {THEME['accent']};
                    font-size: 14px;
                    font-weight: 600;
                    border: 1px solid {THEME['border']};
                    border-radius: 8px;
                    padding: 8px 16px;
                }}
                #HeaderSettingsBtn:hover {{
                    background-color: {THEME['accent']};
                    color: #ffffff;
                }}
            """)
        # Динамическая перекраска векторной шестерёнки под любую активную тему
        gear_color = "#00f5d4" if is_rgb_mode else THEME["accent"]
        self.settings_btn.setIcon(get_svg_icon("settings", gear_color, 17))
        self.settings_btn.setIconSize(QSize(17, 17))


        QApplication.instance().setStyleSheet(f"""
            QWidget {{
                font-family: 'Segoe UI', Arial, sans-serif;
            }}
            QLabel {{
                color: {THEME['text_main']};
                background: transparent;
                border: none;
            }}
        """)

        self.catalog_screen.refresh()
        self.board_screen.board_widget.update()
        self.board_screen.refresh_theme()




if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet(f"""
        QWidget {{
            font-family: 'Segoe UI', Arial, sans-serif;
        }}
        QLabel {{
            color: {THEME['text_main']} !important;
            background: transparent;
        }}
    """)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

