# main.py
import pygame, sys, json, os
from dataclasses import dataclass
from typing import List, Tuple, Optional
from random import choice, shuffle, randint, sample

from settings import (
    WIDTH, HEIGHT, FPS, TITLE, GRID_ORIGIN, BG, TEXT, ACCENT, ALERT,
    TIMER_SECONDS
)
from tiles import Grid, Tile  # lógica de celdas

# =========================================================
# Helpers balón
# =========================================================
def load_ball_frames(folder="assets/images/ball", size=28):
    frames = []
    for i in range(5):
        path = os.path.join(folder, f"ball_{i}.png")
        if os.path.exists(path):
            img = pygame.image.load(path).convert_alpha()
            img = pygame.transform.smoothscale(img, (size, size))
            frames.append(img)
    return frames

def draw_ball_vector(surf, pos, radius=14):
    x, y = pos
    pygame.draw.circle(surf, (245,245,245), (int(x), int(y)), radius)
    pygame.draw.circle(surf, (30,30,30), (int(x), int(y)), radius, 2)
    pygame.draw.line(surf, (30,30,30), (int(x-radius*0.8), int(y)),
                     (int(x+radius*0.8), int(y)), 2)
    pygame.draw.line(surf, (30,30,30), (int(x), int(y-radius*0.8)),
                     (int(x), int(y+radius*0.8)), 2)

# =========================================================
# UI
# =========================================================
@dataclass
class Button:
    text: str
    rect: pygame.Rect
    def draw(self, surf, font, hover=False):
        base = (235,245,255)
        border = ACCENT if hover else (180,190,205)
        pygame.draw.rect(surf, base, self.rect, border_radius=10)
        pygame.draw.rect(surf, border, self.rect, 2, border_radius=10)
        label = font.render(self.text, True, TEXT)
        surf.blit(label, label.get_rect(center=self.rect.center))
    def is_hover(self, pos): return self.rect.collidepoint(pos)

# =========================================================
# Preguntas por nivel (dificultad creciente)
# =========================================================
@dataclass
class MCQ:
    prompt: str
    options: List[str]  # 3 opciones
    correct: int        # índice 0..2

