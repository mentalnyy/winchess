import json
import os

import sys

def get_app_dir():
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        if os.path.isdir(os.path.join(exe_dir, "data")) or os.path.isdir(os.path.join(exe_dir, "assets")):
            return exe_dir
        return getattr(sys, "_MEIPASS", exe_dir)
    return os.path.dirname(os.path.abspath(__file__))

def get_progress_path():
    if getattr(sys, "frozen", False):
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        user_dir = os.path.join(appdata, "WinChess")
        os.makedirs(user_dir, exist_ok=True)
        return os.path.join(user_dir, "progress.json")
    return os.path.join(get_app_dir(), "progress.json")

APP_DIR = get_app_dir()
PROGRESS_FILE = get_progress_path()


THEME = {
    "bg": "#f6f7f9",
    "card_bg": "#ffffff",
    "border": "#e5e7eb",
    "text_main": "#1f2937",
    "text_muted": "#6b7280",
    "accent": "#2563eb",
    "accent_hover": "#1d4ed8",
    "accent_light": "#eff6ff",
    "success": "#10b981",
    "success_bg": "#ecfdf5",
    "error": "#ef4444",
    "error_bg": "#fef2f2",
    "board_light": "#dbeafe",
    "board_dark": "#93c5fd",
    "piece_set": "unicode",
    "board_svg": "",

}

UI_THEMES = {
    "light": {
        "name": "Светлая классика",
        "bg": "#f6f7f9",
        "card_bg": "#ffffff",
        "border": "#e5e7eb",
        "text_main": "#1f2937",
        "text_muted": "#6b7280",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_light": "#eff6ff",
        "icon": "sun"
    },
    "dark": {
        "name": "Тёмная классика",
        "bg": "#161512",
        "card_bg": "#262421",
        "border": "#3c3934",
        "text_main": "#f3f4f6",
        "text_muted": "#9ca3af",
        "accent": "#3b82f6",
        "accent_hover": "#2563eb",
        "accent_light": "#1e293b",
        "icon": "moon"
    },
    "neon": {
        "name": "RGB-Неон",
        "bg": "#0b0816",
        "card_bg": "#151029",
        "header_bg": "#100c21",
        "text_main": "#f5f3ff",
        "text_muted": "#a78bfa",
        "accent": "#e879f9",
        "accent_hover": "#f0abfc",
        "accent_light": "#2b1647",
        "border": "#4c1d95",
         "icon": "bolt"
    },
    "ice": {
        "name": "Арктический лёд",
        "bg": "#07131e",
        "card_bg": "#0d2133",
        "header_bg": "#091826",
        "text_main": "#e0f2fe",
        "text_muted": "#7dd3fc",
        "accent": "#38bdf8",
        "accent_hover": "#7dd3fc",
        "accent_light": "#12344d",
        "border": "#1e496b",
        "icon": "ice"
    },
    "matrix": {
        "name": "Матрица",
        "bg": "#030805",
        "card_bg": "#08140d",
        "header_bg": "#050d08",
        "text_main": "#dcfce7",
        "text_muted": "#4ade80",
        "accent": "#22c55e",
        "accent_hover": "#4ade80",
        "accent_light": "#0f2e1c",
        "border": "#166534",
        "icon": "terminal"
    },
    "new_year": {
        "name": "Новогодний",
        "bg": "#0d1a14",
        "card_bg": "#162b21",
        "header_bg": "#102119",
        "text_main": "#fefce8",
        "text_muted": "#fde047",
        "accent": "#ef4444",
        "accent_hover": "#f87171",
        "accent_light": "#3b181b",
        "border": "#2d5240",
        "icon": "tree"
    },
}

BOARD_THEMES = {
    "wood": {
        "name": "Деревянная (Lichess)",
        "light": "#f0d9b5",
        "dark": "#b58863"
    },
    "blue": {
        "name": "Классическая синяя",
        "light": "#dbeafe",
        "dark": "#60a5fa"
    },
    "green": {
        "name": "Турнирная зелёная",
        "light": "#eeeed2",
        "dark": "#769656"
    },
    "gray": {
        "name": "Графитовая",
        "light": "#e5e7eb",
        "dark": "#6b7280"
    },
    "bw": {
        "name": "Чёрно-белая",
        "light": "#f3f4f6",
        "dark": "#000000"
    },
    "purple_black": {
        "name": "Фиолетово-чёрная",
        "light": "#9333ea",
        "dark": "#000000"
    }
}

