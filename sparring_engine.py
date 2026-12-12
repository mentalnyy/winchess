import copy
import random

PIECE_VALUES = {'P': 100, 'N': 320, 'B': 330, 'R': 500, 'Q': 900, 'K': 20000}

def build_sparring_topics(all_topics):
    openings = [t for t in all_topics if t.get('section') == 'openings' and 'theory' not in t.get('id', '') and t.get('tasks')]
    if not openings:
        return list()
    white_pool, black_pool, per_opening = list(), list(), list()
    for op in openings:
        op_title = op.get('title', 'Дебют')
        op_side = op.get('side', 'white')
        op_tasks = list()
        for idx, raw_t in enumerate(op['tasks'], 1):
            t = copy.deepcopy(raw_t)
            t['no_hints'] = True
            t['is_sparring'] = True
            t['sparring_opening_name'] = f"{op_title} — {raw_t.get('title', f'Ветка {idx}')}"
            t['title'] = f"Спарринг #{idx} ({'Белые' if op_side == 'white' else 'Чёрные'})"
            t['rule_text'] = (
                f"Боевой дебютный спарринг ({'за белых' if op_side == 'white' else 'за чёрных'})!\n\n"
                "Разыграйте дебют по памяти без подсказок. После окончания ветки вы сможете сразу "
                "начать следующий спарринг или доиграть позицию с ботом!"
            )
            op_tasks.append(t)
            (white_pool if op_side == 'white' else black_pool).append(copy.deepcopy(t))
        shuffled = list(op_tasks)
        random.shuffle(shuffled)
        for i, it in enumerate(shuffled, 1):
            it['title'] = f"Дуэль {i} из {len(shuffled)}"
        per_opening.append({
            'id': f"sparring_only_{op['id']}", 'section': 'sparring', 'side': op_side,
            'title': f"Спарринг: {op_title}", 'icon': op.get('icon', '⚔️'),
            'description': f"Случайная отработка всех веток дебюта «{op_title}» ({len(shuffled)} дуэлей) без стрелок.",
            'no_hints': True, 'is_sparring': True, 'is_sub_sparring': True, 'tasks': shuffled,
        })
    rng = random.Random()
    rng.shuffle(white_pool)
    rng.shuffle(black_pool)
    mixed_pool = list(white_pool) + list(black_pool)
    rng.shuffle(mixed_pool)
    for i, it in enumerate(white_pool, 1):
        it['id'], it['title'] = f'sp_w_{i}', f'Дуэль за белых #{i}'
    for i, it in enumerate(black_pool, 1):
        it['id'], it['title'] = f'sp_b_{i}', f'Дуэль за чёрных #{i}'
    for i, it in enumerate(mixed_pool, 1):
        it['id'] = f'sp_m_{i}'
        it['title'] = f"Рейтинговый раунд #{i} ({'Белые' if it.get('player_color', 'white') == 'white' else 'Чёрные'})"
    core = [
        {'id': 'sparring_random_white', 'section': 'sparring', 'side': 'white', 'title': 'Случайный спарринг за белых', 'icon': '⚔️',
         'description': f'Все ваши дебюты за белых вперемешку ({len(white_pool)} веток). Название дебюта раскрывается после дуэли!',
         'no_hints': True, 'is_sparring': True, 'tasks': white_pool},
        {'id': 'sparring_random_black', 'section': 'sparring', 'side': 'black', 'title': 'Случайный спарринг за чёрных', 'icon': '🛡️',
         'description': f'Все ваши защиты за чёрных вперемешку ({len(black_pool)} веток). Соперник ходит первым!',
         'no_hints': True, 'is_sparring': True, 'tasks': black_pool},
        {'id': 'sparring_rating_streak', 'section': 'sparring', 'side': 'white', 'title': 'Рейтинговая серия (3 жизни)', 'icon': '🔥',
         'description': f'Марафон случайных дуэлей за оба цвета ({len(mixed_pool)} веток). Наберите максимальную серию побед!',
         'no_hints': True, 'is_sparring': True, 'is_streak_mode': True, 'tasks': mixed_pool},
        {'id': 'sparring_choose_opening', 'section': 'sparring', 'side': 'white', 'title': 'Спарринг выбранного дебюта', 'icon': '🎯',
         'description': f'Выберите конкретный дебют из каталога ({len(per_opening)} курсов) и отработайте его случайные ветки!',
         'no_hints': True, 'is_sparring': True, 'tasks': mixed_pool},
    ]
    return core + per_opening