QUESTIONS_BY_LEVEL: dict[int, List[MCQ]] = {
    1: [
        MCQ("¿Cuántos jugadores por equipo hay en el campo?", ["11", "10", "12"], 0),
        MCQ("¿Cuánto dura un partido profesional (sin descuentos)?", ["80 min", "90 min", "100 min"], 1),
        MCQ("¿Cómo se llama el saque inicial del partido?", ["Saque de banda", "Tiro libre", "Saque de centro"], 2),
        MCQ("¿Qué tarjeta expulsa directamente al jugador?", ["Amarilla", "Roja", "Azul"], 1),
        MCQ("¿Desde el banderín se ejecuta…?", ["Saque de puerta", "Saque de banda", "Tiro de esquina"], 2),
        MCQ("¿Cuántos puntos da una victoria en liga?", ["2", "3", "4"], 1),
        MCQ("¿Cómo se llama el juez principal del partido?", ["Línea", "Árbitro", "Comisario"], 1),
    ],
    2: [
        MCQ("¿Qué parte NO puede usar el portero fuera del área?", ["Cabeza", "Pies", "Manos"], 2),
        MCQ("¿Cuántos cambios por equipo son comunes hoy en día?", ["3", "5", "7"], 1),
        MCQ("¿Cómo se llama la falta dentro del área propia?", ["Indirecto", "Penalti", "Saque de esquina"], 1),
        MCQ("¿Cómo se llama la posición adelantada prohibida?", ["Presión alta", "Orsai", "Marcaje"], 1),
        MCQ("¿Qué reinicia el juego tras gol?", ["Saque de banda", "Saque de centro", "Tiro libre"], 1),
        MCQ("¿Cuál es la sanción por doble amarilla?", ["Sigue jugando", "Expulsión", "Tiro libre rival"], 1),
        MCQ("¿Qué superficie se usa para remate potente recto?", ["Empeine", "Interior", "Exterior"], 0),
    ],
    3: [
        MCQ("¿Qué equipo ganó el primer Mundial (1930)?", ["Uruguay", "Brasil", "Alemania"], 0),
        MCQ("¿Cuántos árbitros asistentes (banderines) hay normalmente?", ["1", "2", "3"], 1),
        MCQ("¿En qué minuto se suele añadir tiempo de descuento?", ["Solo al 45", "Solo al 90", "Al final de cada tiempo"], 2),
        MCQ("¿Qué indica el fuera de juego?", ["2º rival más cercano", "Balón sale del campo", "Falta táctica"], 0),
        MCQ("¿Cuántas copas del mundo tiene Brasil?", ["5", "4", "6"], 0),
        MCQ("El ‘hat-trick’ es…", ["3 goles", "3 asistencias", "3 paradas"], 0),
        MCQ("¿Qué es el ‘clásico’?", ["Derbi local", "Partido de renombre histórico", "Un amistoso"], 1),
    ],
    4: [
        MCQ("¿Qué es un ‘gol olímpico’?", ["Desde el córner", "Desde el tiro libre", "Desde medio campo"], 0),
        MCQ("En penaltis, si se alterna primero A luego B, ¿quién patea 1º la 1ª tanda?", ["Equipo A", "Equipo B", "Árbitro decide al azar cada penal"], 0),
        MCQ("¿Qué jugador tiene más Balones de Oro? (2023)", ["Cristiano", "Messi", "Modrić"], 1),
        MCQ("¿Qué liga usa formato Apertura/Clausura tradicionalmente?", ["Premier League", "LaLiga", "Liga MX"], 2),
        MCQ("¿Qué indica la regla de ventaja?", ["Se repite jugada", "Se sigue si conviene al atacado", "Se sigue si conviene al atacador"], 2),
        MCQ("¿Qué es un ‘libre indirecto’?", ["Tiro directo a puerta", "Debe tocar otro jugador", "Solo dentro del área"], 1),
        MCQ("¿Qué es ‘pressing’ alto?", ["Defender cerca de tu arco", "Presionar salida rival", "Esperar en mitad"], 1),
    ],
    5: [
        MCQ("En Champions moderna, ¿cuántos cambios + prórroga suele permitirse?", ["3+1 prórroga", "5+1 prórroga", "5 sin extra"], 1),
        MCQ("El ‘xG’ en analítica avanzada es…", ["Expected Goals", "Extra Goals", "Expedited Game"], 0),
        MCQ("Offside: ¿qué parte del cuerpo se considera para medir?", ["Cualquier parte con la que se pueda marcar gol", "Solo pies", "Cabeza y tronco"], 0),
        MCQ("¿Qué es una ‘línea de 5’?", ["5 medios", "5 defensas", "5 delanteros"], 1),
        MCQ("En tanda de penales, si siguen empatados tras 5…", ["Gana local", "Muerte súbita", "Piedra papel tijera"], 1),
        MCQ("¿Qué es el ‘campo invertido’ en táctica?", ["Cambiar portería", "Extremo juega a pierna cambiada", "Pases hacia atrás"], 1),
        MCQ("¿Qué es ‘gegenpressing’?", ["Presión tras pérdida inmediata", "Defender bloque bajo", "Presión solo al 9"], 0),
        MCQ("¿Qué es el ‘bloque medio’?", ["Defender en tu área", "Defender en zona intermedia", "Presión en su área"], 1),
    ],
}

def get_level_questions(level_index:int) -> List[MCQ]:
    return QUESTIONS_BY_LEVEL.get(level_index, QUESTIONS_BY_LEVEL[1])

# =========================================================
# Carga de nivel base
# =========================================================
def load_level(path:str) -> Grid:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    g = Grid(data["cols"], data["rows"])
    g.source = tuple(data["source"])
    g.goal = tuple(data["goal"])
    for r, row in enumerate(data["grid"]):
        for c, cell in enumerate(row):
            g.set_tile(c, r, Tile(cell["type"], cell.get("rot", 0)))
    g.update_flow()
    return g

# =========================================================
# Aleatoriedad de tablero + construcción de camino solución
# =========================================================
DIR_ORDER = ["N","E","S","W"]
DIR_VEC = {"N":(0,-1),"E":(1,0),"S":(0,1),"W":(-1,0)}

def _rot_for_opens(ttype:str, opens:list[str]) -> int:
    base = {
        "straight": ["N","S"],
        "curve": ["N","E"],
        "tee": ["N","E","W"],
        "cross": ["N","E","S","W"],
        "cap": ["N"],
        "source": ["E"],
        "goal": ["W"],
        "empty": []
    }.get(ttype, [])
    want = sorted(opens)
    idx = {d:i for i,d in enumerate(DIR_ORDER)}
    for rot in range(4):
        rot_dirs = [DIR_ORDER[(idx[d]+rot)%4] for d in base]
        if sorted(rot_dirs) == want:
            return rot
    return 0

