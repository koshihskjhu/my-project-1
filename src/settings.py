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
GAME_TITLE = "FORSAKEN 2D — Glass Houses"
HUD_HEIGHT = 44

# Адаптированные доступные персонажи. Значения настроены для баланса этой 2D-версии,
# а не являются копией сетевых статистик оригинальной игры.
SURVIVOR_ROSTER = (
    {"id":"noob","name":"Noob","role":"Survivalist","hp":100.0,"body":(238,232,196),"outline":(92,94,112),"accent":(122,210,138),"ability1":"Bloxy Cola","ability2":"Ghostburger","description":"Bloxy Cola / Ghostburger / Slateskin"},
    {"id":"007n7","name":"007n7","role":"Survivalist","hp":100.0,"body":(96,132,184),"outline":(42,58,96),"accent":(220,64,64),"ability1":"Clone","ability2":"C00lgui","description":"Clone / C00lgui"},
    {"id":"veeronica","name":"Veeronica","role":"Survivalist","hp":100.0,"body":(98,116,164),"outline":(44,50,82),"accent":(220,76,208),"ability1":"Skateboard","ability2":"Battery","description":"Skateboard / Battery / Dash"},
    {"id":"shedletsky","name":"Shedletsky","role":"Sentinel","hp":100.0,"body":(238,226,196),"outline":(112,92,66),"accent":(88,152,224),"ability1":"Sword Slash","ability2":"Fried Chicken","description":"Sword Slash / Fried Chicken"},
    {"id":"guest","name":"Guest 1337","role":"Sentinel","hp":110.0,"body":(76,218,130),"outline":(24,108,56),"accent":(70,145,205),"ability1":"Block","ability2":"Charge","description":"Block / Charge / Punch"},
    {"id":"two_time","name":"Two Time","role":"Sentinel","hp":80.0,"body":(238,238,226),"outline":(72,72,82),"accent":(170,110,220),"ability1":"Ritual","ability2":"Crouch","description":"Ritual / Second Life / Crouch"},
    {"id":"chance","name":"Chance","role":"Sentinel","hp":70.0,"body":(182,142,72),"outline":(82,58,38),"accent":(255,224,112),"ability1":"Reroll","ability2":"Flintlock","description":"Reroll / Flintlock / Coin Flip"},
    {"id":"jane_doe","name":"Jane Doe","role":"Sentinel","hp":100.0,"body":(184,188,196),"outline":(72,74,86),"accent":(224,176,208),"ability1":"Shatterpoint","ability2":"Lash","description":"Shatterpoint / Lash"},
    {"id":"elliot","name":"Elliot","role":"Support","hp":80.0,"body":(244,184,76),"outline":(126,76,32),"accent":(255,238,145),"ability1":"Pizza Throw","ability2":"Rush Hour","description":"Order Up / Pizza Throw / Rush Hour"},
    {"id":"dusekkar","name":"Dusekkar","role":"Support","hp":100.0,"body":(116,174,214),"outline":(58,82,118),"accent":(132,220,172),"ability1":"Plasma Beam","ability2":"Shield","description":"Plasma Beam / Spawn Protection"},
    {"id":"builderman","name":"Builderman","role":"Support","hp":100.0,"body":(100,132,112),"outline":(48,66,58),"accent":(238,170,72),"ability1":"Sentry","ability2":"Dispenser","description":"Sentry / Dispenser"},
    {"id":"taph","name":"Taph","role":"Support","hp":100.0,"body":(70,74,82),"outline":(32,34,42),"accent":(204,178,92),"ability1":"Subspace Tripmine","ability2":"Beartrap","description":"Tripmine / Beartrap"},
    {"id":"helper_bot","name":"Helperbot","role":"Support","hp":80.0,"body":(190,150,95),"outline":(110,80,45),"accent":(200,205,215),"ability1":"Pulse","ability2":"Inspire","description":"Radar / Pulse / Inspire"},
)

