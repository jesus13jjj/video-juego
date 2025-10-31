import pygame

# --- Window ---
WIDTH, HEIGHT = 960, 640
FPS = 60
TITLE = "Balones al Río: Prototipo Pygame"

# --- Grid ---
GRID_COLS = 10
GRID_ROWS = 6
TILE_SIZE = 80
GRID_ORIGIN = ( (WIDTH - GRID_COLS*TILE_SIZE)//2, 100 )

# --- Colors ---
WHITE = (255,255,255)
BLACK = (0,0,0)
BG = (235, 245, 255)
PIPE = (70, 120, 200)
PIPE_DARK = (40, 80, 150)
WATER = (80, 180, 255)
ACCENT = (30, 160, 120)
ALERT = (220, 70, 70)
TEXT = (30, 30, 40)

# --- UI ---
TIMER_SECONDS = 120  # time limit per level
PROGRESS_TARGET = 1  # how many successful connections needed
FONT_NAME = None  # default pygame font