def random_rotate_level(level: Grid) -> Grid:
    angle = choice([0, 180])  # mantener cols/rows
    if angle == 0:
        level.update_flow()
        return level
    cols, rows = level.cols, level.rows
    def rot_dir(rot:int, times:int) -> int:
        return (rot + times) % 4
    new_tiles = [[Tile("empty",0) for _ in range(cols)] for _ in range(rows)]
    for r in range(rows):
        for c in range(cols):
            t = level.get_tile(c, r)
            nc = cols - 1 - c
            nr = rows - 1 - r
            new_tiles[nr][nc] = Tile(t.ttype, rot_dir(t.rot, 2))
    level.tiles = new_tiles
    sc, sr = level.source
    gc, gr = level.goal
    level.source = (cols - 1 - sc, rows - 1 - sr)
    level.goal   = (cols - 1 - gc, rows - 1 - gr)
    level.update_flow()
    return level

def build_random_path_layout(level: Grid, scramble:bool=True) -> None:
    cols, rows = level.cols, level.rows
    sc, sr = level.source
    gc, gr = level.goal

    path: List[Tuple[int,int]] = [(sc, sr)]
    used = {(sc, sr)}
    c, r = sc, sr

    def dirs_towards(cx, ry):
        prefs = []
        if gc > cx: prefs.append("E")
        if gc < cx: prefs.append("W")
        if gr > ry: prefs.append("S")
        if gr < ry: prefs.append("N")
        for d in DIR_ORDER:
            if d not in prefs: prefs.append(d)
        first = prefs[:2]
        rest = prefs[2:]
        shuffle(rest)
        return first + rest

    safety = cols*rows*10
    while (c, r) != (gc, gr) and safety > 0:
        safety -= 1
        moved = False
        for d in dirs_towards(c, r):
            dx, dy = DIR_VEC[d]
            nc, nr = c+dx, r+dy
            if 0 <= nc < cols and 0 <= nr < rows and (nc,nr) not in used:
                path.append((nc,nr)); used.add((nc,nr))
                c, r = nc, nr
                moved = True
                break
        if not moved:
            if len(path) > 1:
                path.pop()
                c, r = path[-1]
            else:
                break

    if path[-1] != (gc,gr):
        while c != gc:
            c += 1 if gc > c else -1
            if (c,r) not in used: path.append((c,r)); used.add((c,r))
        while r != gr:
            r += 1 if gr > r else -1
            if (c,r) not in used: path.append((c,r)); used.add((c,r))

    # Limpia y arma las piezas “correctas”
    for rr in range(rows):
        for cc in range(cols):
            level.set_tile(cc, rr, Tile("empty", 0))

    # Source
    if len(path) >= 2:
        (c0,r0) = path[0]; (c1,r1) = path[1]
        d0 = None
        for d,(dx,dy) in DIR_VEC.items():
            if (c0+dx, r0+dy) == (c1,r1): d0 = d; break
        level.set_tile(c0, r0, Tile("source", _rot_for_opens("source", [d0])))

    # Goal
    if len(path) >= 2:
        (ck,rk) = path[-1]; (ck1,rk1) = path[-2]
        d_goal_in = None
        for d,(dx,dy) in DIR_VEC.items():
            if (ck+dx, rk+dy) == (ck1,rk1): d_goal_in = d; break
        level.set_tile(ck, rk, Tile("goal", _rot_for_opens("goal", [d_goal_in])))

    # Intermedios del camino
    for i in range(1, len(path)-1):
        (pc, pr) = path[i-1]
        (cc, cr) = path[i]
        (nc, nr) = path[i+1]
        need = []
        for d,(dx,dy) in DIR_VEC.items():
            if (cc+dx, cr+dy) == (pc,pr) or (cc+dx, cr+dy) == (nc,nr):
                need.append(d)
        need = sorted(need)
        if (("N" in need and "S" in need) or ("E" in need and "W" in need)):
            ttype = "straight"
        else:
            ttype = "curve"
        rot_ok = _rot_for_opens(ttype, need)
        rot = (rot_ok + randint(1,3)) % 4 if scramble else rot_ok
        level.set_tile(cc, cr, Tile(ttype, rot))

    # Señuelos
    filler_types = ["straight","curve","tee","cross","cap","empty"]
    for rr in range(rows):
        for cc in range(cols):
            if (cc,rr) in path:  # ya colocado
                continue
            if (cc,rr) == level.source or (cc,rr) == level.goal:
                continue
            ttype = choice(filler_types)
            rot = choice([0,1,2,3])
            level.set_tile(cc, rr, Tile(ttype, rot))

    # Guarda el camino solución
    level.solution_path = path[:]
    level.update_flow()