THEME_PRESETS = {
    "lichess_night": {
        "name": "Ночной Lichess",
        "desc": "Тёмный интерфейс, дерево и турнирные фигуры",
        "accent": "#b58863",
        "ui_theme": "dark",
        "board_theme": "wood",
        "board_svg": "",
        "piece_set": "cburnett",
    },
    "rgb_neon": {
        "name": "RGB Неон (GTA 6)",
        "desc": "Неоново-фиолетовый UI, радужная доска и RGB-фигуры",
        "accent": "#e879f9",
        "ui_theme": "neon",
        "board_theme": "purple_black",
        "board_svg": "rgb_neon_grid",
        "piece_set": "rgb_neon",
    },
    "arctic_ice": {
        "name": "Арктический лёд",
        "desc": "Морозный синий интерфейс и треснувший лёд",
        "accent": "#38bdf8",
        "ui_theme": "ice",
        "board_theme": "blue",
        "board_svg": "ice_frost",
        "piece_set": "ice_crystal",
    },
    "hacker_matrix": {
        "name": "Хакерская Матрица",
        "desc": "Чёрно-изумрудный терминал и цифровой дождь",
        "accent": "#22c55e",
        "ui_theme": "matrix",
        "board_theme": "bw",
        "board_svg": "hacker_code",
        "piece_set": "cburnett",
    },
    "new_year": {
        "name": "Новогодний вайб",
        "desc": "Хвойно-золотой интерфейс, доска с гирляндами и новогодние фигуры",
        "accent": "#ef4444",
        "ui_theme": "new_year",
        "board_theme": "green",
        "board_svg": "new_year_garland",
        "piece_set": "new_year_festive",
    },
}



SECTIONS = [
    {
        "id": "basics",
        "title": "Основы",
        "subtitle": "Изучите правила шахмат и научитесь ходить всеми фигурами."
    },
    {
        "id": "tactics",
        "title": "Тактические приёмы",
        "subtitle": "Двойные удары, вилки, связки и устранение защитника."
    },
    {
        "id": "openings",
        "title": "Дебюты",
        "subtitle": "Итальянская партия, Ферзевый гамбит, Защита Каро-Канн, Сицилианская защита и ловушки."
    },
    {
        "id": "sparring",
        "title": "Дебютный спарринг",
        "subtitle": "Отработка изученных дебютов против случайных веток и ловушек соперника."
    },
    {
        "id": "endgame",
        "title": "Эндшпиль",
        "subtitle": "Линейный мат, мат ферзём, правило квадрата, оппозиция и ладейные окончания."
    },
    {
        "id": "strategy",
        "title": "Стратегия",
        "subtitle": "Позиционная игра: открытые линии, слабые поля, пешечная структура и планирование."
    }
]


def get_available_piece_sets():
    """Автоматически сканирует папку assets/pieces/ и находит все наборы SVG-фигур."""
    custom_names = {
        "rgb_neon": "RGB Неон (GTA 6)",
        "ice_crystal": "Арктический лёд",
        "new_year_festive": "Новогодний",

    }
    sets = [{"id": "unicode", "name": "Классические символы (Unicode)", "path": None}]
    base_dir = get_app_dir()
    pieces_dir = os.path.join(base_dir, "assets", "pieces")
    if not os.path.isdir(pieces_dir):
        pieces_dir = os.path.join(os.path.dirname(base_dir), "assets", "pieces")
    if os.path.isdir(pieces_dir):
        for folder in sorted(os.listdir(pieces_dir)):
            full_path = os.path.join(pieces_dir, folder)
            if os.path.isdir(full_path):
                if os.path.isfile(os.path.join(full_path, "wK.svg")):
                    pretty_name = custom_names.get(folder, folder.replace("_", " ").replace("-", " ").title())
                    sets.append({"id": folder, "name": pretty_name, "path": full_path})

    return sets


def get_available_svg_boards():
    """Сканирует папку assets/boards/ и возвращает список кастомных SVG-досок."""
    base_dir = get_app_dir()
    boards_dirs = [
        os.path.join(base_dir, "assets", "boards"),
        os.path.join(os.path.dirname(base_dir), "assets", "boards"),
    ]
    os.makedirs(boards_dirs[0], exist_ok=True)
    result = []
    seen = set()
    for bdir in boards_dirs:
        if not os.path.isdir(bdir):
            continue
        for fname in sorted(os.listdir(bdir)):
            if fname.lower().endswith(".svg"):
                stem = os.path.splitext(fname)[0]
                if stem not in seen:
                    seen.add(stem)
                    result.append({
                        "id": stem,
                        "name": f"SVG: {stem.replace('_', ' ').capitalize()}",
                        "path": os.path.join(bdir, fname),
                    })
    return result


