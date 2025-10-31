from dataclasses import dataclass
from typing import Tuple, List, Set, Dict
import pygame
from math import sin, pi
from settings import TILE_SIZE, PIPE, PIPE_DARK, WATER

# ---------------- Direcciones y definiciones ----------------
DIRS = {
    "N": (0,-1),
    "E": (1,0),
    "S": (0,1),
    "W": (-1,0)
}
OPP = {"N":"S","S":"N","E":"W","W":"E"}

# Qué lados están “abiertos” por tipo (orientación lógica base)
TILE_DEFS = {
    "empty": [],
    "straight": ["N","S"],          # al rotar se convierte en E-W
    "curve": ["N","E"],
    "tee": ["N","E","W"],
    "cross": ["N","E","S","W"],
    "cap": ["N"],                   # tapón / fuga
    "source": ["E"],                # sale hacia la derecha en rot=0
    "goal": ["W"],                  # recibe desde la izquierda en rot=0
}

def rotate_dirs(dirs: List[str], times: int) -> List[str]:
    order = ["N","E","S","W"]
    idx = {d:i for i,d in enumerate(order)}
    return [order[(idx[d]+times)%4] for d in dirs]

# ---- Calibración visual de sprites (offsets en grados) ----
# Ajusta 0/90/180/270 por tipo hasta que coincidan con la lógica.
ROT_OFFSETS = {
    "straight": 90,  # si tu straight.png está horizontal en el archivo, 90° lo vuelve vertical (N-S) para rot=0
    "curve":    90,  # común en sprites de curva (E-S en el PNG). Cambia a 0/180/270 si no coincide
    "tee":      0,
    "cross":    0,
    "source":   0,
    "goal":     0,
    "cap":      0,
}

# Activa para ver puntitos en las bocas abiertas
DEBUG_EDGES = False

# ---------------- Carga de sprites ----------------
SPRITE_FILES: Dict[str, str] = {
    "straight": "assets/images/pipes/pipe_straight.png",
    "curve":    "assets/images/pipes/pipe_curve.png",
    "tee":      "assets/images/pipes/pipe_tee.png",
    "cross":    "assets/images/pipes/pipe_cross.png",
    "source":   "assets/images/pipes/source.png",
    "goal":     "assets/images/pipes/goal.png",
    "cap":      "assets/images/pipes/cap.png",
}

_PIPE_IMAGES: Dict[str, pygame.Surface] = {}
_IMAGES_READY = False

def _load_image(path: str) -> pygame.Surface | None:
    try:
        img = pygame.image.load(path).convert_alpha()
        img = pygame.transform.smoothscale(img, (TILE_SIZE, TILE_SIZE))
        return img
    except Exception:
        return None

def load_pipe_sprites():
    """Carga y guarda en caché los sprites. Seguro de llamar múltiples veces."""
    global _IMAGES_READY, _PIPE_IMAGES
    if _IMAGES_READY:
        return
    for ttype, path in SPRITE_FILES.items():
        surf = _load_image(path)
        if surf:
            _PIPE_IMAGES[ttype] = surf
    _IMAGES_READY = True

