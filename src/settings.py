from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
SOUNDS_DIR = ASSETS_DIR / "sounds"
FONTS_DIR = ASSETS_DIR / "fonts"

# Экран, камера и мир Glass Houses
SCREEN_WIDTH = 960
SCREEN_HEIGHT = 640
VIEW_WIDTH = 640
VIEW_HEIGHT = 426
WORLD_WIDTH = 2880  # карта в 1.5 раза больше по каждой стороне
WORLD_HEIGHT = 2832
BORDER_SIZE = 48
WINDOW_WIDTH = 0
WINDOW_HEIGHT = 0
FULLSCREEN = False
FPS = 60
GAME_TITLE = "FORSAKEN 2D — Glass Houses | Guest 1337 vs John Doe"
HUD_HEIGHT = 44

# Палитра Glass Houses
COLOR_GRASS = (74, 146, 104)
COLOR_GRASS_ALT = (68, 136, 97)
COLOR_BORDER = (82, 104, 140)
COLOR_BORDER_TRIM = (120, 144, 182)
COLOR_MOUNTAIN = (140, 108, 92)
COLOR_MOUNTAIN_TRIM = (172, 138, 118)
COLOR_MOUNTAIN_SHADOW = (60, 44, 38)
COLOR_GRAY = (122, 126, 140)
COLOR_GRAY_TRIM = (156, 160, 174)
COLOR_GRAY_FLOOR = (104, 108, 120)
COLOR_HOLE = (48, 72, 70)
COLOR_SLAB = (188, 194, 204)
COLOR_SLAB_TRIM = (140, 146, 158)
COLOR_THIN_WALL = (214, 198, 162)
COLOR_THIN_WALL_TRIM = (160, 146, 118)
COLOR_PINK_ZONE = (160, 146, 160)
COLOR_PILLAR = (130, 98, 94)
COLOR_CELL = (229, 200, 70)
COLOR_BRIDGE = (196, 66, 66)
COLOR_BRIDGE_STRIPE = (225, 225, 230)
COLOR_TREE_PALE = (170, 208, 180)
COLOR_TREE_DARK = (104, 144, 122)
COLOR_TREE_YELLOW = (214, 206, 110)
COLOR_BUSH = (46, 98, 72)
COLOR_SHADOW = (34, 66, 52)
COLOR_CRATE = (226, 190, 60)

# Генераторы, предметы и порча Джона Доу
COLOR_GEN_BODY = (76, 82, 96)
COLOR_GEN_OFF = (242, 148, 52)
COLOR_GEN_DONE = (82, 224, 118)
COLOR_MEDKIT = (235, 72, 82)
COLOR_COLA = (72, 196, 248)
COLOR_CORRUPT_TRAIL = (138, 32, 96)
COLOR_CORRUPT_TRAP = (185, 28, 88)
COLOR_CORRUPT_SPIKE = (205, 42, 76)
COLOR_CORRUPT_BAR = (195, 55, 138)
COLOR_SLOW_BAR = (238, 165, 62)

# Персонажи и HUD в стиле Forsaken
COLOR_PLAYER = (76, 218, 130)
COLOR_PLAYER_OUTLINE = (24, 108, 56)
COLOR_KILLER = (212, 38, 46)
COLOR_KILLER_OUTLINE = (92, 14, 20)
COLOR_TERROR_PULSE = (220, 35, 55)
COLOR_HUD_TEXT = (244, 246, 250)
COLOR_HUD_MUTED = (168, 176, 190)
COLOR_HUD_BG = (12, 14, 20)
COLOR_HP = (224, 68, 74)
COLOR_STAMINA = (78, 174, 245)
COLOR_STAMINA_EXHAUSTED = (138, 144, 156)
COLOR_WARNING = (245, 92, 82)

# Туман видимости и радиус террора
VISION_RADIUS = 102
EXPLORED_ALPHA = 212
UNEXPLORED_ALPHA = 252
TERROR_RADIUS = 340.0
CHASE_RADIUS = 185.0

# Выживший (Survivor)
# Скорости заданы в «единицах Roblox»; SPEED_UNIT переводит их в пиксели за кадр
SPEED_UNIT = 0.2
PLAYER_SIZE = 36
PLAYER_SPEED = 12 * SPEED_UNIT  # Guest 1337: шаг 12
PLAYER_SPRINT_SPEED = 26 * SPEED_UNIT  # Guest 1337: бег 26
PLAYER_MAX_HP = 110  # Guest 1337: Made to Last (+10 HP)
PLAYER_MAX_STAMINA = 100.0
STAMINA_DRAIN = 27.0
STAMINA_REGEN = 18.5
STAMINA_RECOVER_THRESHOLD = 20.0
PLAYER_HIT_DAMAGE = 28  # Slash Джона Доу: 28 урона
PLAYER_INVULN_TIME = 1.0
CORRUPT_DOT_DPS = 4.5
CORRUPT_TRAP_SLOW = 0.80  # Digital Footprint: замедление 20%
CORRUPT_TRAP_SLOW_TIME = 8.0
MEDKIT_HEAL = 30
COLA_BOOST_TIME = 4.0
COLA_SPEED_MULT = 1.25
COLA_STAMINA_GAIN = 35.0
ITEM_SPAWN_COUNT = 7
SHIELD_PICKUP = 25
SHIELD_MAX = 50

# Режимы сложности
DIFFICULTIES = {
    "EASY": {"player_hp": 125.0, "killer_speed": PLAYER_SPEED * 1.02, "round_time": 240.0, "trap_max": 2},
    "NORMAL": {"player_hp": 110.0, "killer_speed": PLAYER_SPEED * 1.05, "round_time": 210.0, "trap_max": 3},
    "HARD": {"player_hp": 95.0, "killer_speed": PLAYER_SPEED * 1.08, "round_time": 180.0, "trap_max": 4},
}