KILLER_ROSTER = (
    {"id":"slasher","name":"The Slasher","role":"Killer","body":(104,108,112),"outline":(46,48,52),"accent":(208,56,52),"ability1":"Behead","ability2":"Raging Pace","description":"Behead / Raging Pace / Gashing Wound"},
    {"id":"c00lkidd","name":"c00lkidd","role":"Killer","body":(235,82,48),"outline":(104,38,28),"accent":(255,218,74),"ability1":"Corrupt Nature","ability2":"Walkspeed Override","description":"Pizza delivery? / Corrupt Nature / Walkspeed Override"},
    {"id":"johndoe","name":"John Doe","role":"Killer","body":(212,38,46),"outline":(92,14,20),"accent":(255,224,96),"ability1":"Digital Footprint","ability2":"Corrupt Energy","description":"Natural Malevolence / Digital Footprint / Corrupt Energy / 404 Error"},
    {"id":"noli","name":"Noli","role":"Killer","body":(145,82,198),"outline":(62,36,92),"accent":(236,196,255),"ability1":"Hallucination","ability2":"Void Rush","description":"Hallucination / Void Rush / Nova"},
    {"id":"1x1","name":"1x1x1x1","role":"Killer","body":(76,206,118),"outline":(24,74,48),"accent":(255,102,82),"ability1":"Entanglement","ability2":"Unstable Eye","description":"Entanglement / Unstable Eye / Mass Infection"},
    {"id":"guest666","name":"Guest 666","role":"Killer","body":(126,82,68),"outline":(56,36,32),"accent":(248,128,112),"ability1":"Blood Hunt","ability2":"Demonic Rampage","description":"Blood Hunt / Demonic Charge"},
    {"id":"nosferatu","name":"Nosferatu","role":"Killer","body":(86,74,94),"outline":(38,32,44),"accent":(210,72,92),"ability1":"Infernal Pact","ability2":"Bloodbath","description":"Nosferatu abilities"},
    {"id":"azure","name":"Azure","role":"Killer","body":(92,82,168),"outline":(38,34,82),"accent":(170,198,255),"ability1":"Nightshade","ability2":"Withering","description":"Azure abilities"},
)

MAP_ROSTER = (
    {"id":"glass_houses","name":"Glass Houses","grass":(112,178,132),"alt":(126,188,145)},
    {"id":"brandon_place","name":"Brandon6875935's Place","grass":(145,172,150),"alt":(158,184,164)},
    {"id":"yorick","name":"Yorick's Resting Place","grass":(136,148,164),"alt":(150,160,178)},
    {"id":"horror_hotel","name":"Horror Hotel","grass":(122,126,112),"alt":(138,142,128)},
    {"id":"planet_voss","name":"Planet Voss","grass":(126,138,178),"alt":(145,156,194)},
    {"id":"ultimate_assassin","name":"Ultimate Assassin Grounds","grass":(138,154,174),"alt":(154,170,190)},
    {"id":"pirate_bay","name":"Pirate Bay","grass":(112,166,168),"alt":(128,180,182)},
    {"id":"underground_war","name":"Underground War","grass":(150,142,124),"alt":(166,158,140)},
    {"id":"carnival","name":"C00l Carnival","grass":(178,150,132),"alt":(194,166,148)},
    {"id":"tempest","name":"The Tempest","grass":(112,156,176),"alt":(128,172,192)},
    {"id":"pizza_place","name":"Work at a Pizza Place","grass":(166,156,134),"alt":(182,172,150)},
    {"id":"classic_battlegrounds","name":"Classic Battlegrounds","grass":(128,166,118),"alt":(142,180,132)},
    {"id":"cake_factory","name":"Cake Factory","grass":(188,166,182),"alt":(202,182,198)},
    {"id":"beach_house","name":"Beach House Paradise","grass":(154,190,168),"alt":(168,202,182)},
    {"id":"bloodfell","name":"Bloodfell Manor","grass":(118,128,118),"alt":(132,142,132)},
    {"id":"familiar_ruins","name":"Familiar Ruins","grass":(154,166,132),"alt":(168,180,148)},
    {"id":"natural_disaster","name":"Natural Disaster Island","grass":(132,172,138),"alt":(148,188,154)},
    {"id":"reborn_abode","name":"Reborn Family Abode","grass":(142,160,148),"alt":(158,176,164)},
    {"id":"roblox_hq","name":"Roblox HQ","grass":(138,150,160),"alt":(152,164,174)},
)