# =========================================================
# Sistema de “bloqueos por pregunta”
# =========================================================
def pick_locked_cells_on_path(level: Grid, how_many: int = 3) -> List[Tuple[int,int]]:
    """Elige algunas casillas del camino solución (excluye source/goal)."""
    path: List[Tuple[int,int]] = getattr(level, "solution_path", [])
    internal = [p for p in path[1:-1]]  # sin extremos
    if not internal:
        return []
    how_many = max(1, min(how_many, len(internal)))
    return sample(internal, how_many)

def draw_quiz_overlay(
    screen: pygame.Surface,
    font: pygame.font.Font,
    question: MCQ,
    option_rects: List[pygame.Rect],
    feedback: Optional[bool] = None
):
    """Dibuja la ventana emergente con la pregunta y tres opciones."""
    # fondo translúcido
    dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dim.fill((10, 20, 40, 110))
    screen.blit(dim, (0,0))

    # caja
    box = pygame.Rect(0,0, min(680, WIDTH-80), 280)
    box.center = (WIDTH//2, HEIGHT//2)
    pygame.draw.rect(screen, (245,250,255), box, border_radius=14)
    pygame.draw.rect(screen, (150,170,200), box, 3, border_radius=14)

    # enunciado
    title = pygame.font.Font(None, 34).render("Pregunta de fútbol", True, (30,50,80))
    screen.blit(title, (box.x + 18, box.y + 14))
    prompt = font.render(question.prompt, True, (25,40,70))
    screen.blit(prompt, (box.x + 18, box.y + 56))

    # opciones
    oy = box.y + 100
    for i, txt in enumerate(question.options):
        r = option_rects[i]
        r.topleft = (box.x + 30, oy + i*54)
        pygame.draw.rect(screen, (235,240,250), r, border_radius=10)
        pygame.draw.rect(screen, (170,185,210), r, 2, border_radius=10)
        label = font.render(f"{chr(65+i)}. {txt}", True, (30,50,85))
        screen.blit(label, label.get_rect(center=r.center))

    # feedback
    if feedback is not None:
        msg = "¡Correcto!" if feedback else "Respuesta incorrecta"
        col = (30,140,80) if feedback else (170,60,60)
        fb = pygame.font.Font(None, 36).render(msg, True, col)
        screen.blit(fb, fb.get_rect(center=(box.centerx, box.bottom - 24)))

# =========================================================
# Menú
# =========================================================
def screen_menu(screen, clock, font):
    title_big = pygame.font.Font(None, 72)
    btns = [
        Button("JUGAR", pygame.Rect(WIDTH//2-140, 280, 280, 54)),
        Button("SALIR", pygame.Rect(WIDTH//2-140, 350, 280, 54)),
    ]
    bg_img = None
    try:
        bg_img = pygame.image.load("assets/images/menu_bg.png").convert()
        bg_img = pygame.transform.scale(bg_img, (WIDTH, HEIGHT))
    except Exception:
        bg_img = None

    while True:
        clock.tick(FPS)
        for e in pygame.event.get():
            if e.type == pygame.QUIT: return "exit"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE: return "exit"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if btns[0].is_hover(e.pos): return "play"
                if btns[1].is_hover(e.pos): return "exit"

        if bg_img: screen.blit(bg_img, (0,0))
        else: screen.fill(BG)
        title = title_big.render("BALONES AL RÍO", True, TEXT)
        subtitle = font.render("El Guardián del Estadio", True, (60,80,110))
        screen.blit(title, title.get_rect(center=(WIDTH//2, 160)))
        screen.blit(subtitle, subtitle.get_rect(center=(WIDTH//2, 205)))

        mx, my = pygame.mouse.get_pos()
        for b in btns: b.draw(screen, font, b.is_hover((mx,my)))
        pygame.display.flip()

# =========================================================
# Login
# =========================================================
def screen_login(screen, clock, font):
    try:
        bg_img = pygame.image.load("assets/images/login_bg.png").convert()
        bg_img = pygame.transform.scale(bg_img, (WIDTH, HEIGHT))
    except Exception:
        bg_img = None

    title_font = pygame.font.Font(None, 56)
    title = title_font.render("Ingresa tu nombre", True, TEXT)
    input_rect = pygame.Rect(WIDTH//2-180, HEIGHT//2-25, 360, 50)
    text = ""; active = False
    info = font.render("ENTER para continuar — ESC para volver", True, (255,255,255))

    while True:
        clock.tick(FPS)
        for e in pygame.event.get():
            if e.type == pygame.QUIT: return None
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE: return None
            if e.type == pygame.MOUSEBUTTONDOWN:
                active = input_rect.collidepoint(e.pos)
            if e.type == pygame.KEYDOWN and active:
                if e.key == pygame.K_RETURN: return text.strip() or "Jugador"
                elif e.key == pygame.K_BACKSPACE: text = text[:-1]
                else:
                    if len(text) < 16 and e.unicode.isprintable(): text += e.unicode

        if bg_img: screen.blit(bg_img, (0,0))
        else: screen.fill(BG)

        screen.blit(title, title.get_rect(center=(WIDTH//2, HEIGHT//2-80)))
        bgc = (250,252,255) if active else (242,246,252)
        pygame.draw.rect(screen, bgc, input_rect, border_radius=8)
        pygame.draw.rect(screen, (190,200,215), input_rect, 2, border_radius=8)
        sh = text if (text or active) else "Escribe tu nombre..."
        col = TEXT if (text or active) else (120,130,150)
        label = font.render(sh, True, col)
        screen.blit(label, (input_rect.x+10, input_rect.y+(input_rect.h-label.get_height())//2))
        screen.blit(info, info.get_rect(center=(WIDTH//2, HEIGHT//2+50)))
        pygame.display.flip()

# =========================================================
# Mapa de niveles
# =========================================================
@dataclass
class LevelNode:
    idx: int
    pos: Tuple[int,int]
    rect: pygame.Rect

def screen_map(screen, clock, font, unlocked:int=1):
    title = pygame.font.Font(None, 60).render("Mapa de Niveles", True, TEXT)
    bg = None
    try:
        bg = pygame.image.load("assets/images/map_bg.png").convert()
        bg = pygame.transform.scale(bg, (WIDTH, HEIGHT))
    except Exception:
        bg = None

    node_positions = [(160, 220), (300, 180), (450, 250), (600, 200), (740, 260)]
    nodes: List[LevelNode] = []
    for i, (x,y) in enumerate(node_positions, start=1):
        r = pygame.Rect(0,0,56,56); r.center = (x,y)
        nodes.append(LevelNode(i, (x,y), r))

    back_btn = Button("Menú", pygame.Rect(20, HEIGHT-60, 120, 40))
    locked_msg = None
    locked_timer = 0.0

    while True:
        dt = clock.tick(FPS) / 100.0
        if locked_timer > 0:
            locked_timer = max(0.0, locked_timer - dt)

        for e in pygame.event.get():
            if e.type == pygame.QUIT: return "menu"
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE: return "menu"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if back_btn.rect.collidepoint(e.pos): return "menu"
                for n in nodes:
                    if n.rect.collidepoint(e.pos):
                        if n.idx <= unlocked:
                            return ("play", n.idx)
                        else:
                            locked_msg = f"Nivel {n.idx} bloqueado"
                            locked_timer = 1.2

        if bg: screen.blit(bg, (0,0))
        else: screen.fill(BG)

        screen.blit(title, title.get_rect(center=(WIDTH//2, 80)))

        for i in range(len(nodes)-1):
            pygame.draw.line(screen, (200,220,240), nodes[i].pos, nodes[i+1].pos, 14)
            pygame.draw.line(screen, (130,160,200), nodes[i].pos, nodes[i+1].pos, 3)

        mx, my = pygame.mouse.get_pos()
        for n in nodes:
            hover = n.rect.collidepoint((mx,my))
            unlocked_node = (n.idx <= unlocked)
            color_fill = (240, 248, 255) if unlocked_node else (225, 230, 238)
            color_border = (40, 160, 90) if unlocked_node else (150, 160, 175)
            pygame.draw.circle(screen, color_fill, n.pos, 26)
            pygame.draw.circle(screen, color_border, n.pos, 3)
            if hover: pygame.draw.circle(screen, (80,140,200), n.pos, 30, 2)
            num = pygame.font.Font(None, 34).render(str(n.idx), True, (20,40,70))
            screen.blit(num, num.get_rect(center=n.pos))
            if not unlocked_node:
                lock = pygame.font.Font(None, 26).render("🔒", True, (60,60,80))
                screen.blit(lock, lock.get_rect(center=(n.pos[0]+18, n.pos[1]-18)))

        if locked_timer > 0 and locked_msg:
            msg = pygame.font.Font(None, 36).render(locked_msg, True, (40,60,90))
            blit_center = msg.get_rect(center=(WIDTH//2, HEIGHT-90))
            pygame.draw.rect(screen, (245,250,255), blit_center.inflate(20,10), border_radius=10)
            pygame.draw.rect(screen, (170,190,210), blit_center.inflate(20,10), 2, border_radius=10)
            screen.blit(msg, blit_center)

        back_btn.draw(screen, font, back_btn.is_hover((mx,my)))
        pygame.display.flip()

# =========================================================
# Juego (avanza solo si extiendes) + QUIZZES por nivel
# =========================================================
def screen_game(screen, clock, font, player_name="Jugador", level_index=1):
    level_path = f"level{level_index}.json"
    base_level = load_level(level_path)

    level = random_rotate_level(base_level)
    build_random_path_layout(level, scramble=True)

    # --- bloqueo por preguntas (escala con el nivel)
    lock_count = randint(2 + max(0, level_index-1), 3 + max(0, level_index-1))
    locked_cells = set(pick_locked_cells_on_path(level, lock_count))
    unlocked_cells = set()

    # Banco de preguntas del nivel (sin repetir en la misma partida)
    level_bank = get_level_questions(level_index)[:]
    used_idx: set[int] = set()

    def pick_question_from_level() -> MCQ:
        nonlocal used_idx, level_bank
        if len(used_idx) >= len(level_bank):
            # si se agotaron, reiniciar usados pero manteniendo el mismo banco
            used_idx.clear()
        # elige un índice que no esté usado
        choices = [i for i in range(len(level_bank)) if i not in used_idx]
        i = choice(choices)
        used_idx.add(i)
        return level_bank[i]

    time_left = TIMER_SECONDS

    # --------------- lógica “avanza solo cuando extiendes” ---------------
    from collections import deque
    OPP = {"N":"S","S":"N","E":"W","W":"E"}

    def bfs_path_within(allowed:set, start:tuple, target:tuple):
        q = deque([start]); prev = {start: None}
        while q:
            c = q.popleft()
            if c == target: break
            cc, rr = c
            for d,(dx,dy) in level.neighbors(cc, rr):
                nb = (cc+dx, rr+dy)
                if nb in allowed and nb not in prev:
                    if d in level.get_tile(cc,rr).open_dirs() and \
                       OPP[d] in level.get_tile(*nb).open_dirs():
                        prev[nb] = c; q.append(nb)
        if target not in prev: return [start]
        path=[]; node=target
        while node is not None: path.append(node); node = prev[node]
        path.reverse(); return path

    def pick_frontier(flow_path:set):
        if not flow_path: return level.source
        gx, gy = level.goal
        best, best_manh = None, 10**9
        for c in flow_path:
            x,y = c
            manh = abs(x-gx)+abs(y-gy)
            if manh < best_manh: best_manh=manh; best=c
        return best

    level.update_flow()
    flow_prev_len = len(level.flow_path)
    anim_path = [level.source]
    anim_pos_idx = 0
    anim_t = 0.0
    anim_active = False
    ANIM_SPEED = 12.0

    def rebuild_anim_path():
        nonlocal anim_path, anim_pos_idx, anim_t
        src = level.source
        front = pick_frontier(level.flow_path) if level.flow_path else src
        anim_path = bfs_path_within(level.flow_path, src, front)
        anim_pos_idx = min(anim_pos_idx, len(anim_path)-1)
        anim_t = 0.0
    rebuild_anim_path()

    # balón
    BALL_RADIUS = 14
    BALL_SIZE = BALL_RADIUS*2
    ball_frames = load_ball_frames(size=BALL_SIZE)
    ball_frame_fps = 10.0
    ball_frame_timer = 0.0
    ball_frame_index = 0

    # icono mapa
    map_icon = None
    try:
        p = "assets/images/map_icon.png"
        if os.path.exists(p):
            map_icon = pygame.image.load(p).convert_alpha()
            map_icon = pygame.transform.smoothscale(map_icon, (42,42))
    except Exception:
        map_icon=None
    map_rect = pygame.Rect(WIDTH-60, HEIGHT-60, 42, 42)

    # victoria
    win = False
    win_timer = 0.0
    WIN_SHOW_TIME = 1.6

    # -------- estado del quiz --------
    quiz_active = False
    quiz_cell: Optional[Tuple[int,int]] = None
    quiz_q: Optional[MCQ] = None
    quiz_option_rects = [pygame.Rect(0,0, (WIDTH//2), 44) for _ in range(3)]
    quiz_feedback: Optional[bool] = None
    quiz_feedback_timer = 0.0

    def open_quiz_for_cell(cell: Tuple[int,int]):
        nonlocal quiz_active, quiz_cell, quiz_q, quiz_feedback, quiz_feedback_timer
        quiz_active = True
        quiz_cell = cell
        quiz_q = pick_question_from_level()
        quiz_feedback = None
        quiz_feedback_timer = 0.0

    # ================= loop =================
    while True:
        dt = clock.tick(FPS)/1000.0

        # anim frames balón
        ball_frame_timer += dt
        if ball_frames and ball_frame_timer >= 1.0/ball_frame_fps:
            ball_frame_timer -= 1.0/ball_frame_fps
            ball_frame_index = (ball_frame_index+1) % len(ball_frames)

        for e in pygame.event.get():
            if e.type == pygame.QUIT: return "map"

            # Si el overlay de quiz está abierto, sólo procesa clicks para las opciones
            if quiz_active:
                if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                    quiz_active = False
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and quiz_q:
                    for i, r in enumerate(quiz_option_rects):
                        if r.collidepoint(e.pos):
                            correct = (i == quiz_q.correct)
                            quiz_feedback = correct
                            quiz_feedback_timer = 0.8
                            if correct and quiz_cell:
                                unlocked_cells.add(quiz_cell)
                                locked_cells.discard(quiz_cell)
                            break
                continue  # no procesar más eventos cuando hay quiz

            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                return "map"

            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if map_rect.collidepoint(e.pos):
                    return "map"
                if win:
                    continue

                cell = level.cell_at_pos(e.pos, GRID_ORIGIN)
                if cell:
                    c, r = cell
                    # Si está bloqueado y no desbloqueado aún -> abre quiz
                    if (c, r) in locked_cells and (c, r) not in unlocked_cells:
                        open_quiz_for_cell((c, r))
                    else:
                        level.get_tile(c, r).rotate(1)
                        level.update_flow()
                        new_len = len(level.flow_path)
                        if new_len > flow_prev_len:
                            rebuild_anim_path()
                            anim_active = True
                        flow_prev_len = new_len

        # feedback del quiz (tiempo y cierre)
        if quiz_active and quiz_feedback is not None:
            quiz_feedback_timer -= dt
            if quiz_feedback_timer <= 0.0:
                quiz_active = False
                quiz_cell = None
                quiz_q = None
                quiz_feedback = None

        # cuenta atrás
        time_left = max(0.0, time_left - dt)

        # anim local balón
        if anim_active and len(anim_path) >= 2:
            anim_t += ANIM_SPEED * dt
            while anim_t >= 1.0 and anim_pos_idx < len(anim_path)-1:
                anim_t -= 1.0
                anim_pos_idx += 1
            if anim_pos_idx >= len(anim_path)-1 and anim_t >= 1.0:
                anim_t = 0.0
                anim_active = False

        # victoria
        if not win and level.goal in level.flow_path:
            win = True
            win_timer = WIN_SHOW_TIME

        # ---------------- Dibujo ----------------
        screen.fill(BG)
        level.draw(screen, GRID_ORIGIN)

        # marca visual de candado sobre tiles bloqueados
        lock_font = pygame.font.Font(None, 28)
        for (lc, lr) in locked_cells:
            cx, cy = level.cell_center_px(GRID_ORIGIN, lc, lr)
            lock = lock_font.render("🔒", True, (40,60,90))
            screen.blit(lock, lock.get_rect(center=(cx, cy-12)))

        # balón
        if anim_path:
            k = max(0, min(len(anim_path)-2, anim_pos_idx))
            t = max(0.0, min(1.0, anim_t))
            (c0, r0) = anim_path[k]
            (c1, r1) = anim_path[k+1] if k+1 < len(anim_path) else anim_path[k]
            x0, y0 = level.cell_center_px(GRID_ORIGIN, c0, r0)
            x1, y1 = level.cell_center_px(GRID_ORIGIN, c1, r1)
            bx = x0 + (x1-x0)*t
            by = y0 + (y1-y0)*t
            if ball_frames:
                frame = ball_frames[ball_frame_index]
                rect = frame.get_rect(center=(bx, by))
                screen.blit(frame, rect.topleft)
            else:
                draw_ball_vector(screen, (bx,by), BALL_RADIUS)

        # HUD
        name_txt = font.render(f"Jugador: {player_name}", True, TEXT); screen.blit(name_txt, (20, 20))
        timer_text = font.render(f"Tiempo: {int(time_left)}s", True, TEXT if time_left>10 else ALERT)
        screen.blit(timer_text, (WIDTH - 180, 20))

        # barra de progreso muy simple
        prog = len(level.flow_path)
        total = level.cols * level.rows
        bar_x, bar_y, bar_w, bar_h = 20, 60, 300, 16
        pygame.draw.rect(screen, (220,230,245), (bar_x, bar_y, bar_w, bar_h), border_radius=8)
        pygame.draw.rect(screen, ACCENT, (bar_x, bar_y, int(bar_w * (prog/max(1,total))), bar_h), border_radius=8)
        screen.blit(font.render("Progreso", True, TEXT), (bar_x + bar_w + 10, bar_y - 4))

        # botón mapa
        if map_icon: screen.blit(map_icon, map_rect.topleft)
        else:
            pygame.draw.rect(screen, (235,245,255), map_rect, border_radius=8)
            pygame.draw.rect(screen, (150,170,200), map_rect, 2, border_radius=8)
            m = font.render("MAP", True, (40,60,90))
            screen.blit(m, m.get_rect(center=map_rect.center))

        # overlay victoria
        if win:
            win_timer -= dt
            msg = pygame.font.Font(None, 52).render("¡Nivel superado! ✅", True, (20,60,30))
            box = msg.get_rect(center=(WIDTH//2, HEIGHT//2))
            pygame.draw.rect(screen, (245,255,245), box.inflate(40,20), border_radius=14)
            pygame.draw.rect(screen, (120,200,140), box.inflate(40,20), 3, border_radius=14)
            screen.blit(msg, box)
            if win_timer <= 0:
                return ("won", level_index)

        # overlay de quiz (si está activo)
        if quiz_active and quiz_q:
            draw_quiz_overlay(screen, font, quiz_q, quiz_option_rects, quiz_feedback)

        # ayuda
        screen.blit(font.render("Click: rotar  •  ESC/mapa: volver", True, TEXT), (20, HEIGHT - 30))
        pygame.display.flip()

# =========================================================
# App principal
# =========================================================
def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 28)

    state = "menu"
    player_name = "Jugador"
    unlocked_levels = 1  # por ahora sólo nivel 1

    while True:
        if state == "menu":
            sel = screen_menu(screen, clock, font)
            if sel == "play":
                name = screen_login(screen, clock, font)
                if name is None:
                    state = "menu"
                else:
                    player_name = name
                    state = "map"
            else:
                break

        elif state == "map":
            result = screen_map(screen, clock, font, unlocked=unlocked_levels)
            if result == "menu":
                state = "menu"
            elif isinstance(result, tuple) and result[0] == "play":
                level_index = result[1]
                state = ("game", level_index)
            else:
                state = "menu"

        elif isinstance(state, tuple) and state[0] == "game":
            level_idx = state[1]
            nxt = screen_game(screen, clock, font, player_name, level_idx)

            # Manejo de victoria y desbloqueo
            if isinstance(nxt, tuple) and nxt[0] == "won":
                won_idx = nxt[1]
                unlocked_levels = max(unlocked_levels, min(5, won_idx + 1))
                state = "map"
            elif nxt == "map":
                state = "map"
            else:
                state = "menu"

        else:
            break

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