def apply_theme_settings(settings):
    """Обновляет словарь THEME на лету без перезапуска программы."""
    ui_key = settings.get("ui_theme", "light")
    board_key = settings.get("board_theme", "blue")
    ui_pal = UI_THEMES.get(ui_key, UI_THEMES["light"])
    board_pal = BOARD_THEMES.get(board_key, BOARD_THEMES["blue"])
    for k, v in ui_pal.items():
        if k != "name":
            THEME[k] = v
    THEME["board_light"] = board_pal["light"]
    THEME["board_dark"] = board_pal["dark"]
    THEME["piece_set"] = settings.get("piece_set", "unicode")
    THEME["board_svg"] = settings.get("board_svg", "")



def _lists_to_tuples(obj):
    if isinstance(obj, list):
        if len(obj) == 2 and all(isinstance(x, int) for x in obj):
            return tuple(obj)
        return [_lists_to_tuples(item) for item in obj]
    if isinstance(obj, dict):
        return {k: _lists_to_tuples(v) for k, v in obj.items()}
    return obj


def load_topics_from_json():
    base_dir = get_app_dir()
    data_dir = os.path.join(base_dir, "data")
    if not os.path.isdir(data_dir):
        data_dir = os.path.join(os.path.dirname(base_dir), "data")
    topics = []
    if not os.path.isdir(data_dir):
        return topics

    for filename in sorted(os.listdir(data_dir)):
        if filename.endswith(".json"):
            filepath = os.path.join(data_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                raw_data = json.load(f)
                topics.append(_lists_to_tuples(raw_data))
    return topics


TOPICS = load_topics_from_json()
try:
    from sparring_engine import build_sparring_topics
    TOPICS.extend(build_sparring_topics(TOPICS))
except Exception as _sp_err:
    print("Warning sparring_engine:", _sp_err)


class ProgressManager:
    def __init__(self):
        base_dir = get_app_dir()
        self.filepath = os.path.join(base_dir, PROGRESS_FILE)
        self.data = {"solved": {}, "settings": {}}
        if os.path.isfile(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                pass
        apply_theme_settings(self.get_settings())

    def save(self):
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=4)

    def get_settings(self):
        return self.data.setdefault("settings", {
            "ui_theme": "light",
            "board_theme": "blue",
            "piece_set": "unicode",
        })

    def update_setting(self, key, value):
        settings = self.get_settings()
        settings[key] = value
        apply_theme_settings(settings)
        self.save()

    def mark_solved(self, topic_id, task_id, moves=0):
        solved = self.data.setdefault("solved", {})
        topic_solved = solved.setdefault(topic_id, {})
        prev = topic_solved.get(task_id)
        if prev is None or (moves > 0 and moves < prev):
            topic_solved[task_id] = moves
            self.save()

    def is_solved(self, topic_id, task_id):
        if task_id in self.data.get("solved", {}).get(topic_id, {}):
            return True
        return task_id in self.data.get("completed", {})

    def get_best_moves(self, topic_id, task_id):
        return self.data.get("solved", {}).get(topic_id, {}).get(task_id, 0)

    def get_topic_progress(self, topic):
        tasks = topic.get("tasks", [])
        if not tasks:
            return 0, 0
        done = sum(1 for t in tasks if self.is_solved(topic["id"], t["id"]))
        return done, len(tasks)

    def get_progress_percent(self, topic):
        done, total = self.get_topic_progress(topic)
        if total == 0:
            return 0
        return int((done / total) * 100)

def get_card_style(radius=14, padding=None):
    pad_css = f"padding: {padding}px;" if padding is not None else ""
    if THEME.get("bg") == "#0d1a14":
        return f"""
            background: {THEME['card_bg']};
            border-width: 2px;
            border-style: solid;
            border-top-color: #ef4444;
            border-right-color: #facc15;
            border-bottom-color: #22c55e;
            border-left-color: #38bdf8;
            border-radius: {radius}px;
            {pad_css}
        """
    if THEME.get("bg") == "#0b0816":
        return f"""
            background: {THEME['card_bg']};
            border-width: 2px;
            border-style: solid;
            border-top-color: #ff0055;
            border-right-color: #00f5d4;
            border-bottom-color: #22c55e;
            border-left-color: #a855f7;
            border-radius: {radius}px;
            {pad_css}
        """
    return f"""
        background: {THEME['card_bg']};
        border: 1px solid {THEME['border']};
        border-radius: {radius}px;
        {pad_css}
    """


import hashlib
import platform
import uuid

PUBLIC_MODULUS_N = 147762216735481882493879
PUBLIC_EXPONENT_E = 65537

def get_device_id():
    raw = f"{uuid.getnode()}_{platform.node()}_{platform.machine()}"
    h = hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()
    return f"WC-{h[:4]}-{h[4:8]}"

def get_total_solved_count(progress_mgr):
    solved = progress_mgr.data.get("solved", {})
    return sum(len(tasks_map) for tasks_map in solved.values() if isinstance(tasks_map, dict))

def is_sponsor_unlocked(progress_mgr):
    return bool(progress_mgr.data.get("sponsor_unlocked", False))

def activate_sponsor_code(progress_mgr, raw_code):
    if is_sponsor_unlocked(progress_mgr):
        return "already_used"
    text = (raw_code or "").strip().upper()
    if len(text) != 22 or not text.startswith("SP-"):
        return "invalid"
    parts = text.split("-")
    if len(parts) != 5 or parts[0] != "SP" or any(len(p) != 4 for p in parts[1:]):
        return "invalid"
    cleaned = "".join(parts[1:])
    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    sig_int = 0
    for ch in reversed(cleaned):
        idx = alphabet.find(ch)
        if idx == -1:
            return "invalid"
        sig_int = sig_int * 32 + idx

    if sig_int <= 1 or sig_int >= PUBLIC_MODULUS_N:
        return "invalid"

    dev_id = get_device_id()
    expected = int.from_bytes(hashlib.sha256(("WinChess_HWID_" + dev_id).encode("utf-8")).digest()[:11], "big") % PUBLIC_MODULUS_N
    if pow(sig_int, PUBLIC_EXPONENT_E, PUBLIC_MODULUS_N) == expected:
        progress_mgr.data["sponsor_unlocked"] = True
        progress_mgr.data["active_title"] = "СПОНСОР"
        progress_mgr.save()
        return "ok"
    return "invalid"

SPONSORS_HALL_OF_FAME = [
    {"name": "blxckblu3", "role": "СОЗДАТЕЛЬ", "note": "Идея, шахматный движок, уроки и дизайн"},
    # {"name": "НикСпонсора", "role": "СПОНСОР", "note": "Поддержка развития WinChess"},
]

RANKS_TABLE = [
    (0, "Новичок", "#94a3b8"),
    (10, "Ученик", "#38bdf8"),
    (30, "Разрядник", "#22c55e"),
    (65, "КМС", "#a855f7"),
    (110, "Мастер WinChess", "#f97316"),
    (170, "Гроссмейстер", "#eab308"),
]

CREATOR_DEVICE_HASH = "adcf3deb858ce70ca7b542a042ef7d6fbb15119d6b464e65627214c4e82129fe"

def is_creator_device():
    dev_id = get_device_id()
    digest = hashlib.sha256(("WinChess_Creator_" + dev_id).encode("utf-8")).hexdigest()
    return digest == CREATOR_DEVICE_HASH

def get_unlocked_titles(progress_mgr):
    total = get_total_solved_count(progress_mgr)
    titles = []
    for req, title, color in RANKS_TABLE:
        if total >= req:
            titles.append((title, color, False))
    solved = progress_mgr.data.get("solved", {})
    if len(solved.get("opening_italian", {})) >= 20:
        titles.append(("Мастер Итальянки", "#38bdf8", False))
    if len(solved.get("opening_caro_kann", {})) >= 12:
        titles.append(("Щит Каро-Канна", "#10b981", False))
    if progress_mgr.data.get("easter_konami"):
        titles.append(("ЛЕГЕНДА КОНАМИ", "#00f5d4", False))
    if is_sponsor_unlocked(progress_mgr):
        titles.append(("СПОНСОР", "#f59e0b", True))
    if is_creator_device():
        titles.append(("СОЗДАТЕЛЬ", "#e879f9", True))
    return titles

def get_current_title_info(progress_mgr):
    unlocked = get_unlocked_titles(progress_mgr)
    active = progress_mgr.data.get("active_title", "")
    for t, col, is_sp in unlocked:
        if t == active:
            return t, col, is_sp
    if is_creator_device() and not active:
        return "СОЗДАТЕЛЬ", "#e879f9", True
    if is_sponsor_unlocked(progress_mgr):
        return "СПОНСОР", "#f59e0b", True
    t, col, is_sp = unlocked[-1]
    return t, col, is_sp

def set_active_title(progress_mgr, title_name):
    progress_mgr.data["active_title"] = title_name
    progress_mgr.save()

def get_achievements_list(progress_mgr):
    total = get_total_solved_count(progress_mgr)
    solved = progress_mgr.data.get("solved", {})
    settings = progress_mgr.get_settings()

    fork_done = len(solved.get("tactics_fork", {}))
    italian_done = len(solved.get("opening_italian", {}))
    ck_done = len(solved.get("opening_caro_kann", {}))
    anti_ck_done = len(solved.get("opening_anti_caro_kann", {}))

    custom_theme_used = (
        settings.get("ui_theme", "light") != "light"
        or settings.get("board_theme", "blue") != "blue"
        or bool(settings.get("board_svg", ""))
    )

    items = [
        {
            "id": "first_win",
            "title": "Первый шаг",
            "desc": "Решите свою первую задачу или пройдите дебютный урок.",
            "icon": "star",
            "unlocked": total >= 1,
            "progress": f"{min(total, 1)}/1",
        },
        {
            "id": "tactics_10",
            "title": "Острый взгляд",
            "desc": "Решите 10 любых задач или дебютных веток.",
            "icon": "bolt",
            "unlocked": total >= 10,
            "progress": f"{min(total, 10)}/10",
        },
        {
            "id": "fork_hunter",
            "title": "Охотник на вилки",
            "desc": "Решите 15 задач в разделе «Двойной удар (Вилка)».",
            "icon": "target",
            "unlocked": fork_done >= 15,
            "progress": f"{min(fork_done, 15)}/15",
        },
        {
            "id": "italian_master",
            "title": "Итальянский стратег",
            "desc": "Пройдите все 20 уроков Итальянской партии за белых.",
            "icon": "crown",
            "unlocked": italian_done >= 20,
            "progress": f"{min(italian_done, 20)}/20",
        },
        {
            "id": "caro_shield",
            "title": "Непробиваемый Каро-Канн",
            "desc": "Пройдите все 12 веток Защиты Каро-Канн за чёрных.",
            "icon": "shield",
            "unlocked": ck_done >= 12,
            "progress": f"{min(ck_done, 12)}/12",
        },
        {
            "id": "anti_caro",
            "title": "Штурм Таля",
            "desc": "Пройдите 10 веток за белых в курсе «Против Каро-Канна».",
            "icon": "flame",
            "unlocked": anti_ck_done >= 10,
            "progress": f"{min(anti_ck_done, 10)}/10",
        },
        {
            "id": "style_collector",
            "title": "Свой стиль",
            "desc": "Настройте оформление доски или тему (например, RGB Неон).",
            "icon": "palette",
            "unlocked": custom_theme_used,
            "progress": "1/1" if custom_theme_used else "0/1",
        },
        {
            "id": "solver_50",
            "title": "Турнирный боец",
            "desc": "Решите суммарно 50 задач и дебютных уроков.",
            "icon": "trophy",
            "unlocked": total >= 50,
            "progress": f"{min(total, 50)}/50",
        },
        {
            "id": "solver_120",
            "title": "Мастер WinChess",
            "desc": "Решите суммарно 120 задач и дебютных уроков.",
            "icon": "medal",
            "unlocked": total >= 120,
            "progress": f"{min(total, 120)}/120",
        },
        {
            "id": "easter_logo",
            "title": "Секрет логотипа (Пасхалка)",
            "desc": "Вы нашли тайный клик по логотипу WinChess в шапке!",
            "icon": "star",
            "unlocked": bool(progress_mgr.data.get("easter_logo")),
            "progress": "Найдено!" if progress_mgr.data.get("easter_logo") else "???",
        },
        {
            "id": "easter_snowman",
            "title": "Повелитель метели (Пасхалка)",
            "desc": "Разбудите Снеговика в новогодней теме 10 кликами!",
            "icon": "trophy",
            "unlocked": bool(progress_mgr.data.get("easter_snowman")),
            "progress": "Найдено!" if progress_mgr.data.get("easter_snowman") else "???",
        },
        {
            "id": "easter_konami",
            "title": "Код Конами (Пасхалка)",
            "desc": "Введите легендарную комбинацию стрелок в главном меню!",
            "icon": "bolt",
            "unlocked": bool(progress_mgr.data.get("easter_konami")),
            "progress": "Найдено!" if progress_mgr.data.get("easter_konami") else "???",
        },
        {
            "id": "sponsor_hero",
            "title": "Меценат WinChess (Спонсор)",
            "desc": "Активируйте код благодарности за поддержку развития проекта.",
            "icon": "crown",
            "unlocked": is_sponsor_unlocked(progress_mgr),
            "progress": "Открыто" if is_sponsor_unlocked(progress_mgr) else "Код",
        },
    ]
    return items