# Палитра Glass Houses
COLOR_GRASS = (112, 178, 132)
COLOR_GRASS_ALT = (126, 188, 145)
COLOR_BORDER = (118, 142, 174)
COLOR_BORDER_TRIM = (158, 176, 205)
COLOR_MOUNTAIN = (166, 132, 112)
COLOR_MOUNTAIN_TRIM = (198, 170, 150)
COLOR_MOUNTAIN_SHADOW = (92, 72, 62)
COLOR_GRAY = (152, 156, 168)
COLOR_GRAY_TRIM = (190, 194, 204)
COLOR_GRAY_FLOOR = (136, 140, 150)
COLOR_HOLE = (76, 108, 104)
COLOR_SLAB = (210, 214, 222)
COLOR_SLAB_TRIM = (168, 172, 184)
COLOR_THIN_WALL = (236, 220, 184)
COLOR_THIN_WALL_TRIM = (188, 174, 146)
COLOR_PINK_ZONE = (188, 174, 188)
COLOR_PILLAR = (158, 126, 122)
COLOR_CELL = (244, 218, 104)
COLOR_BRIDGE = (214, 92, 92)
COLOR_BRIDGE_STRIPE = (238, 238, 242)
COLOR_TREE_PALE = (194, 224, 202)
COLOR_TREE_DARK = (132, 172, 146)
COLOR_TREE_YELLOW = (236, 224, 132)
COLOR_BUSH = (74, 132, 96)
COLOR_SHADOW = (58, 92, 72)
COLOR_CRATE = (238, 202, 92)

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
SURVIVOR_BOT_COUNT = 8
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
    "EASY": {"player_hp": 125.0, "killer_speed": PLAYER_SPEED, "round_time": 240.0, "trap_max": 2},
    "NORMAL": {"player_hp": 110.0, "killer_speed": PLAYER_SPEED, "round_time": 210.0, "trap_max": 3},
    "HARD": {"player_hp": 95.0, "killer_speed": PLAYER_SPEED, "round_time": 180.0, "trap_max": 4},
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
KILLER_SPEED = PLAYER_SPEED  # скорость ходьбы совпадает со скоростью выжившего
KILLER_SPRINT_SPEED = PLAYER_SPRINT_SPEED * 0.96  # медленнее бега выжившего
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
MODEL_SCALE = 1.62
DEPTH_SCALE_RANGE = 0.18

# Стамина убийцы: он сам решает, когда бежать, а когда отдыхать
KILLER_MAX_STAMINA = 100.0
KILLER_STAMINA_DRAIN = 24.0
KILLER_STAMINA_REGEN = 15.0
KILLER_SPRINT_MULT = KILLER_SPRINT_SPEED / KILLER_SPEED  # бег убийцы относительно шага
KILLER_SPRINT_START = 40.0  # начинает бег, только если стамины хватает
KILLER_STAMINA_RESERVE = 10.0  # бросает бег заранее, не доводя до нуля
KILLER_SPRINT_MIN_DIST = 70.0  # вплотную бежать не нужно
KILLER_SPRINT_MAX_DIST = 380.0  # слишком далёкую цель не гонит бегом

# Helperbot (Support, 80 HP). 1 stud (стад) = 8 пикселей — как в отбросах Charge/Punch
STUD = 8
HB_RADAR_RADIUS = 100        # студы: подсветка генераторов и предметов
HB_RADAR_INTERVAL = 12.0     # скан раз в 12 с
HB_RADAR_DURATION = 3.0      # подсветка горит 3 с
HB_AURA_REVEAL_TIME = 3.0    # аура применившего способность видна Helperbot 3 с

HB_PULSE_COOLDOWN = 44.0
HB_PULSE_WINDUP = 2.0
HB_PULSE_WINDUP_SLOW = 0.9   # во время замаха Helperbot медленнее на 10%
HB_PULSE_RADIUS = 30         # студы на уровне 0
HB_PULSE_RADIUS_STEP = 3     # +3 студа за уровень (33 / 36 / 39)
HB_PULSE_BASE_DUR = 4.0      # Regeneration I и Resistance I: 4 / 5 / 6 / 7 с
HB_PULSE_WAVE_SPEED = 420.0  # пикселей в секунду — скорость расширения волны
HB_MAX_CHARGES = 3
HB_REGEN_HP_PER_SEC = 5.0    # Regeneration I (в вики точное значение не указано)
HB_REGEN_CANCEL_HIT = 10.0   # удар от 10 урона сбивает регенерацию
HB_RESIST_PER_LEVEL = 0.20   # Resistance: -20% урона за уровень

HB_INSPIRE_COOLDOWN = 46.0
HB_INSPIRE_WINDUP = 0.75
HB_INSPIRE_DURATION = 10.0
HB_INSPIRE_RADIUS = 14       # студы
HB_INSPIRE_HASTE = 5         # Haste V
HB_INSPIRE_CHARGE_TIME = 5.0 # секунд в ауре для заряда Pulse
HB_INSPIRE_DRAIN = 0.6       # скорость таяния прогресса вне ауры (сек/сек)
HB_HASTE_PER_LEVEL = 0.20    # Haste: кулдауны быстрее на 20% за уровень

# Two Time: Second Life (вторая жизнь) — форма с крыльями
SECOND_LIFE_HP_FRAC = 0.5      # с какой долей максимума HP он возрождается
SECOND_LIFE_TIME = 12.0        # сколько длится форма (и Vulnerable)
SECOND_LIFE_INVULN = 2.0       # неуязвимость сразу после возрождения
SECOND_LIFE_VULNERABLE_MULT = 2.0  # во время формы входящий урон x2 (Vulnerable)
SECOND_LIFE_SPEED_TIME = 6.0   # ускорение после возрождения