def _pseudo_moves(bmap, color):
    moves = list()
    for (r, c), (pcol, tp) in bmap.items():
        if pcol != color:
            continue
        if tp == 'P':
            d = -1 if color == 'white' else 1
            sr = 6 if color == 'white' else 1
            nr = r + d
            if 0 <= nr < 8 and (nr, c) not in bmap:
                moves.append(((r, c), (nr, c)))
                if r == sr and (r + 2 * d, c) not in bmap:
                    moves.append(((r, c), (r + 2 * d, c)))
            for dc in (-1, 1):
                nc = c + dc
                if 0 <= nr < 8 and 0 <= nc < 8 and bmap.get((nr, nc)) and bmap[(nr, nc)][0] != color:
                    moves.append(((r, c), (nr, nc)))
        elif tp == 'N':
            for dr, dc in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < 8 and 0 <= nc < 8 and (not bmap.get((nr, nc)) or bmap[(nr, nc)][0] != color):
                    moves.append(((r, c), (nr, nc)))
        elif tp == 'K':
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if (dr or dc) and 0 <= r + dr < 8 and 0 <= c + dc < 8:
                        if not bmap.get((r + dr, c + dc)) or bmap[(r + dr, c + dc)][0] != color:
                            moves.append(((r, c), (r + dr, c + dc)))
            hr = 7 if color == 'white' else 0
            if (r, c) == (hr, 4):
                if bmap.get((hr, 7)) == (color, 'R') and (hr, 5) not in bmap and (hr, 6) not in bmap:
                    moves.append(((hr, 4), (hr, 6)))
                if bmap.get((hr, 0)) == (color, 'R') and (hr, 1) not in bmap and (hr, 2) not in bmap and (hr, 3) not in bmap:
                    moves.append(((hr, 4), (hr, 2)))
        else:
            dirs = list()
            if tp in ('R', 'Q'): dirs.extend(((-1, 0), (1, 0), (0, -1), (0, 1)))
            if tp in ('B', 'Q'): dirs.extend(((-1, -1), (-1, 1), (1, -1), (1, 1)))
            for dr, dc in dirs:
                nr, nc = r + dr, c + dc
                while 0 <= nr < 8 and 0 <= nc < 8:
                    tg = bmap.get((nr, nc))
                    if not tg:
                        moves.append(((r, c), (nr, nc)))
                    else:
                        if tg[0] != color: moves.append(((r, c), (nr, nc)))
                        break
                    nr += dr; nc += dc
    return moves

def _in_check(bmap, kcol):
    kp = next((p for p, (c, t) in bmap.items() if c == kcol and t == 'K'), None)
    if kp is None: return True
    en = 'black' if kcol == 'white' else 'white'
    return any(dst == kp for _, dst in _pseudo_moves(bmap, en))

def get_legal_moves(bmap, color):
    res = list()
    for src, dst in _pseudo_moves(bmap, color):
        nxt = dict(bmap); c, t = nxt.pop(src)
        if t == 'K' and abs(dst[1] - src[1]) == 2:
            if _in_check(bmap, color):
                continue
            mid_c = 5 if dst[1] == 6 else 3
            mid_b = dict(bmap); mid_b.pop(src); mid_b[(src[0], mid_c)] = (c, 'K')
            if _in_check(mid_b, color):
                continue
            rk_from = (src[0], 7 if dst[1] == 6 else 0)
            rk_to = (src[0], mid_c)
            if rk_from in nxt:
                nxt[rk_to] = nxt.pop(rk_from)
        if t == 'P' and dst[0] in (0, 7): t = 'Q'
        nxt[dst] = (c, t)
        if not _in_check(nxt, color): res.append((src, dst))
    return res