# Guest 1337 (Sentinel). Откаты сокращены под раунд в 210 с (в игре 27 / 40 / 55 с)
GUEST_OVERHEAL_MAX = 30.0
SLOWNESS_II_MULT = 0.8  # Slowness: -10% за уровень
BLOCK_DURATION = 1.5
BLOCK_COOLDOWN = 12.0
BLOCK_SPEED_MULT = 0.5  # во время блока замедление на 50%
BLOCK_SPECIAL_REDUCTION = 0.40  # блок спецспособности: щит ломается, урон -40%
BLOCK_OVERHEAL_GAIN = 10.0
BLOCK_BOOST_TIME = 2.0
BLOCK_BOOST_MULT = 1.25
BLOCK_KILLER_SLOW_TIME = 1.5
PARRY_WINDOW = 3.0  # окно парирующего удара после успешного блока
CHARGE_DURATION = 1.5
CHARGE_COOLDOWN = 18.0
CHARGE_SPEED = 6.5
CHARGE_DAMAGE = 5
CHARGE_KB_MIN = 48.0  # 6 стадов
CHARGE_KB_MAX = 88.0  # 11 стадов
CHARGE_MISS_SLOW_TIME = 4.0
PUNCH_COOLDOWN = 24.0
PUNCH_RANGE = 66.0
PUNCH_DAMAGE = 25
PUNCH_KB = 56.0  # 7 стадов
PUNCH_HELPLESS_TIME = 2.0  # Helpless + Slowness II
PARRY_DAMAGE = 35
PARRY_KB = 104.0  # 13 стадов
PARRY_STUN_TIME = 2.0
HIT_SCORE_PER_DAMAGE = 0.4

# Убийца: Джон Доу (John Doe)
KILLER_SIZE = 36
KILLER_SPEED = PLAYER_SPEED * 1.05  # немного быстрее обычного шага выжившего
KILLER_SPRINT_SPEED = PLAYER_SPRINT_SPEED * 1.05  # немного быстрее бега выжившего
KILLER_SPEED_STEP = 0.0  # скорость убийцы не растёт с генераторами
KILLER_SPEED_MAX = KILLER_SPEED
KILLER_DIRECT_CHASE_DIST = 230
KILLER_TRAIL_LIFETIME = 7.0
KILLER_TRAIL_SPAWN_DIST = 26.0
KILLER_TRAP_COOLDOWN = 6.5
SPEED_I_MULT = 1.10  # Speed I: +10% (в Forsaken один уровень эффекта = 10%)
KILLER_TRAP_SPEED_TIME = 6.0  # игрок попал в ловушку -> убийце Speed I на 6 с
KILLER_SPIKE_HIT_SPEED_TIME = 5.0  # игрок задет шипами -> убийце Speed I на 5 с
KILLER_TRAP_MIN_SPACING = 150.0
KILLER_TRAP_GEN_DIST = 170.0  # ловушки ставятся рядом с генераторами
KILLER_TRAP_MAX = 3
KILLER_TRAP_RADIUS = 35
KILLER_SPIKE_COOLDOWN = 16.0  # Corrupt Energy
KILLER_SPIKE_COUNT = 7
KILLER_SPIKE_DAMAGE = 12
KILLER_SPIKE_HIT_COOLDOWN = 1.0
KILLER_SPIKE_DURATION = 8.0
NAV_CELL_SIZE = 24
MIN_PASSAGE = 64  # любая щель между стенами не уже этого (36 — размер персонажа)
THIN_WALL = 24  # толщина тонких стенок

# 404 Error и ИИ убийцы: он не всеведущ, а ищет и патрулирует генераторы
KILLER_ERROR_FIRST = 8.0
KILLER_ERROR_COOLDOWN = 20.0
KILLER_ERROR_DURATION = 5.0
KILLER_SIGHT_RADIUS = 260.0
KILLER_HEARING_RADIUS = 420.0  # слышит ремонт генератора
KILLER_MEMORY_TIME = 3.0

# Генераторы и раунд
GENERATOR_COUNT = 5
GENERATOR_SIZE = 40
GENERATOR_REPAIR_TIME = 7.0
GENERATOR_RANGE = 64
GENERATOR_SCORE = 45.0
ROUND_TIME_LIMIT = 210.0
HIGHSCORE_FILE = BASE_DIR / "highscore.json"

# Высота: подъём на возвышенности и падение
CLIMB_TIME = 0.7  # время карабканья (нельзя двигаться)
CLIMB_REACH = 12  # на каком расстоянии от края можно начать подъём
FALL_SLOW_TIME = 1.5  # падение: замедление только у выжившего, у убийцы нет
HEIGHT_LIFT = 9  # насколько персонаж «приподнят» при отрисовке на высоте

# Стамина убийцы: он сам решает, когда бежать, а когда отдыхать
KILLER_MAX_STAMINA = 100.0
KILLER_STAMINA_DRAIN = 24.0
KILLER_STAMINA_REGEN = 15.0
KILLER_SPRINT_MULT = KILLER_SPRINT_SPEED / KILLER_SPEED  # бег убийцы относительно шага
KILLER_SPRINT_START = 40.0  # начинает бег, только если стамины хватает
KILLER_STAMINA_RESERVE = 10.0  # бросает бег заранее, не доводя до нуля
KILLER_SPRINT_MIN_DIST = 70.0  # вплотную бежать не нужно
KILLER_SPRINT_MAX_DIST = 380.0  # слишком далёкую цель не гонит бегом