# ---------------- Lógica de Tile y Grid ----------------
@dataclass
class Tile:
    ttype: str
    rot: int = 0  # 0..3

    def open_dirs(self) -> List[str]:
        return rotate_dirs(TILE_DEFS[self.ttype], self.rot % 4)

    def rotate(self, steps: int = 1):
        if self.ttype not in ("empty",):
            self.rot = (self.rot + steps) % 4

    def _draw_fallback(self, surf: pygame.Surface, pos: Tuple[int,int], flowing=False):
        """Dibujo vectorial (por si no hay imagen)."""
        x, y = pos
        r = pygame.Rect(x, y, TILE_SIZE, TILE_SIZE)
        pygame.draw.rect(surf, (245,245,255), r, border_radius=10)
        pygame.draw.rect(surf, (210,220,240), r, 1, border_radius=10)

        thick = TILE_SIZE//6
        cx, cy = x + TILE_SIZE//2, y + TILE_SIZE//2

        pygame.draw.circle(surf, PIPE_DARK, (cx, cy), thick//2 + 2)
        pygame.draw.circle(surf, PIPE, (cx, cy), thick//2)

        for d in self.open_dirs():
            if d == "N":
                pygame.draw.rect(surf, PIPE, (cx-thick//2, y, thick, TILE_SIZE//2))
            if d == "S":
                pygame.draw.rect(surf, PIPE, (cx-thick//2, y+TILE_SIZE//2, thick, TILE_SIZE//2))
            if d == "E":
                pygame.draw.rect(surf, PIPE, (x+TILE_SIZE//2, cy-thick//2, TILE_SIZE//2, thick))
            if d == "W":
                pygame.draw.rect(surf, PIPE, (x, cy-thick//2, TILE_SIZE//2, thick))

        for d in self.open_dirs():
            if d == "N": pygame.draw.circle(surf, PIPE_DARK, (cx, y), thick//2+2)
            if d == "S": pygame.draw.circle(surf, PIPE_DARK, (cx, y+TILE_SIZE), thick//2+2)
            if d == "E": pygame.draw.circle(surf, PIPE_DARK, (x+TILE_SIZE, cy), thick//2+2)
            if d == "W": pygame.draw.circle(surf, PIPE_DARK, (x, cy), thick//2+2)

        if flowing:
            t = pygame.time.get_ticks()/1000.0
            col = (WATER[0], min(255, WATER[1]+int((sin(t*6*pi)+1)*8)), WATER[2])
            pygame.draw.circle(surf, col, (cx, cy), max(2, thick//4))
            for d in self.open_dirs():
                if d == "N":
                    pygame.draw.rect(surf, col, (cx-thick//6, y, thick//3, TILE_SIZE//2))
                if d == "S":
                    pygame.draw.rect(surf, col, (cx-thick//6, y+TILE_SIZE//2, thick//3, TILE_SIZE//2))
                if d == "E":
                    pygame.draw.rect(surf, col, (x+TILE_SIZE//2, cy-thick//6, TILE_SIZE//2, thick//3))
                if d == "W":
                    pygame.draw.rect(surf, col, (x, cy-thick//6, TILE_SIZE//2, thick//3))

    def draw(self, surf: pygame.Surface, pos: Tuple[int,int], highlight=False, flowing=False):
        load_pipe_sprites()  # asegura que están cargadas

        img = _PIPE_IMAGES.get(self.ttype)
        if img:
            # Offset extra por tipo para alinear sprite con lógica
            extra = ROT_OFFSETS.get(self.ttype, 0)
            rotated = pygame.transform.rotate(img, (-90 * (self.rot % 4)) + extra)
            surf.blit(rotated, pos)

            # Overlay azulado para indicar “agua fluyendo”
            if flowing:
                overlay = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                overlay.fill((80, 180, 255, 70))
                surf.blit(overlay, pos)

            # Debug de bocas abiertas
            if DEBUG_EDGES:
                x, y = pos
                cx, cy = x + TILE_SIZE//2, y + TILE_SIZE//2
                pygame.draw.circle(surf, (80,160,255), (cx, cy), 3)
                for d in self.open_dirs():
                    if d == "N": pygame.draw.circle(surf, (0,220,120), (cx, y+2), 4)
                    if d == "S": pygame.draw.circle(surf, (0,220,120), (cx, y+TILE_SIZE-2), 4)
                    if d == "E": pygame.draw.circle(surf, (0,220,120), (x+TILE_SIZE-2, cy), 4)
                    if d == "W": pygame.draw.circle(surf, (0,220,120), (x+2, cy), 4)
            return

        # Fallback si falta sprite
        self._draw_fallback(surf, pos, flowing=flowing)

class Grid:
    def __init__(self, cols:int, rows:int):
        self.cols, self.rows = cols, rows
        self.tiles: List[List[Tile]] = [[Tile("empty") for _ in range(cols)] for _ in range(rows)]
        self.source = (0,0)
        self.goal = (cols-1, rows-1)
        self.flow_path: Set[tuple] = set()
        self.goal_reached = False

    def in_bounds(self, c:int, r:int) -> bool:
        return 0 <= c < self.cols and 0 <= r < self.rows

    def neighbors(self, c:int, r:int):
        for d, (dx,dy) in DIRS.items():
            nc, nr = c+dx, r+dy
            if self.in_bounds(nc, nr):
                yield d, (nc, nr)

    def set_tile(self, c:int, r:int, t:Tile):
        self.tiles[r][c] = t

    def get_tile(self, c:int, r:int) -> Tile:
        return self.tiles[r][c]

    def update_flow(self):
        """Propaga el flujo desde la source siguiendo conexiones válidas."""
        self.flow_path.clear()
        self.goal_reached = False
        sc, sr = self.source
        stack = [(sc, sr)]
        visited = set()
        while stack:
            c, r = stack.pop()
            if (c,r) in visited: 
                continue
            visited.add((c,r))
            self.flow_path.add((c,r))
            tile = self.get_tile(c,r)
            opens = tile.open_dirs()
            for d,(nc,nr) in self.neighbors(c,r):
                if d in opens:
                    n_tile = self.get_tile(nc,nr)
                    if OPP[d] in n_tile.open_dirs():
                        stack.append((nc,nr))
        if self.goal in self.flow_path:
            self.goal_reached = True

    def draw(self, surf: pygame.Surface, origin: Tuple[int,int]):
        ox, oy = origin
        for r in range(self.rows):
            for c in range(self.cols):
                x = ox + c*TILE_SIZE
                y = oy + r*TILE_SIZE
                t = self.get_tile(c,r)
                flowing = (c,r) in self.flow_path
                t.draw(surf, (x,y), flowing=flowing)

    def cell_at_pos(self, pos: Tuple[int,int], origin: Tuple[int,int]):
        ox, oy = origin
        x, y = pos
        cx = (x - ox) // TILE_SIZE
        cy = (y - oy) // TILE_SIZE
        if 0 <= cx < self.cols and 0 <= cy < self.rows:
            return int(cx), int(cy)
        return None

    # ========== Funciones para agua/balón ==========
    def connected_neighbors(self, c:int, r:int):
        """Vecinos conectados por tubería en ambos sentidos (para pathfinding)."""
        tile = self.get_tile(c, r)
        opens = tile.open_dirs()
        for d, (dx, dy) in DIRS.items():
            nc, nr = c + dx, r + dy
            if not self.in_bounds(nc, nr):
                continue
            if d in opens and OPP[d] in self.get_tile(nc, nr).open_dirs():
                yield (nc, nr)

    def shortest_path(self) -> List[Tuple[int,int]]:
        """Camino más corto (BFS) desde source a goal siguiendo conexiones válidas."""
        from collections import deque
        start = self.source
        goal = self.goal
        q = deque([start])
        prev = {start: None}
        while q:
            cur = q.popleft()
            if cur == goal:
                break
            for nb in self.connected_neighbors(*cur):
                if nb not in prev:
                    prev[nb] = cur
                    q.append(nb)
        if goal not in prev:
            return []
        path = []
        node = goal
        while node is not None:
            path.append(node)
            node = prev[node]
        path.reverse()
        return path

    def cell_center_px(self, origin: Tuple[int,int], c:int, r:int) -> Tuple[int,int]:
        """Centro en píxeles de una celda (para animar el balón)."""
        ox, oy = origin
        x = ox + c*TILE_SIZE + TILE_SIZE//2
        y = oy + r*TILE_SIZE + TILE_SIZE//2
        return x, y