def find_bot_move(pieces_list, bot_color, depth=2):
    bmap = {tuple(p['pos']): (p['color'], p['type']) for p in pieces_list}
    opp = 'black' if bot_color == 'white' else 'white'
    def eval_b(bm):
        s = 0
        for (r, c), (col, tp) in bm.items():
            v = PIECE_VALUES.get(tp, 0) + (4 - abs(3.5 - r)) * 4 + (4 - abs(3.5 - c)) * 4
            s += v if col == bot_color else -v
        return s
    def ab(bm, d, a, b, mx):
        cc = bot_color if mx else opp
        mvs = get_legal_moves(bm, cc)
        if not mvs: return (-99999 - d if mx else 99999 + d) if _in_check(bm, cc) else 0
        if d == 0: return eval_b(bm)
        mvs.sort(key=lambda m: 1 if m[1] in bm else 0, reverse=True)
        best = -10**9 if mx else 10**9
        for src, dst in mvs:
            nxt = dict(bm); c, t = nxt.pop(src)
            if t == 'P' and dst[0] in (0, 7): t = 'Q'
            nxt[dst] = (c, t)
            v = ab(nxt, d - 1, a, b, not mx)
            if mx:
                if v > best: best = v
                a = max(a, v)
            else:
                if v < best: best = v
                b = min(b, v)
            if b <= a: break
        return best
    roots = get_legal_moves(bmap, bot_color)
    if not roots: return None
    random.shuffle(roots)
    bm_best, sc_best = roots[0], -10**9
    for src, dst in roots:
        nxt = dict(bmap); c, t = nxt.pop(src)
        if t == 'P' and dst[0] in (0, 7): t = 'Q'
        nxt[dst] = (c, t)
        sc = ab(nxt, depth - 1, -10**9, 10**9, False)
        if sc > sc_best: sc_best, bm_best = sc, (src, dst)
    return [list(bm_best[0]), list(bm_best[1])]

def _apply_step_on_map(bmap, f_sq, t_sq):
    nxt = dict(bmap)
    src, dst = tuple(f_sq), tuple(t_sq)
    if src not in nxt:
        return nxt
    col, tp = nxt.pop(src)
    if tp == "K" and abs(dst[1] - src[1]) == 2:
        rk_f = (src[0], 7 if dst[1] == 6 else 0)
        rk_t = (src[0], 5 if dst[1] == 6 else 3)
        if rk_f in nxt:
            nxt[rk_t] = nxt.pop(rk_f)
    if tp == "P" and dst[0] in (0, 7):
        tp = "Q"
    nxt[dst] = (col, tp)
    return nxt

def board_signature(bmap):
    return frozenset((pos, col, tp) for pos, (col, tp) in bmap.items())

def build_opening_tree(all_topics):
    """Строит карту {снимок_доски: [(uci_ход, название_дебюта, цвет), ...]} по всем позициям дебютов."""
    FILES = "abcdefgh"
    def to_u(f, t):
        return f"{FILES[f[1]]}{8 - f[0]}{FILES[t[1]]}{8 - t[0]}"

    tree = {}
    for top in all_topics:
        if top.get("section") != "openings" or "theory" in top.get("id", ""):
            continue
        side = top.get("side", "white")
        title = top.get("title", "Дебют")
        for task in top.get("tasks", []):
            bmap = {tuple(p["pos"]): (p["color"], p["type"]) for p in task.get("extra_pieces", [])}
            if "start" in task and "piece" in task:
                bmap[tuple(task["start"])] = (task.get("player_color", side), task["piece"])
            for st in task.get("script", []):
                sig_my = board_signature(bmap)
                u_my = to_u(st["from"], st["to"])
                tree.setdefault(sig_my, [])
                if not any(x[0] == u_my for x in tree[sig_my]):
                    tree[sig_my].append((u_my, title, side))
                bmap = _apply_step_on_map(bmap, st["from"], st["to"])
                if "reply" in st:
                    sig_rep = board_signature(bmap)
                    u_rep = to_u(st["reply"][0], st["reply"][1])
                    tree.setdefault(sig_rep, [])
                    if not any(x[0] == u_rep for x in tree[sig_rep]):
                        tree[sig_rep].append((u_rep, title, side))
                    bmap = _apply_step_on_map(bmap, st["reply"][0], st["reply"][1])
    return tree
