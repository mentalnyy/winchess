import random
import copy
import os
import math
import time
import sys
from PyQt6.QtWidgets import QWidget, QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QSizePolicy
from PyQt6.QtCore import Qt, QTimer, QRectF, QPointF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF
from models import THEME, get_available_svg_boards
from PyQt6.QtSvg import QSvgRenderer
from models import get_available_piece_sets
from sound_manager import play_chess_sound

if sys.platform == 'win32':
        
        def play_sound(kind="move"):
            play_chess_sound(kind)



class PromotionDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setWindowTitle("Превращение")
        self.setFixedSize(300, 120)
        self.setStyleSheet(f"background-color: {THEME['card_bg']}; border-radius: 12px;")
        self.selected_piece = None
        
        
        layout = QVBoxLayout(self)
        label = QLabel("Выберите фигуру:")
        label.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {THEME['text_main']};")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(label)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        pieces = [("Ферзь", "♕", "Q"), ("Ладья", "♖", "R"), ("Слон", "♗", "B"), ("Конь", "♘", "N")]
        for name, icon, code in pieces:
            btn = QPushButton(f"{icon}\n{name}")
            btn.setStyleSheet(f"""
                QPushButton {{
                    background: {THEME['bg']}; border: 1px solid {THEME['border']};
                    border-radius: 8px; padding: 8px; font-size: 20px;
                    color: {THEME['text_main']}; font-weight: bold;
                }}
                QPushButton:hover {{ border-color: {THEME['accent']}; color: {THEME['accent']}; }}
            """)
            btn.clicked.connect(lambda checked, c=code: self.select_piece(c))
            btn_layout.addWidget(btn)
        layout.addLayout(btn_layout)

    def select_piece(self, code):
        self.selected_piece = code
        self.accept()


class ChessBoardWidget(QWidget):
    def __init__(self, on_win_callback=None, on_lose_callback=None, on_move_made=None, parent=None):
        super().__init__(parent)
        self._svg_cache = {}
        
        # --- ДЕЛАЕМ ДОСКУ АДАПТИВНОЙ ---
        self.setMinimumSize(400, 400)
        self.setMaximumSize(1000, 1000)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        self.on_win_callback = on_win_callback
        self.on_lose_callback = on_lose_callback
        self.on_move_made = on_move_made
        
        self.player_color = "white"   # по умолчанию играем за белых
        self.is_flipped = False        # по умолчанию доска не перевёрнута        
        
        self.start_pos = (7, 0)
        self.pieces = []
        self.enemies = []
        self.selected_piece_idx = None
        self.user_circles = set()
        self.user_arrows = set()
        self._hint_stage = 0
        self.rmb_start = None
        self.end_badge = None
        self.badge_scale = 0.0
        self.end_badge = None
        self.badge_scale = 0.0
        self.badge_timer = QTimer(self)
        self.confetti_particles = []
        self.confetti_timer = QTimer(self)
        self.confetti_timer.timeout.connect(self._update_confetti)
        self.badge_timer.setInterval(16)
        self.badge_timer.timeout.connect(self.update_badge_anim)



        self.stars = []
        self.collected = []
        self.moves = 0
        self.max_moves = 3
        self.is_finished = False
        self.is_lost = False
        self.en_passant = False
        
        if hasattr(self, 'timer'):
            self.timer.stop()
        self.anim_progress = 1.0
        self.anim_start = (7, 0)
        self.anim_end = (7, 0)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.setInterval(16)

        self.flash_cell = None
        self.flash_timer = QTimer(self)
        self.flash_timer.setSingleShot(True)
        self.flash_timer.timeout.connect(self.clear_flash)
        
    def to_screen(self, r, c):
        """Переводит логические координаты доски (0..7) в экранные с учётом переворота."""
        if getattr(self, "is_flipped", False):
            return 7 - r, 7 - c
        return r, c


    def set_task(self, start, stars, max_moves, piece_type="R", extra_pieces=None, enemies=None, en_passant=False, setup=None, script=None, end_badge=None, player_color="white", flipped=False):
        self.player_color = player_color
        self.is_flipped = flipped or (player_color == "black")


        if setup is not None:
            self.pieces = []
            for p in setup:
                self.pieces.append({"type": p["type"], "color": p["color"], "pos": p["pos"]})
            self.is_finished = True
            self.stars = []
            self.collected = []
            self.max_moves = 0
            self.moves = 0
        else:
            self.pieces = [{"type": piece_type, "color": self.player_color, "pos": start}]
            if extra_pieces:
                for ep in extra_pieces:
                    self.pieces.append({"type": ep["type"], "color": ep.get("color", "black"), "pos": ep["pos"]})
            self.stars = list(stars)
            self.collected = []
            self.moves = 0
            self.max_moves = max_moves
            self.is_finished = False

        self.enemies = list(enemies) if enemies else []
        self.en_passant = en_passant
        self.selected_piece_idx = None
        self.is_lost = False
        self.anim_progress = 1.0
        self.flash_cell = None
        self.script = list(script) if script else []
        self.script_step = 0
        self.last_moved_sq = None
        self._showing_aim_pause = False
        self.history = []
        self.history_idx = -1
        self._record_history()
        in_openings = False
        curr_w = self.parent()
        while curr_w is not None:
            if getattr(curr_w, "current_topic", None) and curr_w.current_topic.get("section") == "openings":
                in_openings = True
                break
            curr_w = curr_w.parent()
        self.show_coach_arrow = in_openings and any('comment' in s for s in self.script)
        self._memory_round_pending = self.show_coach_arrow
        in_sparring = False
        cw = self.parent()
        while cw is not None:
            if getattr(cw, "current_topic", None) and cw.current_topic.get("section") == "sparring":
                in_sparring = True
                break
            cw = cw.parent()
        self.bot_freeplay_mode = in_sparring
        self._bot_thinking = False
        self._sparring_uci_hist = list()
        self._sparring_bot_phase = False
        if player_color == "black" and extra_pieces:
            em = {tuple(p["pos"]): (p["color"], p["type"]) for p in extra_pieces}
            if em.get((4, 4)) == ("white", "P") and (6, 4) not in em:
                self._sparring_uci_hist.append("e2e4")
            elif em.get((4, 3)) == ("white", "P") and (6, 3) not in em:
                self._sparring_uci_hist.append("d2d4")
        self._last_task_args = (start, stars, max_moves, piece_type, extra_pieces, enemies, en_passant, setup, script, end_badge, player_color, flipped)
        self.task_end_badge = end_badge
        self.user_circles = set()
        self.user_arrows = set()
        self.rmb_start = None
        self.end_badge = None
        self.badge_scale = 0.0
        if hasattr(self, "badge_timer"):
         self.badge_timer.stop()
        self.confetti_particles = []
        if hasattr(self, "confetti_timer"):
            self.confetti_timer.stop()
        self.update()




    def _start_memory_round(self):
        if not getattr(self, "_last_task_args", None):
            return
        self.set_task(*self._last_task_args)
        self.show_coach_arrow = False
        self._memory_round_pending = False
        curr = self.parent()
        while curr is not None:
            if hasattr(curr, "rule_label"):
                curr.rule_label.setText(
                    "🎯 Отлично! Раунд 1 со стрелками пройден.\n\n"
                    "Теперь повторите этот же вариант самостоятельно по памяти без стрелок!"
                )
                break
            curr = curr.parent()
        self.update()


    def request_hint(self):
        """1-й клик: жёлтый кружок на нужной фигуре. 2-й клик: зелёная стрелка хода."""
        if self.is_finished or self.is_lost:
            return
        move_pair = None
        if getattr(self, "bot_freeplay_mode", False):
            my_col = getattr(self, "player_color", "white")
            if not getattr(self, "_sparring_bot_phase", False) and hasattr(self, "_cached_op_trees"):
                FILES_H = "abcdefgh"
                cur_th = None
                cw_h = self.parent()
                while cw_h is not None:
                    if getattr(cw_h, "current_topic", None):
                        cur_th = cw_h.current_topic
                        break
                    cw_h = cw_h.parent()
                tk_h = cur_th.get("id", "all") if cur_th else "all"
                tr = self._cached_op_trees.get(tk_h) or next(iter(self._cached_op_trees.values()), {})
                from sparring_engine import board_signature as _bsig3
                bmap_h = {tuple(p["pos"]): (p["color"], p["type"]) for p in self.pieces}
                opts = tr.get(_bsig3(bmap_h), [])
                if opts:
                    u = opts[0][0]
                    move_pair = ((8 - int(u[1]), FILES_H.index(u[0])), (8 - int(u[3]), FILES_H.index(u[2])))
            if not move_pair:
                from sparring_engine import find_bot_move
                bm = find_bot_move(self.pieces, my_col, depth=2)
                if bm:
                    move_pair = (tuple(bm[0]), tuple(bm[1]))
        elif self.script and self.script_step < len(self.script):
            st = self.script[self.script_step]
            move_pair = (tuple(st["from"]), tuple(st["to"]))
        elif getattr(self, "stars", None):
            star_sq = tuple(self.stars[0])
            for p in self.pieces:
                if p["color"] == getattr(self, "player_color", "white"):
                    sr, sc = tuple(p["pos"])
                    if self.is_legal_move(p, sr, sc, star_sq[0], star_sq[1]):
                        move_pair = ((sr, sc), star_sq)
                        break
        if not move_pair:
            return
        src, dst = move_pair
        stage = getattr(self, "_hint_stage", 0)
        if stage == 0:
            self.user_circles.clear()
            self.user_arrows.clear()
            self.user_circles.add((src, "yellow"))
            self._hint_stage = 1
        else:
            self.user_circles.add((src, "yellow"))
            self.user_arrows.add((src, dst, "green"))
            self._hint_stage = 2
        self.update()

    def _record_history(self):
        snap = {
            "pieces": copy.deepcopy(self.pieces),
            "enemies": list(getattr(self, "enemies", [])),
            "collected": list(getattr(self, "collected", [])),
            "moves": self.moves,
            "script_step": self.script_step,
            "is_finished": self.is_finished,
            "is_lost": self.is_lost,
        }
        if self.history_idx < len(self.history) - 1:
            self.history = self.history[: self.history_idx + 1]
        self._hint_stage = 0
        self.history.append(snap)
        self.history_idx = len(self.history) - 1

    def _restore_history(self, idx):
        if not (0 <= idx < len(self.history)):
            return
        self.history_idx = idx
        snap = self.history[idx]
        self.pieces = copy.deepcopy(snap["pieces"])
        self.enemies = list(snap["enemies"])
        self.collected = list(snap["collected"])
        self.moves = snap["moves"]
        self.script_step = snap["script_step"]
        self.is_finished = snap["is_finished"]
        self.is_lost = snap["is_lost"]
        self.selected_piece_idx = None
        self.last_moved_sq = None
        self.anim_progress = 1.0
        if self.on_move_made:
            self.on_move_made(self.moves)
        self.update()

    def step_back(self):
        if getattr(self, "history_idx", 0) > 0:
            self._restore_history(self.history_idx - 1)

    def step_forward(self):
        if getattr(self, "history_idx", -1) < len(getattr(self, "history", [])) - 1:
            self._restore_history(self.history_idx + 1)

    def play_qa_next_step(self):
        if self.is_finished:
            if getattr(self, "on_qa_next_task", None):
                self.on_qa_next_task()
            return
        if self.is_lost or getattr(self, "_showing_aim_pause", False):
            return
        if not self.script or self.script_step >= len(self.script):
            return
        st = self.script[self.script_step]
        sr, sc = tuple(st["from"])
        er, ec = tuple(st["to"])
        cell_size = min(self.width(), self.height()) // 8
        if cell_size <= 0:
            return
        dr1, dc1 = (7 - sr, 7 - sc) if getattr(self, "is_flipped", False) else (sr, sc)
        dr2, dc2 = (7 - er, 7 - ec) if getattr(self, "is_flipped", False) else (er, ec)
        from PyQt6.QtCore import QEvent, QPointF
        from PyQt6.QtGui import QMouseEvent
        p1 = QPointF((dc1 + 0.5) * cell_size, (dr1 + 0.5) * cell_size)
        p2 = QPointF((dc2 + 0.5) * cell_size, (dr2 + 0.5) * cell_size)
        ev1 = QMouseEvent(QEvent.Type.MouseButtonPress, p1, p1, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        ev2 = QMouseEvent(QEvent.Type.MouseButtonPress, p2, p2, Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
        self.mousePressEvent(ev1)
        self.mousePressEvent(ev2)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Left:
            self.step_back()
        elif event.key() == Qt.Key.Key_Right:
            self.step_forward()
        elif event.key() == Qt.Key.Key_F5:
            for _ in range(25):
                if self.is_finished:
                    break
                self.play_qa_next_step()
        elif event.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.play_qa_next_step()
        else:
            super().keyPressEvent(event)

    def _get_coach_aim_overlays(self):
        circles = []
        arrows = []
        if not getattr(self, "show_coach_arrow", False) or not getattr(self, "last_moved_sq", None):
            return circles, arrows
        if self.is_lost:
            return circles, arrows

        er, ec = tuple(self.last_moved_sq)
        mover = None
        for p in self.pieces:
            if tuple(p["pos"]) == (er, ec):
                mover = p
                break
        if not mover:
            return circles, arrows

        pt = mover["type"]
        col = mover["color"]
        opp = "black" if col == "white" else "white"
        occ = {tuple(p["pos"]): (p["color"], p["type"]) for p in self.pieces}

        def in_b(r, c):
            return 0 <= r < 8 and 0 <= c < 8

        attacks = []
        if pt == "P":
            dr = -1 if col == "white" else 1
            for dc in (-1, 1):
                if in_b(er + dr, ec + dc):
                    attacks.append((er + dr, ec + dc))
        elif pt == "N":
            for dr, dc in [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]:
                if in_b(er + dr, ec + dc):
                    attacks.append((er + dr, ec + dc))
        elif pt in ("B", "R", "Q"):
            dirs = []
            if pt in ("B", "Q"):
                dirs += [(-1, -1), (-1, 1), (1, -1), (1, 1)]
            if pt in ("R", "Q"):
                dirs += [(-1, 0), (1, 0), (0, -1), (0, 1)]
            for dr, dc in dirs:
                nr, nc = er + dr, ec + dc
                while in_b(nr, nc):
                    attacks.append((nr, nc))
                    if (nr, nc) in occ:
                        break
                    nr += dr
                    nc += dc

        center_sqs = {(3, 3), (3, 4), (4, 3), (4, 4)}
        weak_f_sqs = {(1, 5), (6, 5)}

        for sq in attacks:
            if sq in occ:
                t_col, _ = occ[sq]
                if t_col == opp:
                    circles.append((sq, "red"))
                    arrows.append(((er, ec), sq, "red"))
                elif sq in center_sqs:
                    circles.append((sq, "blue"))
                    arrows.append(((er, ec), sq, "blue"))
            else:
                if sq in center_sqs or sq in weak_f_sqs:
                    circles.append((sq, "yellow"))
                    arrows.append(((er, ec), sq, "yellow"))

        return circles, arrows

    def trigger_victory_confetti(self):
        w = max(320, self.width())
        h = max(320, self.height())
        palette = ["#10b981", "#38bdf8", "#f59e0b", "#e879f9", "#22c55e", "#facc15"]
        self.confetti_particles = []
        for _ in range(75):
            self.confetti_particles.append({
                "x": w * 0.5 + random.uniform(-w * 0.28, w * 0.28),
                "y": h * 0.45 + random.uniform(-h * 0.15, h * 0.15),
                "vx": random.uniform(-7.0, 7.0),
                "vy": random.uniform(-11.0, -3.8),
                "size": random.uniform(6, 13),
                "angle": random.uniform(0, 360),
                "v_angle": random.uniform(-12, 12),
                "color": random.choice(palette),
                "alpha": 255,
            })
        self.confetti_timer.start(16)

    def _update_confetti(self):
        if not self.confetti_particles:
            self.confetti_timer.stop()
            return
        alive = []
        for pt in self.confetti_particles:
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["vy"] += 0.34
            pt["vx"] *= 0.985
            pt["angle"] += pt["v_angle"]
            pt["alpha"] -= 4.0
            if pt["alpha"] > 0:
                alive.append(pt)
        self.confetti_particles = alive
        if not alive:
            self.confetti_timer.stop()
        self.update()

    def _start_move_animation(self, start_pos, end_pos):
        self.anim_start = start_pos
        self.anim_end = end_pos
        self.anim_progress = 0.0
        self._anim_t0 = time.perf_counter()
        self.timer.start()

    def update_animation(self):
        t0 = getattr(self, "_anim_t0", None)
        if t0 is None:
            self.anim_progress += 0.14
        else:
            raw = min(1.0, (time.perf_counter() - t0) / 0.145)
            self.anim_progress = 1.0 - (1.0 - raw) * (1.0 - raw)
        if self.anim_progress >= 1.0:
            self.anim_progress = 1.0
            self._anim_t0 = None
            self.timer.stop()
            if self.is_finished:
                self.selected_piece_idx = None
        self.update()
        
    def trigger_end_badge(self, kind, king_pos):
        """kind: 'mate' или 'stalemate', king_pos: (kr, kc)"""
        self.end_badge = (kind, king_pos)
        self.badge_scale = 0.1
        self.badge_timer.start()
        self.update()

    def update_badge_anim(self):
        self.badge_scale += 0.12
        if self.badge_scale >= 1.0:
            self.badge_scale = 1.0
            self.badge_timer.stop()
        self.update()



    def clear_flash(self):
        self.flash_cell = None
        self.update()

    def get_piece_icon(self, p_type, color):
        mapping = {
            "P": ("♙", "♟"), "R": ("♖", "♜"), "N": ("♘", "♞"), 
            "B": ("♗", "♝"), "Q": ("♕", "♛"), "K": ("♔", "♚")
        }
        return mapping.get(p_type, ("♙", "♟"))[0 if color == "white" else 1]

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # ДИНАМИЧЕСКИЙ РАЗМЕР КЛЕТКИ
        cell_size = min(self.width(), self.height()) // 8
         
        def rc(r, c):
            return (7 - r, 7 - c) if getattr(self, "is_flipped", False) else (r, c)

     # Доска (кастомный SVG-фон из assets/boards/ или стандартная раскраска клеток)
        board_drawn_svg = False
        board_svg_id = THEME.get("board_svg", "")
        if board_svg_id:
            if not hasattr(self, "_board_svg_cache"):
                self._board_svg_cache = {}
            b_ren = self._board_svg_cache.get(board_svg_id)
            if b_ren is None:
                for b_item in get_available_svg_boards():
                    if b_item["id"] == board_svg_id:
                        b_ren = QSvgRenderer(b_item["path"])
                        self._board_svg_cache[board_svg_id] = b_ren
                        break
            if b_ren and b_ren.isValid():
                b_ren.render(painter, QRectF(0, 0, cell_size * 8, cell_size * 8))
                board_drawn_svg = True

        if not board_drawn_svg:
            for r in range(8):
                for c in range(8):
                    color = QColor(THEME["board_light"]) if (r + c) % 2 == 0 else QColor(THEME["board_dark"])
                    painter.fillRect(int(c * cell_size), int(r * cell_size), int(cell_size + 1), int(cell_size + 1), color)

        _coord_dark_col = QColor(THEME.get("board_dark", "#1e293b"))
        is_dark_board = (_coord_dark_col.lightness() < 95) or bool(THEME.get("board_svg"))

        coord_font = QFont("Segoe UI", max(9, int(cell_size * 0.14)), QFont.Weight.Bold)
        painter.setFont(coord_font)

        for c in range(8):
            real_c = 7 - c if getattr(self, "is_flipped", False) else c
            is_light_sq = ((7 + c) % 2 == 0)
            tx = int(c * cell_size + cell_size - cell_size * 0.20)
            ty = int(8 * cell_size - 6)
            label = chr(97 + real_c)
            if is_dark_board:
                painter.setPen(QColor(0, 0, 0, 230))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    painter.drawText(tx + dx, ty + dy, label)
                painter.setPen(QColor("#00f5d4" if is_light_sq else "#f5d0fe"))
            else:
                painter.setPen(QColor(THEME["board_dark"] if is_light_sq else THEME["board_light"]))
            painter.drawText(tx, ty, label)

        for r in range(8):
            real_r = 7 - r if getattr(self, "is_flipped", False) else r
            is_light_sq = ((r + 0) % 2 == 0)
            tx = 6
            ty = int(r * cell_size + cell_size * 0.22)
            label = str(8 - real_r)
            if is_dark_board:
                painter.setPen(QColor(0, 0, 0, 230))
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    painter.drawText(tx + dx, ty + dy, label)
                painter.setPen(QColor("#00f5d4" if is_light_sq else "#f5d0fe"))
            else:
                painter.setPen(QColor(THEME["board_dark"] if is_light_sq else THEME["board_light"]))
            painter.drawText(tx, ty, label)

        # Подсветка выбранной фигуры и доступных ходов (стиль Lichess)
        if self.selected_piece_idx is not None and not self.is_finished and not self.is_lost:
            piece = self.pieces[self.selected_piece_idx]
            sr, sc = piece["pos"]
            draw_sr, draw_sc = rc(sr, sc)
            painter.fillRect(draw_sc * cell_size, draw_sr * cell_size, cell_size, cell_size, QColor(37, 99, 235, 70))

            for r in range(8):
                for c in range(8):
                    if (r, c) != (sr, sc) and self.is_legal_move(piece, sr, sc, r, c):
                        dr, dc = rc(r, c)
                        has_enemy = any(p["color"] != piece["color"] and p["pos"] == (r, c) for p in self.pieces)
                        if has_enemy:
                            pen = QPen(QColor(37, 99, 235, 160), max(3, int(cell_size * 0.06)))
                            painter.setPen(pen)
                            painter.setBrush(Qt.BrushStyle.NoBrush)
                            margin = cell_size * 0.06
                            painter.drawEllipse(QRectF(
                                dc * cell_size + margin,
                                dr * cell_size + margin,
                                cell_size - 2 * margin,
                                cell_size - 2 * margin
                            ))
                        else:
                            painter.setBrush(QColor(37, 99, 235, 110))
                            painter.setPen(Qt.PenStyle.NoPen)
                            cx = dc * cell_size + cell_size // 2
                            cy = dr * cell_size + cell_size // 2
                            painter.drawEllipse(QPointF(cx, cy), cell_size * 0.13, cell_size * 0.13)

        # Звёзды
        painter.setFont(QFont("Segoe UI Emoji", int(cell_size * 0.4)))
        for (r, c) in self.stars:
            if (r, c) not in self.collected:
                dr, dc = rc(r, c)
                painter.setPen(QColor("#f59e0b"))
                pulse = math.sin(time.time() * 3) * 2
                font = QFont("Segoe UI Emoji", int(cell_size * 0.4 + pulse))
                painter.setFont(font)
                painter.drawText(dc * cell_size, dr * cell_size, cell_size, cell_size, 
                                 Qt.AlignmentFlag.AlignCenter, "⭐")

        # Враги
        painter.setFont(QFont("Arial", int(cell_size * 0.5)))
        for (r, c) in self.enemies:
            dr, dc = rc(r, c)
            painter.setPen(QColor("#111827"))
            painter.drawText(dc * cell_size, dr * cell_size, cell_size, cell_size, 
                             Qt.AlignmentFlag.AlignCenter, "♟")
            painter.setPen(QColor("#374151"))
            painter.drawText(dc * cell_size, dr * cell_size, cell_size, cell_size, 
                             Qt.AlignmentFlag.AlignCenter, "♟")
            
        # Красная подсветка короля под шахом
        for k_color in ("black", "white"):
            check_pos = self.is_king_in_check(k_color)
            if check_pos:
                kr, kc = rc(*check_pos)
                painter.fillRect(kc * cell_size, kr * cell_size, cell_size, cell_size, QColor(239, 68, 68, 175))

        # Фигуры (SVG-пак из настроек или классические символы Unicode)
        if not hasattr(self, "_svg_cache"):
            self._svg_cache = {}
        piece_set_id = THEME.get("piece_set", "unicode")
        available_sets = get_available_piece_sets() if piece_set_id != "unicode" else []

        painter.setFont(QFont("Arial", int(cell_size * 0.6)))
        for idx, piece in enumerate(self.pieces):
            r, c = rc(*piece["pos"])
            x = c * cell_size
            y = r * cell_size
            
            if self.anim_progress < 1.0 and tuple(piece["pos"]) == tuple(self.anim_end):
                start_r, start_c = rc(*self.anim_start)
                end_r, end_c = rc(*self.anim_end)
                curr_r = start_r + (end_r - start_r) * self.anim_progress
                curr_c = start_c + (end_c - start_c) * self.anim_progress
                x = curr_c * cell_size
                y = curr_r * cell_size

            # Отрисовка векторных SVG-фигур без фона
            if piece_set_id != "unicode":
                svg_key = f"{piece_set_id}_{piece['color']}_{piece['type']}"
                renderer = self._svg_cache.get(svg_key)
                if renderer is None:
                    prefix = "w" if piece["color"] == "white" else "b"
                    fname = f"{prefix}{piece['type']}.svg"
                    for s in available_sets:
                        if s["id"] == piece_set_id and s["path"]:
                            svg_path = os.path.join(s["path"], fname)
                            if os.path.isfile(svg_path):
                                renderer = QSvgRenderer(svg_path)
                                self._svg_cache[svg_key] = renderer
                            break
                if renderer and renderer.isValid():
                    pad = cell_size * 0.02
                    renderer.render(painter, QRectF(x + pad, y + pad, cell_size - 2 * pad, cell_size - 2 * pad))
                    continue

            icon = self.get_piece_icon(piece["type"], piece["color"])
            
            painter.setPen(QColor(THEME["border"]))
            painter.drawText(int(x + 2), int(y + 2), cell_size, cell_size, 
                             Qt.AlignmentFlag.AlignCenter, icon)
            
            if piece["color"] == "white":
                painter.setPen(QColor(THEME["text_main"])) 
                painter.drawText(int(x), int(y), cell_size, cell_size, 
                                 Qt.AlignmentFlag.AlignCenter, icon)
                painter.setFont(QFont("Arial", int(cell_size * 0.5)))
                painter.setPen(QColor("#ffffff"))
                painter.drawText(int(x), int(y), cell_size, cell_size, 
                                 Qt.AlignmentFlag.AlignCenter, icon)
            else:
                painter.setPen(QColor("#111827"))
                painter.drawText(int(x), int(y), cell_size, cell_size, 
                                 Qt.AlignmentFlag.AlignCenter, icon)
                painter.setPen(QColor("#374151"))
                painter.drawText(int(x), int(y), cell_size, cell_size, 
                                 Qt.AlignmentFlag.AlignCenter, icon)
            painter.setFont(QFont("Arial", int(cell_size * 0.6)))


        # --- Разноцветные кружки и стрелки правой кнопкой мыши (как на Lichess) ---
        coach_arrow = []
        coach_aim_circles, coach_aim_arrows = self._get_coach_aim_overlays()
        if getattr(self, "show_coach_arrow", False) and not getattr(self, "_showing_aim_pause", False) and self.script and self.script_step < len(self.script) and not self.is_finished and not self.is_lost:
            st = self.script[self.script_step]
            coach_arrow.append((tuple(st["from"]), tuple(st["to"]), "green"))
        if getattr(self, "user_circles", None) or getattr(self, "user_arrows", None) or coach_arrow or coach_aim_circles:
            palette = {
                "green": QColor(21, 120, 27, 205),
                "red": QColor(220, 38, 38, 205),
                "blue": QColor(37, 99, 235, 205),
                "yellow": QColor(234, 179, 8, 215),
            }

            # 1. Кружки
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for item in (list(self.user_circles) + coach_aim_circles):
                (raw_cr, raw_cc), color_key = item
                cr, cc = rc(raw_cr, raw_cc)
                c_val = palette.get(color_key, palette["green"])
                ring_pen = QPen(c_val, max(3, int(cell_size * 0.06)))
                painter.setPen(ring_pen)
                margin = cell_size * 0.08
                painter.drawEllipse(QRectF(
                    cc * cell_size + margin,
                    cr * cell_size + margin,
                    cell_size - 2 * margin,
                    cell_size - 2 * margin
                ))

            # 2. Стрелки с наконечником
            shaft_width = max(5, cell_size * 0.14)
            head_len = cell_size * 0.36
            head_width = cell_size * 0.34

            for item in (list(self.user_arrows) + coach_aim_arrows + coach_arrow):
                (raw_sr, raw_sc), (raw_er, raw_ec), color_key = item
                sr, sc = rc(raw_sr, raw_sc)
                er, ec = rc(raw_er, raw_ec)
                c_val = palette.get(color_key, palette["green"])
                x1 = (sc + 0.5) * cell_size
                y1 = (sr + 0.5) * cell_size
                x2 = (ec + 0.5) * cell_size
                y2 = (er + 0.5) * cell_size

                dx, dy = x2 - x1, y2 - y1
                dist = math.hypot(dx, dy)
                if dist < 1:
                    continue
                ux, uy = dx / dist, dy / dist
                px, py = -uy, ux

                sx1 = x1 + ux * (cell_size * 0.22)
                sy1 = y1 + uy * (cell_size * 0.22)
                bx = x2 - ux * head_len
                by = y2 - uy * head_len

                arrow_poly = QPolygonF([
                    QPointF(sx1 + px * shaft_width / 2, sy1 + py * shaft_width / 2),
                    QPointF(bx + px * shaft_width / 2, by + py * shaft_width / 2),
                    QPointF(bx + px * head_width / 2, by + py * head_width / 2),
                    QPointF(x2, y2),
                    QPointF(bx - px * head_width / 2, by - py * head_width / 2),
                    QPointF(bx - px * shaft_width / 2, by - py * shaft_width / 2),
                    QPointF(sx1 - px * shaft_width / 2, sy1 - py * shaft_width / 2),
                ])
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(c_val)
                painter.drawPolygon(arrow_poly)

        # Финальный бейдж мата (#) или пата (½)
        if getattr(self, "end_badge", None):
            kind, (raw_kr, raw_kc) = self.end_badge
            kr, kc = rc(raw_kr, raw_kc)
            badge_r = cell_size * 0.22
            bx = (kc + 0.82) * cell_size
            by = (kr + 0.18) * cell_size
            painter.setPen(QPen(QColor("#ffffff"), 2))
            painter.setBrush(QColor("#ef4444") if kind == "mate" else QColor("#1f2937"))
            painter.drawEllipse(QPointF(bx, by), badge_r, badge_r)
            painter.setPen(QColor("#ffffff"))
            painter.setFont(QFont("Arial", max(8, int(badge_r * 1.1)), QFont.Weight.Bold))
            painter.drawText(QRectF(bx - badge_r, by - badge_r, badge_r * 2, badge_r * 2),
            Qt.AlignmentFlag.AlignCenter, "#" if kind == "mate" else "½")

        if getattr(self, "confetti_particles", None):
            painter.save()
            painter.setPen(Qt.PenStyle.NoPen)
            for pt in self.confetti_particles:
                c = QColor(pt["color"])
                c.setAlpha(max(0, min(255, int(pt["alpha"]))))
                painter.setBrush(c)
                painter.save()
                painter.translate(pt["x"], pt["y"])
                painter.rotate(pt["angle"])
                s = pt["size"]
                painter.drawRoundedRect(QRectF(-s * 0.5, -s * 0.3, s, s * 0.6), 2, 2)
                painter.restore()
            painter.restore()

    def is_path_clear(self, start_r, start_c, end_r, end_c):
        if start_r == end_r:
            step = 1 if end_c > start_c else -1
            for c in range(start_c + step, end_c, step):
                if (start_r, c) in self.stars and (start_r, c) not in self.collected:
                    return False
        elif start_c == end_c:
            step = 1 if end_r > start_r else -1
            for r in range(start_r + step, end_r, step):
                if (r, start_c) in self.stars and (r, start_c) not in self.collected:
                    return False
        return True

    def is_legal_move(self, piece, sr, sc, r, c):
        if piece["color"] != self.player_color:
            return False
        if (sr, sc) == (r, c):
            return False
        
        p_type = piece["type"]
        color = piece["color"]

        # Нельзя ходить на клетку, где стоит своя фигура
        for other in self.pieces:
            if other is not piece and other["color"] == color and other["pos"] == (r, c):
                return False

        # Встроенная проверка свободного пути (блокирует и белых, и чёрных, и врагов, и звёзды)
        def path_free(r1, c1, r2, c2):
            occupied = {tuple(p["pos"]) for p in self.pieces}
            occupied.update(tuple(e) for e in getattr(self, "enemies", []))
            dr = 0 if r2 == r1 else (1 if r2 > r1 else -1)
            dc = 0 if c2 == c1 else (1 if c2 > c1 else -1)
            curr_r, curr_c = r1 + dr, c1 + dc
            while (curr_r, curr_c) != (r2, c2):
                if (curr_r, curr_c) in occupied:
                    return False
                if (curr_r, curr_c) in self.stars and (curr_r, curr_c) not in self.collected:
                    return False
                curr_r += dr
                curr_c += dc
            return True

        if p_type == "R":
            if sr == r or sc == c:
                return path_free(sr, sc, r, c)
            return False

        elif p_type == "P":
            diff_row = sr - r
            diff_col = abs(sc - c)
            if color == "white":
                if diff_col == 0:
                    if any(p["pos"] == (r, c) for p in self.pieces):
                        return False
                    if diff_row == 1:
                        return (r, c) not in self.stars or (r, c) in self.collected
                    if diff_row == 2 and sr == 6:
                        if any(p["pos"] == (sr - 1, sc) for p in self.pieces):
                            return False
                        if (sr - 1, sc) in self.stars and (sr - 1, sc) not in self.collected:
                            return False
                        return (r, c) not in self.stars or (r, c) in self.collected
                    return False
                if diff_row == 1 and diff_col == 1:
                    if (r, c) in self.stars and (r, c) not in self.collected:
                        return True
                    if any(p["color"] == "black" and p["pos"] == (r, c) for p in self.pieces):
                        return True
                    if (r, c) in getattr(self, "enemies", []):
                        return True
                    if self.en_passant and sr == 3:
                        has_enemy_pawn = any(
                            p["type"] == "P" and p["color"] == "black" and p["pos"] == (sr, c)
                            for p in self.pieces
                        )
                        if has_enemy_pawn:
                            return True
                return False
            else:
                # Чёрные пешки идут вниз (diff_row < 0)
                if diff_col == 0:
                    if any(p["pos"] == (r, c) for p in self.pieces):
                        return False
                    if diff_row == -1:
                        return (r, c) not in self.stars or (r, c) in self.collected
                    if diff_row == -2 and sr == 1:
                        if any(p["pos"] == (sr + 1, sc) for p in self.pieces):
                            return False
                        if (sr + 1, sc) in self.stars and (sr + 1, sc) not in self.collected:
                            return False
                        return (r, c) not in self.stars or (r, c) in self.collected
                    return False
                if diff_row == -1 and diff_col == 1:
                    if (r, c) in self.stars and (r, c) not in self.collected:
                        return True
                    if any(p["color"] == "white" and p["pos"] == (r, c) for p in self.pieces):
                        return True
                    if (r, c) in getattr(self, "enemies", []):
                        return True
                return False


        elif p_type == "B":
            if abs(sr - r) == abs(sc - c):
                return path_free(sr, sc, r, c)
            return False

        elif p_type == "N":
            return (abs(sr - r), abs(sc - c)) in [(1, 2), (2, 1)]

        elif p_type == "Q":
            if sr == r or sc == c or abs(sr - r) == abs(sc - c):
                return path_free(sr, sc, r, c)
            return False

        elif p_type == "K":
            if max(abs(sr - r), abs(sc - c)) == 1:
                return True
            home_row = 7 if color == "white" else 0
            if (sr, sc) == (home_row, 4) and r == home_row and c in (6, 2):
                rook_c = 7 if c == 6 else 0
                step = 1 if c == 6 else -1
                has_rook = any(p["type"] == "R" and p["color"] == color and p["pos"] == (home_row, rook_c) for p in self.pieces)
                if not has_rook:
                    return False
                for check_c in range(sc + step, rook_c, step):
                    if any(p["pos"] == (home_row, check_c) for p in self.pieces):
                        return False
                return True
            return False


    
    def is_king_in_check(self, king_color="black"):
        king_pos = None
        for p in self.pieces:
            if p["type"] == "K" and p["color"] == king_color:
                king_pos = p["pos"]
                break
        if not king_pos:
            return None

        kr, kc = king_pos
        
        occupied = [tuple(p["pos"]) for p in self.pieces]


        for p in self.pieces:
            if p["color"] == king_color:
                continue
            sr, sc = p["pos"]
            pt = p["type"]

            # Конь
            if pt == "N" and (abs(sr - kr), abs(sc - kc)) in [(1, 2), (2, 1)]:
                return king_pos

            # Пешка (белая бьёт вверх, чёрная — вниз)
            if pt == "P":
                dr = -1 if p["color"] == "white" else 1
                if sr + dr == kr and abs(sc - kc) == 1:
                    return king_pos

            # Ладья и Ферзь (по вертикали и горизонтали)
            if pt in ("R", "Q") and (sr == kr or sc == kc):
                step_r = 0 if sr == kr else (1 if kr > sr else -1)
                step_c = 0 if sc == kc else (1 if kc > sc else -1)
                r, c = sr + step_r, sc + step_c
                blocked = False
                while (r, c) != (kr, kc):
                    if (r, c) in occupied:
                        blocked = True
                        break
                    r += step_r
                    c += step_c
                if not blocked:
                    return king_pos

            # Слон и Ферзь (по диагонали)
            if pt in ("B", "Q") and abs(sr - kr) == abs(sc - kc):
                step_r = 1 if kr > sr else -1
                step_c = 1 if kc > sc else -1
                r, c = sr + step_r, sc + step_c
                blocked = False
                while (r, c) != (kr, kc):
                    if (r, c) in occupied:
                        blocked = True
                        break
                    r += step_r
                    c += step_c
                if not blocked:
                    return king_pos

        return None

    def mousePressEvent(self, event):
        # ДИНАМИЧЕСКИЙ РАСЧЕТ
        cell_size = min(self.width(), self.height()) // 8
        c = int(event.position().x() // cell_size)
        r = int(event.position().y() // cell_size)
        if not (0 <= r < 8 and 0 <= c < 8):
            return

        if getattr(self, "is_flipped", False):
            r, c = 7 - r, 7 - c

        # 1. Правый клик работает ВСЕГДА (даже после победы/поражения)
        if event.button() == Qt.MouseButton.RightButton:
            self.rmb_start = (r, c)
            return

        # 2. Левый клик очищает стрелки и кружки в любой момент
        if getattr(self, "user_circles", None) or getattr(self, "user_arrows", None):
            self.user_circles.clear()
            self.user_arrows.clear()
            self.update()

        # Если задача уже завершена — двигать фигуры нельзя, но стрелки рисовать можно!
        if self.is_finished or self.is_lost:
            return

        my_color = getattr(self, "player_color", "white")
        opp_color = "white" if my_color == "black" else "black"

        clicked_piece_idx = None
        for idx, piece in enumerate(self.pieces):
            if piece["pos"] == (r, c) and piece["color"] == my_color:
                clicked_piece_idx = idx
                break

        if clicked_piece_idx is not None:
            # 3. Повторный клик по той же фигуре снимает выделение и убирает точки!
            if self.selected_piece_idx == clicked_piece_idx:
                self.selected_piece_idx = None
            else:
                self.selected_piece_idx = clicked_piece_idx
            self.update()
            return

        if self.selected_piece_idx is not None:
            piece = self.pieces[self.selected_piece_idx]
            sr, sc = piece["pos"]
            if self.is_legal_move(piece, sr, sc, r, c):
                if not getattr(self, "bot_freeplay_mode", False) and self.moves >= self.max_moves:
                    self.is_lost = True
                    play_sound("error")
                    self.update()
                    if self.on_lose_callback:
                        self.on_lose_callback()
                    return

                self._start_move_animation(piece["pos"], (r, c))

                piece["pos"] = (r, c)
                self.moves += 1

                if getattr(self, "bot_freeplay_mode", False):
                    if getattr(self, "_bot_thinking", False):
                        piece["pos"] = (sr, sc)
                        self.moves -= 1
                        return
                    from sparring_engine import find_bot_move, get_legal_moves, _in_check
                    bmap_prev = {tuple(p["pos"]): (p["color"], p["type"]) for p in self.pieces if p is not piece}
                    bmap_prev[(sr, sc)] = (my_color, piece["type"])
                    if ((sr, sc), (r, c)) not in get_legal_moves(bmap_prev, my_color):
                        piece["pos"] = (sr, sc)
                        self.moves -= 1
                        play_sound("wrong")
                        self.selected_piece_idx = None
                        self.update()
                        return
                    if not getattr(self, "_sparring_bot_phase", False):
                        FILES_C = "abcdefgh"
                        my_u_chk = f"{FILES_C[sc]}{8 - sr}{FILES_C[c]}{8 - r}"
                        from models import TOPICS as _ALL_T2
                        from sparring_engine import build_opening_tree
                        cur_top2 = None
                        cw_t2 = self.parent()
                        while cw_t2 is not None:
                            if getattr(cw_t2, "current_topic", None):
                                cur_top2 = cw_t2.current_topic
                                break
                            cw_t2 = cw_t2.parent()
                        tid_k2 = cur_top2.get("id", "all") if cur_top2 else "all"
                        if not hasattr(self, "_cached_op_trees"):
                            self._cached_op_trees = {}
                        if tid_k2 not in self._cached_op_trees:
                            src_t2 = [t for t in _ALL_T2 if t.get("id") == tid_k2.replace("sparring_only_", "", 1)] if tid_k2.startswith("sparring_only_") else _ALL_T2
                            self._cached_op_trees[tid_k2] = build_opening_tree(src_t2)
                        from sparring_engine import board_signature as _bsig
                        expected = self._cached_op_trees[tid_k2].get(_bsig(bmap_prev), [])
                        if expected and my_u_chk not in {x[0] for x in expected}:
                            # Если ход легальный, но выходит за пределы записанной ветки — не блокируем игрока, а переводим в партию с ботом!
                            self._sparring_bot_phase = True
                            cw_msg = self.parent()
                            while cw_msg is not None:
                                if hasattr(cw_msg, "rule_label"):
                                    cw_msg.rule_label.setText("⚡ Вы вышли из записанной ветки книги!\n\nТренер переходит в режим свободной партии с ботом — продолжайте игру!")
                                    break
                                cw_msg = cw_msg.parent()
                    if piece["type"] == "K" and abs(c - sc) == 2:
                        home_row = 7 if my_color == "white" else 0
                        rf_c, rt_c = (7, 5) if c == 6 else (0, 3)
                        for p in self.pieces:
                            if p["type"] == "R" and p["color"] == my_color and tuple(p["pos"]) == (home_row, rf_c):
                                p["pos"] = (home_row, rt_c)
                                break
                    had_cap = any(p["color"] == opp_color and tuple(p["pos"]) == (r, c) for p in self.pieces)
                    self.pieces = [p for p in self.pieces if not (p["color"] == opp_color and tuple(p["pos"]) == (r, c))]
                    if piece["type"] == "P" and r in (0, 7):
                        piece["type"] = "Q"
                    self.selected_piece_idx = None
                    self.last_moved_sq = (r, c)
                    self._record_history()
                    play_sound("capture" if had_cap else ("check" if self.is_king_in_check(opp_color) else "move"))
                    if self.on_move_made:
                        self.on_move_made(self.moves)
                    self.update()
                    bmap_after = {tuple(p["pos"]): (p["color"], p["type"]) for p in self.pieces}
                    if not get_legal_moves(bmap_after, opp_color):
                        self.is_finished = True
                        self.bot_freeplay_mode = False
                        play_sound("win")
                        self.trigger_victory_confetti()
                        curr = self.parent()
                        while curr is not None:
                            if hasattr(curr, "win_label"):
                                curr.win_label.setText("🏆 Победа в партии против бота!" if _in_check(bmap_after, opp_color) else "🤝 Ничья (пат)!")
                                curr.win_label.show()
                                break
                            curr = curr.parent()
                        return
                    self._bot_thinking = True
                    def _do_bot_reply(oc=opp_color, mc=my_color):
                        self._bot_thinking = False
                        if not getattr(self, "bot_freeplay_mode", False) or self.is_finished:
                            return
                        FILES_B = "abcdefgh"
                        my_u = f"{FILES_B[sc]}{8 - sr}{FILES_B[c]}{8 - r}"
                        if not getattr(self, "_sparring_uci_hist", None) or self._sparring_uci_hist[-1] != my_u:
                            self._sparring_uci_hist.append(my_u)
                        import random as _rnd
                        from models import TOPICS as _ALL_T
                        from sparring_engine import build_opening_tree
                        cur_top = None
                        cw_t = self.parent()
                        while cw_t is not None:
                            if getattr(cw_t, "current_topic", None):
                                cur_top = cw_t.current_topic
                                break
                            cw_t = cw_t.parent()
                        tid_key = cur_top.get("id", "all") if cur_top else "all"
                        if not hasattr(self, "_cached_op_trees"):
                            self._cached_op_trees = {}
                        if tid_key not in self._cached_op_trees:
                            if tid_key.startswith("sparring_only_"):
                                orig_id = tid_key.replace("sparring_only_", "", 1)
                                src_topics = [t for t in _ALL_T if t.get("id") == orig_id]
                            else:
                                src_topics = _ALL_T
                            self._cached_op_trees[tid_key] = build_opening_tree(src_topics)
                        from sparring_engine import board_signature as _bsig2
                        tree_opts = self._cached_op_trees[tid_key].get(_bsig2(bmap_after), [])
                        if not getattr(self, "_sparring_bot_phase", False) and tree_opts:
                            chosen = _rnd.choice(tree_opts)
                            rep_u, op_lbl = chosen[0], chosen[1]
                            op_side = chosen[2] if len(chosen) > 2 else mc
                            self._sparring_uci_hist.append(rep_u)
                            bm = [[8 - int(rep_u[1]), FILES_B.index(rep_u[0])], [8 - int(rep_u[3]), FILES_B.index(rep_u[2])]]
                            header_txt = f"📖 Дебют: {op_lbl}" if op_side == mc else f"📖 Соперник играет: {op_lbl}"
                            bmap_next = dict(bmap_after)
                            _mf, _mt = tuple(bm[0]), tuple(bm[1])
                            if _mf in bmap_next: bmap_next[_mt] = bmap_next.pop(_mf)
                            next_opts = self._cached_op_trees[tid_key].get(_bsig2(bmap_next), [])
                            cw2 = self.parent()
                            while cw2 is not None:
                                if hasattr(cw2, "rule_label"):
                                    if next_opts:
                                        cw2.rule_label.setText(f"{header_txt}\n\nВы в дебютной книге! Продолжайте развитие по плану.")
                                    else:
                                        cw2.rule_label.setText(f"🎯 Ветка пройдена! ({op_lbl})\n\nВыберите: перейти к следующему спаррингу или доиграть партию с ботом!")
                                        if hasattr(cw2, "show_sparring_branch_choice"):
                                            cw2.show_sparring_branch_choice(op_lbl)
                                    break
                                cw2 = cw2.parent()
                        elif not getattr(self, "_sparring_bot_phase", False) and not tree_opts:
                            cw2 = self.parent()
                            while cw2 is not None:
                                if hasattr(cw2, "show_sparring_branch_choice"):
                                    cw2.show_sparring_branch_choice("Дебютная ветка завершена")
                                    break
                                cw2 = cw2.parent()
                            return
                        else:
                            bm = find_bot_move(self.pieces, oc, depth=2)
                            if bm:
                                rep_u = f"{FILES_B[bm[0][1]]}{8 - bm[0][0]}{FILES_B[bm[1][1]]}{8 - bm[1][0]}"
                                self._sparring_uci_hist.append(rep_u)
                        if not bm:
                            self.is_finished = True
                            self.bot_freeplay_mode = False
                            play_sound("win")
                            return
                        bsf, bst = tuple(bm[0]), tuple(bm[1])
                        bcap = any(p["color"] == mc and tuple(p["pos"]) == bst for p in self.pieces)
                        self.pieces = [p for p in self.pieces if not (p["color"] == mc and tuple(p["pos"]) == bst)]
                        for p in self.pieces:
                            if tuple(p["pos"]) == bsf:
                                self._start_move_animation(p["pos"], bst)
                                p["pos"] = bst
                                if p["type"] == "P" and bst[0] in (0, 7):
                                    p["type"] = "Q"
                                break
                        self.last_moved_sq = bst
                        self._record_history()
                        play_sound("capture" if bcap else ("check" if self.is_king_in_check(mc) else "move"))
                        self.update()
                        bmap_pl = {tuple(p["pos"]): (p["color"], p["type"]) for p in self.pieces}
                        if not get_legal_moves(bmap_pl, mc):
                            self.is_finished = True
                            self.bot_freeplay_mode = False
                            curr = self.parent()
                            while curr is not None:
                                if hasattr(curr, "lose_label"):
                                    curr.lose_label.setText("Бот поставил мат! Нажмите «Следующий спарринг»." if _in_check(bmap_pl, mc) else "Ничья (пат)!")
                                    curr.lose_label.show()
                                    break
                                curr = curr.parent()
                    QTimer.singleShot(320, _do_bot_reply)
                    return

                # Если в задаче есть пошаговый сценарий
                if self.script:
                    if self.script_step >= len(self.script):
                        return
                    step_data = self.script[self.script_step]
                    if (sr, sc) == step_data["from"] and (r, c) == step_data["to"]:
                        # Переносим ладью при рокировке игрока в сценарии
                        if piece["type"] == "K" and abs(c - sc) == 2:
                            home_row = 7 if my_color == "white" else 0
                            rook_from_c = 7 if c == 6 else 0
                            rook_to_c = 5 if c == 6 else 3
                            for p in self.pieces:
                                if p["type"] == "R" and p["color"] == my_color and p["pos"] == (home_row, rook_from_c):
                                    p["pos"] = (home_row, rook_to_c)
                                    break

                        had_capture = any(p["color"] == opp_color and tuple(p["pos"]) == (r, c) for p in self.pieces)
                        self.pieces = [
                            p for p in self.pieces
                            if not (p["color"] == opp_color and tuple(p["pos"]) == (r, c))
                        ]

                        # Точный звук хода игрока (взятие -> шах -> рокировка -> обычный ход)
                        if had_capture:
                            play_sound("capture")
                        elif self.is_king_in_check(opp_color):
                            play_sound("check")

                        
                        elif piece["type"] == "K" and abs(c - sc) == 2:
                            play_sound("castle")
                        else:
                            play_sound("move")

                        self.script_step += 1
                        self.last_moved_sq = (r, c)
                        if getattr(self, "show_coach_arrow", False):
                            self._showing_aim_pause = True
                            QTimer.singleShot(900, lambda: (setattr(self, "_showing_aim_pause", False), setattr(self, "last_moved_sq", None), self.update()))
                        self._record_history()

                        # Показываем комментарий тренера после хода прямо в self.rule_label
                        if "comment" in step_data:
                            curr = self.parent()
                            while curr is not None:
                                if hasattr(curr, "rule_label") and hasattr(curr, "rule_scroll"):
                                    curr.rule_label.setText(step_data["comment"])
                                    curr.rule_scroll.show()
                                    break
                                curr = curr.parent()

                        if self.on_move_made:
                            self.on_move_made(self.moves)
                        self.update()

                        if "reply" in step_data:
                            rep_from, rep_to = step_data["reply"]
                            is_last_step = (self.script_step >= len(self.script))
                            if is_last_step:
                                if getattr(self, '_memory_round_pending', False):
                                    play_sound('star')
                                    QTimer.singleShot(550, self._start_memory_round)
                                    return
                                self.is_finished = True
                                self.trigger_victory_confetti()

                            def make_black_reply(rf=rep_from, rt=rep_to, finish_after=is_last_step, oc=opp_color, mc=my_color):
                                mover = None
                                for p in self.pieces:
                                    if p["color"] == oc and tuple(p["pos"]) == tuple(rf):
                                        mover = p
                                        break
                                opp_capture = any(p["color"] == mc and tuple(p["pos"]) == tuple(rt) for p in self.pieces)
                                self.pieces = [
                                    p for p in self.pieces
                                    if not (p["color"] == mc and tuple(p["pos"]) == tuple(rt))
                                ]
                                if mover is not None:
                                    if mover["type"] == "K" and abs(rt[1] - rf[1]) == 2:
                                        opp_home = 0 if oc == "black" else 7
                                        r_from_c = 7 if rt[1] == 6 else 0
                                        r_to_c = 5 if rt[1] == 6 else 3
                                        for p in self.pieces:
                                            if p["type"] == "R" and p["color"] == oc and p["pos"] == (opp_home, r_from_c):
                                                p["pos"] = (opp_home, r_to_c)
                                                break
                                    self._start_move_animation(rf, rt)
                                    mover["pos"] = rt
                                self.selected_piece_idx = None
                                self.last_moved_sq = None
                                self._record_history()

                                # Точный звук ответного хода соперника
                                if opp_capture:
                                    play_sound("capture")
                                elif self.is_king_in_check(mc):
                                    play_sound("check")

                                elif mover and mover["type"] == "K" and abs(rt[1] - rf[1]) == 2:
                                    play_sound("castle")
                                else:
                                    play_sound("move")

                                self.update()
                                if finish_after:
                                    if getattr(self, "task_end_badge", None):
                                        kind, kpos = self.task_end_badge
                                        QTimer.singleShot(200, lambda k=kind, p=kpos: self.trigger_end_badge(k, p))
                                    QTimer.singleShot(350, lambda: (play_sound("win"), self.on_win_callback(self.moves)) if self.on_win_callback else None)

                            QTimer.singleShot(900 if getattr(self, 'show_coach_arrow', False) else 300, make_black_reply)
                        elif self.script_step >= len(self.script):
                            if getattr(self, '_memory_round_pending', False):
                                play_sound('star')
                                QTimer.singleShot(550, self._start_memory_round)
                                return
                            self.is_finished = True
                            if getattr(self, "task_end_badge", None):
                                kind, kpos = self.task_end_badge
                                QTimer.singleShot(250, lambda k=kind, p=kpos: self.trigger_end_badge(k, p))
                            QTimer.singleShot(350, lambda: (play_sound("win"), self.on_win_callback(self.moves)) if self.on_win_callback else None)
                        return

                    else:
                        # Откатываем неточный ход в сценарии со звуком ошибки
                        self.timer.stop()
                        self.anim_progress = 1.0
                        piece["pos"] = (sr, sc)
                        self.moves -= 1
                        play_sound("error")
                        self.flash_cell = (r, c)
                        self.flash_timer.start(300)
                        self.update()
                        return

                # Взятие на проходе: убираем срубленную пешку со звуком capture
                if piece["type"] == "P" and self.en_passant and abs(c - sc) == 1:
                    self.pieces = [
                        p for p in self.pieces
                        if not (p["type"] == "P" and p["color"] == opp_color and p["pos"] == (sr, c))
                    ]
                    play_sound("capture")
                    if len(self.stars) == 0:
                        self.is_finished = True
                        QTimer.singleShot(300, lambda: (play_sound("win"), self.on_win_callback(self.moves)) if self.on_win_callback else None)

                # Автоматический перенос ладьи при рокировке в обычных задачах
                                # Автоматический перенос ладьи при рокировке в обычных задачах
                if piece["type"] == "K" and abs(c - sc) == 2:
                    home_row = 7 if my_color == "white" else 0
                    rook_from_c = 7 if c == 6 else 0
                    rook_to_c = 5 if c == 6 else 3
                    for p in self.pieces:
                        if p["type"] == "R" and p["color"] == my_color and p["pos"] == (home_row, rook_from_c):
                            p["pos"] = (home_row, rook_to_c)
                            break
                    play_sound("castle")
                    if len(self.stars) == 0:
                        self.is_finished = True
                        QTimer.singleShot(300, lambda: (play_sound("win"), self.on_win_callback(self.moves)) if self.on_win_callback else None)

                # Превращение пешки на последней горизонтали
                promo_row = 0 if my_color == "white" else 7
                if piece["type"] == "P" and r == promo_row:
                    had_promo_capture = any(p["color"] == opp_color and p["pos"] == (r, c) for p in self.pieces)
                    if had_promo_capture:
                        self.pieces = [p for p in self.pieces if not (p["color"] == opp_color and p["pos"] == (r, c))]
                    if "PromotionDialog" in globals():
                        dlg = PromotionDialog(self)
                        piece["type"] = dlg.selected_piece if dlg.exec() else "Q"
                    else:
                        piece["type"] = "Q"
                    if had_promo_capture:
                        play_sound("capture")
                    elif self.is_king_in_check(opp_color):
                        play_sound("check")
                    else:
                        play_sound("move")
                    if (r, c) in self.stars and (r, c) not in self.collected:
                        self.collected.append((r, c))
                    self.selected_piece_idx = None
                    if self.on_move_made:
                        self.on_move_made(self.moves)
                    self.update()
                    if len(self.stars) == 0 or len(self.collected) >= len(self.stars):
                        self.is_finished = True
                        QTimer.singleShot(300, lambda: (play_sound("win"), self.on_win_callback(self.moves)) if self.on_win_callback else None)
                    return

                                # Сбор звёздочек и врагов в обычных задачах без сценария
                had_enemy_piece = any(p["color"] == opp_color and p["pos"] == (r, c) for p in self.pieces)
                if had_enemy_piece:
                    self.pieces = [p for p in self.pieces if not (p["color"] == opp_color and p["pos"] == (r, c))]

                if (r, c) in self.stars and (r, c) not in self.collected:
                    self.collected.append((r, c))
                    play_sound("star")
                elif (r, c) in getattr(self, "enemies", []):
                    self.enemies.remove((r, c))
                    play_sound("capture")
                elif had_enemy_piece:
                    play_sound("capture")
                elif self.is_king_in_check(opp_color):
                    play_sound("check")
                else:
                    play_sound("move")

                self.selected_piece_idx = None
                self._record_history()
                if self.on_move_made:
                    self.on_move_made(self.moves)
                self.update()

                if len(self.stars) > 0 and len(self.collected) >= len(self.stars):
                    self.is_finished = True
                    QTimer.singleShot(300, lambda: (play_sound("win"), self.on_win_callback(self.moves)) if self.on_win_callback else None)
                elif self.moves >= self.max_moves and not self.is_finished:
                    self.is_lost = True
                    play_sound("error")
                    self.update()
                    if self.on_lose_callback:
                        self.on_lose_callback()



    
    def mouseReleaseEvent(self, event):
         if event.button() == Qt.MouseButton.RightButton and self.rmb_start is not None:
            cell_size = min(self.width(), self.height()) // 8
            c = int(event.position().x() // cell_size)
            r = int(event.position().y() // cell_size)
            if getattr(self, "is_flipped", False):
                r, c = 7 - r, 7 - c
            end_cell = (r, c)
            start_cell = self.rmb_start
            self.rmb_start = None

            if 0 <= r < 8 and 0 <= c < 8:
                mods = event.modifiers()
                if mods & Qt.KeyboardModifier.ShiftModifier:
                    color_key = "red"
                elif mods & Qt.KeyboardModifier.AltModifier:
                    color_key = "blue"
                elif mods & Qt.KeyboardModifier.ControlModifier:
                    color_key = "yellow"
                else:
                    color_key = "green"

                if start_cell == end_cell:
                    # Удаляем старый кружок на этой клетке (любого цвета), либо ставим новый
                    existing = [item for item in self.user_circles if item[0] == end_cell]
                    if existing:
                        for item in existing:
                            self.user_circles.remove(item)
                        if existing[0][1] != color_key:
                            self.user_circles.add((end_cell, color_key))
                    else:
                        self.user_circles.add((end_cell, color_key))
                else:
                    # Удаляем старую стрелку между этими клетками, либо ставим нового цвета
                    existing = [item for item in self.user_arrows if item[0] == start_cell and item[1] == end_cell]
                    if existing:
                        for item in existing:
                            self.user_arrows.remove(item)
                        if existing[0][2] != color_key:
                            self.user_arrows.add((start_cell, end_cell, color_key))
                    else:
                        self.user_arrows.add((start_cell, end_cell, color_key))
                self.update()

                

    def check_win(self):
        if len(self.collected) == len(self.stars) and len(self.stars) > 0:
            self.is_finished = True
            self.trigger_victory_confetti()
            QTimer.singleShot(300, lambda: self.on_win_callback(self.moves) if self.on_win_callback else None)
