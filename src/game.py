import json
import math
import random
from collections import defaultdict
from dataclasses import dataclass, field

import pygame
import settings
from characters import draw_pizza_minion
from enemy import Enemy
from music_layers import KillerMusic, MapAmbientMusic, lms_duration_for, lms_track_for
from player import Player


REF_X0, REF_Y0, REF_W = 65, 25, 900
K = settings.WORLD_WIDTH / REF_W
MIN_THICK = 18
RAISED_SOLID_KINDS = {"mountain", "slab", "gray", "pillar", "crate", "castle", "fort", "blue",
                      "stall", "white", "yellow", "red", "stone"}
WIRE_COLORS = {
    "red": (236, 76, 82),
    "blue": (70, 156, 238),
    "yellow": (246, 205, 72),
    "green": (72, 204, 132),
}


def P(x: float, y: float) -> tuple[int, int]:
    return round((x - REF_X0) * K), round((y - REF_Y0) * K)


def R(x: float, y: float, w: float, h: float, thin: bool = False) -> pygame.Rect:
    px, py = P(x, y)
    pw, ph = round(w * K), round(h * K)
    if thin:  # тонкие стенки одной толщины, чтобы не сужать проходы при масштабировании
        if w <= h and w <= 14:
            px, pw = px + (pw - settings.THIN_WALL) // 2, settings.THIN_WALL
        elif h < w and h <= 14:
            py, ph = py + (ph - settings.THIN_WALL) // 2, settings.THIN_WALL
    rect = pygame.Rect(px, py, max(MIN_THICK, pw), max(MIN_THICK, ph))
    return rect.clip(pygame.Rect(0, 0, settings.WORLD_WIDTH, settings.WORLD_HEIGHT))


# ---------------------------------------------------------------- карта Brandon6875935's Place
BR_W, BR_H = 3200, 2400
GLASS_W, GLASS_H = settings.WORLD_WIDTH, settings.WORLD_HEIGHT
BR_FOREST = 120
BR_OBJ = 0.62
_BR_X0 = _BR_Y0 = BR_FOREST + 80
_BR_SX = (BR_W - 2 * _BR_X0) / 1180.0
_BR_SY = (BR_H - 2 * _BR_Y0) / 545.0


def _br_ac(x: float, y: float) -> tuple[float, float]:
    dx, dy = x - 465.0, y - 625.0
    return dx * 0.855 - dy * 0.519, dx * 0.519 + dy * 0.855


def _br_world(a: float, c: float) -> tuple[int, int]:
    a = max(5.0, min(1175.0, a))
    c = max(5.0, min(540.0, c))
    return int(_BR_X0 + a * _BR_SX), int(_BR_Y0 + c * _BR_SY)


def _br_rect(a: float, c: float, w: float, h: float, thin: bool = False) -> pygame.Rect:
    cx, cy = _br_world(a, c)
    pw = max(MIN_THICK, int(w * _BR_SX * BR_OBJ))
    ph = max(MIN_THICK, int(h * _BR_SY * BR_OBJ))
    if thin:
        if w <= h:
            pw = settings.THIN_WALL + 2
        else:
            ph = settings.THIN_WALL + 2
    r = pygame.Rect(0, 0, pw, ph)
    r.center = (cx, cy)
    return r.clip(pygame.Rect(0, 0, BR_W, BR_H))


BR_IMG_SCALE = 2
BR_CELL = 8
BR_IMG_PINS = {
    "gen": [[1125, 74], [871, 173], [883, 339], [726, 367], [1071, 399], [1202, 279], [1371, 386], [449, 347], [387, 555], [900, 683]],
    "med": [[709, 356], [1362, 363], [199, 721], [757, 742]],
    "cola": [[449, 329], [773, 206], [1061, 101], [1037, 390], [350, 571]],
    "surv": [[1020, 64], [839, 152], [1071, 128], [881, 288], [1105, 453], [737, 625], [1270, 416], [1393, 415]],
    "kill": [[228, 562], [261, 599], [321, 585], [184, 639], [230, 675], [317, 656]],
}

BR_SOLIDS = [
    ("castle", 1060, 140, 230, 170),
    ("fort", 470, 215, 55, 150), ("fort", 535, 285, 150, 50), ("fort", 598, 235, 45, 100),
    ("lbwall", 410, 35, 170, 14), ("lbwall", 330, 75, 14, 85), ("lbwall", 400, 115, 120, 14),
    ("lbwall", 1160, 440, 110, 14), ("lbwall", 1110, 490, 14, 100), ("lbwall", 1150, 525, 100, 14),
    ("blue", 105, 135, 70, 40), ("stall", 165, 90, 85, 40), ("crate", 95, 170, 26, 26),
    ("red", 240, 185, 55, 40), ("crate", 290, 215, 30, 28), ("white", 70, 262, 50, 45),
    ("red", 312, 262, 50, 42), ("blue", 285, 335, 40, 45), ("lbwall", 360, 365, 150, 14),
    ("yellow", 205, 445, 240, 100),
    ("pillar", 827, 239, 38, 38),
    ("stone", 628, 112, 50, 40), ("stone", 918, 288, 50, 40), ("stone", 722, 362, 50, 40),
    ("stone", 1041, 298, 50, 40), ("stone", 356, 222, 40, 40), ("stone", 648, 493, 50, 40),
    ("wood", 837, 58, 14, 70), ("wood", 748, 97, 14, 80), ("wood", 1048, 384, 14, 70),
    ("wood", 859, 398, 70, 14), ("wood", 965, 404, 14, 70), ("wood", 1004, 516, 70, 14),
    ("wood", 749, 472, 70, 14), ("wood", 432, 396, 14, 70), ("wood", 512, 399, 70, 14),
    ("wood", 593, 517, 14, 70), ("wood", 447, 520, 70, 14), ("wood", 338, 282, 70, 14),
    ("wood", 680, 150, 14, 60), ("wood", 900, 330, 14, 60), ("wood", 620, 300, 60, 14),
    ("wood", 1090, 330, 14, 70), ("wood", 700, 500, 60, 14), ("wood", 980, 200, 14, 60),
]

BR_GENERATORS = [(1503, 160), (1251, 260), (1262, 424), (1105, 454), (1451, 484), (1582, 367),
                 (1750, 473), (829, 433), (766, 640), (1280, 770)]
BR_MEDKITS = [(1088, 441), (1741, 449), (1136, 827), (578, 807)]
BR_COLAS = [(1152, 293), (1439, 185), (827, 412), (1416, 477), (729, 656)]
BR_SURVIVORS = [(1400, 150), (1219, 238), (1261, 374), (1451, 211), (1485, 541),
                (1116, 709), (1648, 501), (1770, 499)]
BR_KILLERS = [(607, 647), (701, 669), (640, 684), (563, 724), (609, 760), (697, 741)]

BR_PATHS = [
    [(1372, 205), (1380, 262), (1470, 360), (1560, 455), (1640, 590), (1560, 690), (1420, 770), (1250, 830), (1090, 905)],
    [(1330, 170), (1240, 225), (1130, 300), (1020, 390), (930, 470), (870, 540), (830, 610)],
    [(1190, 560), (1330, 500), (1450, 540), (1560, 610)],
    [(1000, 665), (1100, 720), (1210, 690), (1320, 640)],
    [(560, 590), (640, 560), (720, 560), (790, 520)],
]

BR_PALETTE = {
    "castle": ((30, 40, 70), (72, 98, 156), (250, 212, 72), (8, 10), 3),
    "fort": ((28, 34, 50), (84, 98, 130), (120, 136, 170), (8, 10), 3),
    "lbwall": ((70, 100, 100), (204, 226, 244), (150, 176, 208), (4, 6), 2),
    "wood": ((70, 50, 36), (150, 98, 70), (108, 68, 46), (3, 5), 2),
    "blue": ((30, 50, 90), (46, 112, 232), (150, 200, 255), (5, 7), 2),
    "stall": ((60, 90, 110), (162, 216, 242), (110, 160, 190), (5, 7), 2),
    "white": ((90, 90, 100), (236, 236, 244), (176, 176, 190), (5, 7), 2),
    "yellow": ((120, 100, 10), (242, 216, 44), (200, 170, 20), (8, 10), 3),
    "red": ((90, 20, 20), (222, 50, 56), (255, 230, 230), (5, 7), 2),
    "stone": ((60, 64, 76), (120, 126, 142), (168, 172, 188), (6, 8), 2),
    "pillar": ((40, 48, 64), (112, 132, 164), (170, 190, 220), (8, 12), 3),
    "crate": ((50, 70, 50), (238, 202, 92), (150, 120, 30), (4, 5), 2),
}

@dataclass
class GeneratorNode:
    rect: pygame.Rect
    progress: float = 0.0

    @property
    def done(self) -> bool:
        return self.progress >= 1.0


@dataclass
class TrailNode:
    x: float
    y: float
    ttl: float


@dataclass
class SlasherBleed:
    target: Player
    timer: float
    tick_timer: float = 1.0
    ticks_left: int = 5


@dataclass
class OneByOneProjectile:
    kind: str
    x: float
    y: float
    direction: tuple[float, float]
    speed: float
    timer: float
    origin: tuple[float, float]
    radius: float
    hit_targets: set[int] = field(default_factory=set)


@dataclass
class RottenMinion:
    rect: pygame.Rect
    pos_x: float
    pos_y: float
    hp: float = settings.ONEBYONE_MINION_HEALTH
    target: Player | None = None
    appearance: Player | None = None
    direction: tuple[float, float] = (1.0, 0.0)
    wander_direction: tuple[float, float] = (1.0, 0.0)
    wander_timer: float = 0.0
    attack_timer: float = 0.0
    path: list[tuple[int, int]] = field(default_factory=list)
    path_goal: tuple[int, int] | None = None
    path_timer: float = 0.0


@dataclass
class C00lkiddProjectile:
    x: float
    y: float
    direction: tuple[float, float]
    timer: float
    hit_targets: set[int] = field(default_factory=set)


@dataclass
class PizzaDeliveryBot:
    rect: pygame.Rect
    pos_x: float
    pos_y: float
    hp: float = settings.C00LKIDD_PIZZA_HEALTH
    timer: float = settings.C00LKIDD_PIZZA_LIFETIME
    spawn_lock: float = settings.C00LKIDD_PIZZA_SPAWN_LOCK
    target: Player | None = None
    direction: tuple[float, float] = (1.0, 0.0)
    path: list[tuple[int, int]] = field(default_factory=list)
    path_goal: tuple[int, int] | None = None
    path_timer: float = 0.0


@dataclass
class CorruptTrap:
    x: float
    y: float
    radius: float


@dataclass
class PickupItem:
    kind: str
    rect: pygame.Rect


@dataclass
class ElliotPizza:
    owner: Player
    rect: pygame.Rect
    timer: float
    highlight_timer: float
    healing_multiplier: float


@dataclass
class ElliotPizzaHealing:
    owner: Player
    target: Player
    remaining_heal: float
    timer: float
    large_hp_damage_events: int
    rush_charge_awarded: bool = False


@dataclass
class DifficultyProfile:
    name: str
    player_hp: float
    killer_speed: float
    round_time: float
    trap_max: int


@dataclass
class BotSurvivor:
    player: Player
    character_id: str
    hp: float
    repair_target: GeneratorNode | None = None
    invuln_timer: float = 0.0
    dead: bool = False
    known_generators: set[int] = field(default_factory=set)
    scout_goal: tuple[int, int] | None = None
    repair_stage_timer: float = 0.0
    protective: bool = False
    corrupt_timer: float = 0.0
    corrupt_slow_timer: float = 0.0
    navigation_path: list[tuple[int, int]] = field(default_factory=list)
    navigation_goal: tuple[int, int] | None = None
    navigation_end: tuple[float, float] | None = None
    navigation_repath_timer: float = 0.0
    navigation_stuck_timer: float = 0.0
    flee_goal: tuple[int, int] | None = None
    flee_rethink_timer: float = 0.0
    protecting_target: Player | None = None
    retreating: bool = False
    lms_tasks_cancelled: bool = False


@dataclass
class BuilderConstruction:
    owner: Player
    kind: str
    rect: pygame.Rect
    timer: float
    damage_events: int
    ability_slot: int


@dataclass
class BuilderStructure:
    owner: Player
    kind: str
    rect: pygame.Rect
    hp: float
    max_hp: float
    fire_timer: float = 0.0
    direction: tuple[float, float] = (1.0, 0.0)


@dataclass
class SurvivorClone:
    owner: Player
    player: Player
    timer: float
    mode: str
    direction: tuple[float, float]
    initial_move_timer: float
    mode_timer: float
    destination: tuple[int, int] | None = None
    path: list[tuple[int, int]] = field(default_factory=list)
    path_retry_timer: float = 0.0
    stuck_timer: float = 0.0


class Game:
    def __init__(self):
        pygame.init()
        self.music = KillerMusic()
        self.ambient_music = MapAmbientMusic()
        pygame.display.set_caption(settings.GAME_TITLE)

        self.view_surface = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT))
        self.hitbox_surface = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT), pygame.SRCALPHA)
        self.canvas = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
        self.overlay_surface = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)

        self.fullscreen = settings.FULLSCREEN
        self.screen = self._create_window(settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)

        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 26)
        self.small_font = pygame.font.SysFont(None, 20)
        self.big_font = pygame.font.SysFont(None, 44)
        self._init_hud()
        self._gen_sprites: dict = {}
        self.running = True
        self.difficulty = "NORMAL"
        self.survivor_index = 0
        self.killer_index = 0
        self.map_index = 0
        self.bot_count = random.randint(settings.SURVIVOR_BOT_MIN, settings.SURVIVOR_BOT_MAX)
        self.mode = "CLASSIC"
        self.menu_open = True
        self.score_combo = 1.0
        self.combo_timer = 0.0

        self._build_glass_houses_map()
        self.best_score = self._load_highscore()
        self.paused = False
        self.spectating = False
        self.spectated_bot: BotSurvivor | None = None
        self.player_is_killer = False
        self.killer_m1_timer = 0.0
        self.killer_m1_cooldown = 0.0
        self.killer_m1_direction = (1.0, 0.0)
        self.lms_active = False
        self.lms_tracking_timer = settings.LMS_TRACKING_INTERVAL
        self.lms_reveal_timer = 0.0
        self.lms_killer_reveal_pos: tuple[int, int] | None = None
        self.killer_focus: Player | None = None
        self._killer_focus_snapshot: tuple[int, int, int] | None = None
        self._killer_focus_velocity = (0.0, 0.0)
        self.lms_locked_target: Player | None = None
        self.lms_sparing_target: Player | None = None
        self.killer_last_seen: pygame.Rect | None = None
        self.clones: list[SurvivorClone] = []
        self.clone_fallback_speed = False
        self.skillcheck_generator: GeneratorNode | None = None
        self.skillcheck_connections: set[str] = set()
        self.skillcheck_selected: str | None = None
        self.skillcheck_right_order: list[str] = []
        self.skillcheck_status = ""
        self.skillcheck_status_timer = 0.0
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.layout = "glass"
        self.br_image_mode = False
        self._br_surface = None
        self.reset()
        self.map_choice = -1  # -1 = случайная карта
        self._open_lobby()
        self.loading_timer = self.LOADING_TIME
        self._loading_image = None
        self._lobby_surface = self._build_lobby_surface()

    # ---------------- Glass Houses по скриншоту карты (все числа: пиксели скриншота) ----------------
    GH_K = 2.95
    GH_MOUNTAIN = (1310, 648, 278, 357)  # гора с крышей
    # непроходимые объекты: x, y, ширина, высота, цвет
    GH_WALLS = (
        (700,98,10,45,0), (700,128,66,12,0), (690,214,44,12,0), (750,214,72,12,0), (813,140,10,80,0),
        (762,160,8,32,0), (906,150,7,55,0), (1095,162,46,14,0), (905,225,7,70,0), (905,285,40,10,0),
        (997,381,48,8,0), (997,381,7,36,0), (853,588,36,8,0), (886,590,8,68,0), (816,720,30,8,0),
        (837,720,9,52,0), (837,765,144,9,0), (627,785,9,55,0), (627,835,55,9,0), (703,835,42,9,0),
        (735,794,10,50,0), (1022,892,6,75,0), (1286,95,8,50,0), (1286,142,32,8,0), (1310,145,7,222,0),
        (835,300,34,52,1), (835,327,68,26,1), (1100,285,24,66,1), (1073,316,56,36,1), (1150,685,38,58,1),
        (1118,690,70,26,1), (706,398,112,45,2), (706,472,112,38,2), (706,443,34,29,2), (782,443,36,29,2),
        (908,833,48,80,3), (956,875,38,38,3), (1033,483,54,55,4), (938,75,44,68,5), (980,80,38,48,5),
        (588,905,75,100,5), (650,937,54,68,5), (704,965,98,36,5), (1405,62,65,290,5), (1470,45,110,100,6),
        (1470,240,100,112,5), (1405,355,165,45,5), (1205,412,108,66,5), (1313,398,70,66,5),
        (1500,450,48,32,5), (586,703,26,32,2), (1163,462,22,26,7), (1170,500,22,18,7),
    )
    GH_COLORS = ((214,208,190), (190,194,208), (132,134,150), (210,204,186), (226,212,100),
                 (156,128,114), (128,132,148), (224,190,70))
    GH_TREES = (  # x, y, радиус, вид
        (717,252,10,1), (810,270,10,0), (957,228,10,0), (1053,210,10,0), (998,279,10,1), (725,324,10,0),
        (873,414,10,0), (947,408,10,1), (1132,386,10,1), (1170,416,10,0), (904,490,15,2), (799,592,10,0),
        (971,596,10,0), (1064,627,10,0), (719,696,10,0), (937,697,10,0), (1083,701,10,1), (787,776,16,2),
        (1112,838,16,2), (1208,822,10,0), (1231,849,10,0), (817,879,10,0), (1087,881,10,0), (1193,919,10,1),
    )
    # пещера внутри горы: стены с проходами слева и сверху, ящики
    GH_CAVE_WALLS = (
        (1310,648,62,30), (1426,648,162,30), (1310,678,28,88), (1310,834,28,171),
        (1560,678,28,327), (1338,977,222,28),
    )
    GH_CRATES = ((1452,745,22,22), (1474,738,22,22), (1474,760,22,22), (1370,720,60,14))
    GH_LAMPS = ((1400,730), (1520,715), (1350,900), (1540,900))
    GH_OUTDOOR_LAMPS = ((760,180), (990,330), (1100,520), (760,620), (930,800), (1230,640), (1300,300))

    def _gh_pt(self, x: float, y: float) -> tuple[int, int]:
        return round((x - 635) * self.GH_K), round((y - 60) * self.GH_K)

    def _gh_rect(self, x, y, w, h) -> pygame.Rect:
        return pygame.Rect(*self._gh_pt(x, y), round(w * self.GH_K), round(h * self.GH_K))

    def _build_glass_houses_map(self) -> None:
        ww, wh = settings.WORLD_WIDTH, settings.WORLD_HEIGHT
        left, top = self._gh_pt(655, 92)
        right, bottom = self._gh_pt(1578, 1004)
        self.border_walls = [
            pygame.Rect(0, 0, ww, top), pygame.Rect(0, bottom, ww, wh - bottom),
            pygame.Rect(0, 0, left, wh), pygame.Rect(right, 0, ww - right, wh),
        ]
        solid = [self._gh_rect(*w[:4]) for w in self.GH_WALLS + self.GH_CAVE_WALLS + self.GH_CRATES]
        for x, y, radius, _ in self.GH_TREES:
            solid.append(self._gh_rect(x - 4, y - 4, 8, 8))
        self.solids, self.trees, self.bushes = [], [], []
        self.glass_house = self.pillar = self.pink_zone = self.big_mountain_floor = self.bridge = pygame.Rect(0, 0, 1, 1)
        self.base_walls = self.border_walls + solid
        self._compute_reachable()

        def spots(*points):
            return [self._snap(self._gh_pt(*p)) for p in points]

        self.generator_spots = spots((808,172), (712,450), (1277,135), (1328,214), (1096,512),
                                     (1349,629), (880,750), (932,892), (1352,937))
        self.survivor_spawns = spots((734,195), (806,196), (817,417), (815,498), (882,589),
                                     (833,725), (672,805), (897,904))
        self.killer_spawns = spots((1376,146), (1480,512), (1513,813))
        self.medkit_spots = spots((714,119), (702,449), (1007,384), (1356,847))
        self.cola_spots = spots((659,719), (981,888), (1392,226), (1451,445))
        self.item_spots = self.medkit_spots + self.cola_spots
        self._gh_roof = None

    def _gh_lamp(self, surf, pos, radius: int = 190) -> None:
        glow = pygame.Surface((radius * 2, radius * 2))
        for n in range(10):
            glow.fill((0, 0, 0))
            pygame.draw.circle(glow, (11, 6, 1), (radius, radius), radius - n * radius // 11)
            surf.blit(glow, (pos[0] - radius, pos[1] - radius), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.circle(surf, (255, 150, 50), pos, 13)
        pygame.draw.circle(surf, (255, 230, 150), pos, 6)

    def _gh_block(self, surf, rect, color, lift: int = 14) -> None:
        pygame.draw.rect(surf, (40, 60, 52), rect.move(lift, lift))
        pygame.draw.rect(surf, color, rect)
        pygame.draw.rect(surf, tuple(c * 2 // 3 for c in color), rect, 4)

    def _render_world_surface(self) -> pygame.Surface:
        R_ = self._gh_rect
        surf = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT))
        surf.fill((70, 70, 70))
        surf.fill((124, 146, 186), R_(640, 66, 958, 952))  # голубая ограда
        surf.fill((88, 164, 124), R_(668, 100, 902, 892))
        surf.fill((178, 160, 172), R_(1208, 108, 100, 134))
        surf.fill((178, 160, 172), R_(1238, 242, 70, 140))
        surf.fill((156, 128, 114), R_(1288, 90, 120, 292))
        surf.fill((156, 128, 114), R_(1300, 372, 80, 92))
        for x, y in ((892,186), (734,203), (672,815), (1008,857), (999,931)):
            surf.fill((80, 224, 224), R_(x - 7, y - 7, 15, 15))
        for x, y, w, h, c in self.GH_WALLS:
            self._gh_block(surf, R_(x, y, w, h), self.GH_COLORS[c])
        for x, y in ((1237,183), (1283,324), (1330,182), (1380,260), (1422,116), (1430,308), (1255,466), (1490,606), (1528,511)):
            for n in range(3):
                pygame.draw.rect(surf, (86, 122, 104), R_(x - 13 + n * 4, y - 13 + n * 4, 26 - n * 8, 26 - n * 8), 8)
        for x, y, radius, kind in self.GH_TREES:
            center, r = self._gh_pt(x, y), round(radius * self.GH_K)
            color = ((170, 200, 180), (190, 196, 90), (84, 118, 108))[kind]
            pygame.draw.circle(surf, (46, 96, 76), (center[0] + 6, center[1] + 34), r)
            pygame.draw.circle(surf, color, center, r)
            pygame.draw.circle(surf, tuple(min(255, c + 30) for c in color), (center[0] - r // 3, center[1] - r // 3), r // 3)
        # внутри горы: металлический пол, красная лестница, ящики
        cave = R_(*self.GH_MOUNTAIN)
        surf.fill((74, 62, 60), cave)
        for y in range(cave.top, cave.bottom, 34):
            for x in range(cave.left, cave.right, 34):
                pygame.draw.rect(surf, (94, 80, 74), (x + 4, y + 4, 26, 26), 3)
        for i in range(8):
            step = R_(1368 + i * 20, 930, 19, 46)
            surf.fill((150, 40 + i * 3, 34), step)
            pygame.draw.circle(surf, (184, 66, 52), step.center, 12)
        for x, y, w, h in self.GH_CAVE_WALLS:
            self._gh_block(surf, R_(x, y, w, h), (150, 108, 84))
        for x, y, w, h in self.GH_CRATES:
            self._gh_block(surf, R_(x, y, w, h), (206, 160, 62), 8)
        self._gh_bridge(surf, R_(1422, 420, 42, 340))
        for x, y in self.GH_LAMPS + self.GH_OUTDOOR_LAMPS:
            self._gh_lamp(surf, self._gh_pt(x, y))
        return surf

    def _gh_bridge(self, surf, rect) -> None:
        pygame.draw.rect(surf, (178, 84, 90), rect)
        for y in range(rect.top, rect.bottom, 54):
            pygame.draw.line(surf, (222, 208, 196), (rect.left, y), (rect.right, y), 8)
        pygame.draw.rect(surf, (222, 208, 196), rect, 8)

    def _build_gh_roof(self) -> pygame.Surface:
        area = self._gh_rect(*self.GH_MOUNTAIN)
        roof = pygame.Surface(area.size)
        roof.fill((150, 118, 102))

        def local(x, y, w, h):
            return self._gh_rect(x, y, w, h).move(-area.x, -area.y)

        pygame.draw.rect(roof, (134, 138, 158), local(1338, 685, 232, 240))
        pygame.draw.rect(roof, (104, 82, 72), local(1310, 648, 278, 357), 10)
        pygame.draw.rect(roof, (170, 84, 90), local(1384, 762, 22, 128))
        pygame.draw.rect(roof, (210, 214, 222), local(1452, 851, 20, 22))
        pygame.draw.rect(roof, (230, 204, 80), local(1472, 854, 22, 16))
        pygame.draw.rect(roof, (190, 60, 56), local(1424, 855, 28, 14))
        self._gh_bridge(roof, local(1422, 648, 42, 112))
        for door in (local(1372, 648, 54, 12), local(1310, 766, 12, 68)):  # входы
            roof.fill((30, 18, 14), door)
        return roof

    def _draw_gh_roof_and_light(self, cam_x: int, cam_y: int) -> None:
        if self.layout != "glass":
            return
        area = self._gh_rect(*self.GH_MOUNTAIN)
        viewer = self.enemy if self.player_is_killer else self._viewed_survivor()
        if not area.collidepoint(viewer.rect.center):
            if self._gh_roof is None:
                self._gh_roof = self._build_gh_roof()
            self.view_surface.blit(self._gh_roof, (area.x - cam_x, area.y - cam_y))
        # закатный оранжево-красный свет и лёгкая дымка
        self.view_surface.fill((205, 150, 130), special_flags=pygame.BLEND_RGB_MULT)
        self.view_surface.fill((30, 8, 0), special_flags=pygame.BLEND_RGB_ADD)

    # ---------------- Карта Horror Hotel (картинка + проходимые зоны) ----------------
    HOTEL_SCALE = 5
    HOTEL_FLOOR = ((322, 90, 634, 196), (430, 215, 548, 292), (386, 228, 428, 298), (552, 225, 708, 296), (348, 310, 585, 370), (388, 380, 586, 448), (508, 452, 582, 518), (594, 302, 858, 524), (712, 100, 778, 298), (692, 96, 790, 150), (650, 170, 705, 218), (780, 170, 838, 215), (638, 112, 692, 155), (450, 190, 490, 230), (390, 190, 425, 235), (625, 120, 650, 155), (415, 255, 440, 280), (540, 250, 560, 280), (480, 285, 505, 320), (620, 290, 650, 310), (575, 320, 600, 345), (480, 362, 505, 390), (525, 440, 550, 460), (578, 395, 602, 420), (700, 255, 720, 285), (700, 185, 720, 212), (770, 185, 790, 212), (685, 115, 700, 145), (735, 290, 765, 310))  # x1, y1, x2, y2 в координатах скриншота
    HOTEL_SPOTS = {'gen': [(406, 134), (577, 139), (456, 227), (573, 272), (577, 303), (520, 425), (678, 455), (731, 93), (793, 195), (768, 222)], 'med': [(708, 101), (510, 169), (793, 325)], 'cola': [(652, 112), (781, 121), (507, 257), (564, 273), (395, 345), (731, 375), (774, 425), (658, 436), (535, 464)], 'surv': [(765, 96), (735, 143), (736, 192), (789, 180), (779, 383), (829, 390), (672, 434), (699, 469)], 'kill': [(499, 107), (388, 151), (418, 212)]}

    def _hotel_pt(self, x: int, y: int) -> tuple[int, int]:
        return (x - 295) * self.HOTEL_SCALE, (y - 41) * self.HOTEL_SCALE

    def _build_hotel_map(self) -> None:
        k, step = self.HOTEL_SCALE, 5
        walls, open_runs = [], {}
        for y in range(41, 599 + step, step):
            runs, start = set(), None
            for x in range(295, 896 + step, step):
                cx, cy = x + step / 2, y + step / 2
                solid = x < 896 and not any(a <= cx < c and b <= cy < d for a, b, c, d in self.HOTEL_FLOOR)
                if solid and start is None:
                    start = x
                elif not solid and start is not None:
                    runs.add((start, x))
                    start = None
            for run in list(open_runs):
                if run not in runs:  # склеиваем одинаковые полосы в один прямоугольник
                    top = open_runs.pop(run)
                    walls.append(pygame.Rect(*self._hotel_pt(run[0], top), (run[1] - run[0]) * k, (y - top) * k))
            for run in runs:
                open_runs.setdefault(run, y)
        walls += [pygame.Rect(*self._hotel_pt(a, top), (b - a) * k, (599 + 2 * step - top) * k)
                  for (a, b), top in open_runs.items()]
        ww, wh, edge = settings.WORLD_WIDTH, settings.WORLD_HEIGHT, settings.BORDER_SIZE
        self.border_walls = [pygame.Rect(0, 0, ww, edge), pygame.Rect(0, wh - edge, ww, edge),
                             pygame.Rect(0, 0, edge, wh), pygame.Rect(ww - edge, 0, edge, wh)]
        self.solids, self.trees, self.bushes, self.br_floors = [], [], [], []
        self.glass_house = self.pillar = self.pink_zone = self.big_mountain_floor = self.bridge = pygame.Rect(0, 0, 1, 1)
        walls += [self._hotel_rect(x, y, x + w, y + h) for _, x, y, w, h in self.HOTEL_PROPS if w]
        self.base_walls = self.border_walls + walls
        self._compute_reachable()
        spots = {key: [self._snap(self._hotel_pt(*p)) for p in value] for key, value in self.HOTEL_SPOTS.items()}
        self.generator_spots = spots["gen"]
        self.survivor_spawns = spots["surv"]
        self.killer_spawns = spots["kill"]
        self.medkit_spots, self.cola_spots = spots["med"], spots["cola"]
        self.item_spots = spots["med"] + spots["cola"]
        self._hotel_surface = None
        self.world_surface = self._render_hotel_surface()

    # мебель и декор: вид, x, y, ширина, высота (в тех же координатах, все непроходимые)
    HOTEL_PROPS = (
        ("column", 360, 110, 12, 12), ("column", 430, 165, 12, 12), ("column", 470, 110, 12, 12),
        ("column", 545, 165, 12, 12), ("column", 610, 110, 12, 12), ("table", 465, 250, 34, 18),
        ("counter", 615, 255, 56, 14), ("table", 665, 278, 16, 16), ("sofa", 370, 318, 36, 12),
        ("sofa", 530, 355, 36, 12), ("table", 440, 335, 18, 18), ("column", 450, 400, 10, 10),
        ("column", 540, 430, 10, 10), ("bed", 555, 478, 20, 32), ("tree", 620, 340, 10, 10),
        ("tree", 660, 390, 10, 10), ("tree", 640, 480, 10, 10), ("tree", 700, 330, 10, 10),
        ("tree", 745, 425, 10, 10), ("tree", 720, 500, 10, 10), ("tree", 820, 340, 10, 10),
        ("tree", 815, 470, 10, 10), ("tree", 760, 340, 10, 10),
    )
    HOTEL_ROOMS = (  # цвет пола и плитки по порядку первых комнат в HOTEL_FLOOR
        ((44, 92, 160), (52, 106, 176)), ((28, 32, 66), (34, 39, 78)), ((78, 54, 122), (90, 64, 138)),
        ((206, 170, 196), (220, 186, 210)), ((128, 34, 40), (142, 42, 48)), ((138, 102, 70), (150, 113, 78)),
        ((48, 30, 70), (214, 206, 224)), ((62, 112, 82), (68, 122, 88)), ((104, 72, 50), (116, 82, 57)),
        ((120, 88, 62), (132, 98, 70)), ((150, 40, 40), (164, 50, 48)), ((150, 40, 40), (164, 50, 48)),
        ((50, 96, 60), (58, 106, 68)),
    )

    def _hotel_rect(self, x1: int, y1: int, x2: int, y2: int) -> pygame.Rect:
        k = self.HOTEL_SCALE
        return pygame.Rect(*self._hotel_pt(x1, y1), (x2 - x1) * k, (y2 - y1) * k)

    def _render_hotel_surface(self) -> pygame.Surface:
        if self._hotel_surface is not None:
            return self._hotel_surface
        surf = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT))
        surf.fill((14, 12, 22))
        rnd = random.Random(404)
        rooms = [self._hotel_rect(*r) for r in self.HOTEL_FLOOR]
        for room in rooms:  # стены с кромкой
            pygame.draw.rect(surf, (48, 36, 52), room.inflate(50, 50), border_radius=8)
            pygame.draw.rect(surf, (112, 92, 108), room.inflate(22, 22), border_radius=4)
        for i, room in enumerate(rooms):
            base, alt = self.HOTEL_ROOMS[i] if i < len(self.HOTEL_ROOMS) else ((96, 70, 56), (108, 80, 62))
            surf.fill(base, room)
            surf.set_clip(room)
            size = 40 if i in (0, 3, 6) else 64
            for row, y in enumerate(range(room.top, room.bottom, size)):
                for col, x in enumerate(range(room.left, room.right, size)):
                    if i in (7, 12):  # трава
                        for _ in range(5):
                            pygame.draw.circle(surf, alt, (x + rnd.randrange(size), y + rnd.randrange(size)), rnd.randint(4, 9))
                    elif (row + col) % 2 == 0:
                        surf.fill(alt, (x, y, size - 2, size - 2))
            if i == 4:  # ковровая дорожка
                pygame.draw.rect(surf, (196, 156, 84), room.inflate(-60, -110), 8)
            surf.set_clip(None)
        pit = self._hotel_rect(330, 140, 385, 192)  # бассейн с шариками (проходимый)
        pygame.draw.rect(surf, (30, 60, 120), pit, border_radius=20)
        for _ in range(230):
            pos = (rnd.randint(pit.left + 10, pit.right - 10), rnd.randint(pit.top + 10, pit.bottom - 10))
            pygame.draw.circle(surf, rnd.choice(((230, 70, 70), (240, 210, 70), (80, 200, 110), (90, 150, 240))), pos, 9)
        for kind, x, y, w, h in self.HOTEL_PROPS:
            if not w:
                continue
            r = self._hotel_rect(x, y, x + w, y + h)
            pygame.draw.ellipse(surf, (20, 16, 26), r.move(10, 14))  # тень
            if kind == "tree":
                for dx, dy, rad, col in ((0, 0, 62, (30, 70, 45)), (-14, -12, 42, (44, 94, 58)), (10, -20, 26, (62, 118, 70))):
                    pygame.draw.circle(surf, col, (r.centerx + dx, r.centery + dy), rad)
            elif kind == "column":
                pygame.draw.circle(surf, (190, 172, 80), r.center, r.width // 2 + 4)
                pygame.draw.circle(surf, (236, 222, 130), r.center, r.width // 2 - 10)
            elif kind == "bed":
                pygame.draw.rect(surf, (150, 80, 170), r, border_radius=12)
                pygame.draw.rect(surf, (236, 232, 240), (r.x + 10, r.y + 10, r.width - 20, 36), border_radius=8)
            else:
                color = {"table": (110, 74, 46), "counter": (164, 112, 130), "sofa": (60, 70, 120)}[kind]
                pygame.draw.rect(surf, color, r, border_radius=14)
                pygame.draw.rect(surf, (220, 190, 150), r.inflate(-16, -16), 3, border_radius=10)
        for x, y in ((350, 90), (600, 90), (460, 230), (640, 240), (380, 340), (560, 340), (420, 410),
                     (545, 410), (740, 130), (740, 250), (630, 320), (840, 320), (700, 450), (810, 500)):
            center = self._hotel_pt(x, y)  # лампы
            glow = pygame.Surface((360, 360))
            for n in range(9):
                glow.fill((0, 0, 0))
                pygame.draw.circle(glow, (6, 5, 3), (180, 180), 180 - n * 19)
                surf.blit(glow, (center[0] - 180, center[1] - 180), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surf, (255, 232, 160), center, 10)
        self._hotel_surface = surf
        return surf

    # ---------------- Yorick's Resting Place (числа: пиксели скриншота) ----------------
    YR_K = 2.9
    YR_TOP = ((122,355), (380,305), (550,265), (580,195), (880,180), (1158,310))    # край скал и забора
    YR_BOTTOM = ((122,705), (620,705), (1158,575))                                  # нижняя стена
    YR_BLOCKS = (  # x, y, ширина, высота
        (592,120,258,75),   # особняк
        (625,195,62,45), (598,245,118,62), (650,300,60,42),                          # центральная скала
        (482,338,30,52), (515,330,42,88), (235,398,58,55), (722,315,62,120),
        (640,445,62,230), (702,470,80,150), (790,452,90,105), (885,475,75,80),
        (975,455,130,58), (1026,278,30,68),
    )
    YR_FENCE = ((290,560,8,35), (290,560,70,8), (398,540,60,8), (450,545,8,35), (458,572,95,8), (548,580,8,32),
                (505,640,45,8), (505,640,8,40), (215,655,8,30), (222,678,95,8), (222,655,55,8))
    YR_TREES = (  # x, y, цвет
        (160,373,0), (227,351,1), (295,368,2), (141,410,3), (151,459,1), (187,477,4), (163,547,5), (260,528,6),
        (158,617,2), (331,463,4), (445,325,5), (461,383,2), (549,412,4), (623,405,1), (606,343,6), (636,367,1),
        (568,500,2), (557,540,6), (514,586,1), (620,611,2), (558,214,2), (568,123,4), (698,208,2), (866,141,3),
        (877,170,1), (851,346,2), (838,400,2), (881,392,1), (893,430,4), (943,413,5), (917,279,1), (960,301,5),
        (1014,312,4), (999,346,1), (1061,357,5), (1116,335,5), (1066,286,2),
    )
    YR_TREE_COLORS = ((128,112,44), (110,44,34), (196,164,104), (26,56,30), (132,116,90), (216,84,26), (90,18,12))
    YR_RIVER = (((325,340), (385,440), (430,455), (465,510), (640,465), (760,438), (760,400)),
                ((760,438), (690,375), (650,350)), ((820,255), (870,295), (810,305), (900,360), (1000,430), (1158,398)))

    def _yr_pt(self, x: float, y: float) -> tuple[int, int]:
        return round((x - 122) * self.YR_K), round(y * self.YR_K)

    def _yr_rect(self, x, y, w, h) -> pygame.Rect:
        return pygame.Rect(*self._yr_pt(x, y), round(w * self.YR_K), round(h * self.YR_K))

    @staticmethod
    def _yr_line(points, x: float) -> float:
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            if x <= x2:
                return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
        return points[-1][1]

    def _build_yorick_map(self) -> None:
        ww, wh, edge = settings.WORLD_WIDTH, settings.WORLD_HEIGHT, settings.BORDER_SIZE
        walls = [pygame.Rect(0, 0, ww, edge), pygame.Rect(0, wh - edge, ww, edge),
                 pygame.Rect(0, 0, edge, wh), pygame.Rect(ww - edge, 0, edge, wh)]
        for x in range(122, 1158, 16):
            top, bottom = self._yr_line(self.YR_TOP, x + 8), self._yr_line(self.YR_BOTTOM, x + 8)
            walls += [self._yr_rect(x, 0, 17, top), self._yr_rect(x, bottom, 17, 725 - bottom)]
        self.border_walls = walls
        solid = [self._yr_rect(*b) for b in self.YR_BLOCKS + self.YR_FENCE]
        solid += [self._yr_rect(x - 4, y + 6, 8, 8) for x, y, _ in self.YR_TREES]
        solid.append(self._yr_rect(362, 598, 40, 52))  # старое дерево на кладбище
        self.solids, self.trees, self.bushes = [], [], []
        self.glass_house = self.pillar = self.pink_zone = self.big_mountain_floor = self.bridge = pygame.Rect(0, 0, 1, 1)
        self.base_walls = walls + solid
        self._compute_reachable()

        def spots(*points):
            return [self._snap(self._yr_pt(*p)) for p in points]

        self.generator_spots = spots((510,215), (815,263), (533,400), (750,290), (1023,375), (160,500), (365,532), (280,650), (1060,440))
        self.survivor_spawns = spots((603,210), (773,216), (921,240), (528,294), (394,482), (667,404), (955,393), (346,590))
        self.killer_spawns = spots((520,240), (840,215), (200,420))
        self.medkit_spots = spots((585,447), (543,565), (1075,375))
        self.cola_spots = spots((410,625), (880,412), (925,300))
        self.item_spots = self.medkit_spots + self.cola_spots
        self._yr_surface = None
        self.world_surface = self._render_yorick_surface()

    def _render_yorick_surface(self) -> pygame.Surface:
        if self._yr_surface is not None:
            return self._yr_surface
        P_, R_, K_ = self._yr_pt, self._yr_rect, self.YR_K
        surf = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT))
        surf.fill((12, 8, 4))
        rnd = random.Random(13)
        ground = [P_(x, y) for x, y in self.YR_TOP + self.YR_BOTTOM[::-1]]
        pygame.draw.polygon(surf, (30, 52, 22), ground)
        pygame.draw.polygon(surf, (88, 24, 16), [P_(*p) for p in ((550,265), (580,195), (880,180), (990,230), (820,250), (720,285))])

        def cliff(x, y, w, h):  # скала из неровных столбов
            surf.fill((74, 16, 10), R_(x, y, w, h))
            for cx in range(int(x), int(x + w), 18):
                drop = rnd.randint(0, 14)
                col = R_(cx, y + drop, min(17, x + w - cx), max(6, h - drop - rnd.randint(0, 10)))
                pygame.draw.rect(surf, (rnd.randint(84, 118), 20, 12), col, border_radius=6)
                pygame.draw.rect(surf, (52, 10, 6), col, 4, border_radius=6)

        for x in range(122, 1158, 48):
            top, bottom = self._yr_line(self.YR_TOP, x + 24), self._yr_line(self.YR_BOTTOM, x + 24)
            cliff(x, 30, 48, top - 34)
            cliff(x, bottom, 48, 40)
        for path in self.YR_RIVER:  # фиолетовая река: берег и вода
            for width, color in ((46, (84, 22, 14)), (34, (66, 12, 66))):
                pts = [P_(*p) for p in path]
                pygame.draw.lines(surf, color, False, pts, round(width * K_))
                for p in pts:
                    pygame.draw.circle(surf, color, p, round(width * K_ / 2))
        for x, y, w, h in ((228,80,130,100), (268,175,82,165)):  # водопад
            surf.fill((84, 14, 92), R_(x, y, w, h))
            for i in range(x + 6, int(x + w - 4), 13):
                pygame.draw.line(surf, (112, 30, 122), P_(i, y + 4), P_(i, y + h - 4), 9)
        for x in range(122, 550, 9):  # железный забор вдоль скал
            y = self._yr_line(self.YR_TOP, x)
            if not 300 < x < 366:
                pygame.draw.line(surf, (14, 8, 8), P_(x, y - 16), P_(x, y), 7)
        for x, y in ((410,445), (955,398)):  # мостики
            for i in range(6):
                pygame.draw.rect(surf, (168, 116, 110), R_(x - 42 + i * 14, y - 12 - (3 - abs(i - 2.5)) * 3, 13, 26))
        # особняк с крышей и крыльцом
        surf.fill((22, 22, 30), R_(592, 110, 258, 85))
        pygame.draw.polygon(surf, (150, 82, 86), [P_(*p) for p in ((592,70), (640,35), (790,25), (850,100), (770,100), (680,125))])
        for x in (700, 752, 780):
            surf.fill((206, 104, 36), R_(x, 130, 10, 20))
        surf.fill((224, 118, 42), R_(592, 90, 30, 95))
        surf.fill((168, 96, 90), R_(770, 135, 80, 16))
        for x in (772, 795, 822, 844):
            surf.fill((232, 134, 50), R_(x, 150, 5, 40))
        surf.fill((150, 30, 20), R_(798, 165, 22, 36))
        surf.fill((74, 16, 10), R_(645, 30, 22, 95))  # шпиль
        for block in self.YR_BLOCKS[1:]:
            pygame.draw.rect(surf, (16, 24, 10), R_(*block).move(20, 24))
            cliff(*block)
        # кладбище: дорожки, ограда, надгробия, дерево
        pygame.draw.polygon(surf, (132, 82, 74), [P_(*p) for p in ((300,650), (390,570), (520,600), (500,690), (370,700))])
        for x, y, w, h in self.YR_FENCE:
            surf.fill((188, 130, 118), R_(x, y, w, h))
        pygame.draw.lines(surf, (188, 130, 118), False, [P_(*p) for p in ((418,560), (418,532), (452,532), (452,560))], 24)
        for x, y in ((270,625), (280,665), (345,588), (490,610), (500,650), (470,690)):
            pygame.draw.rect(surf, (206, 164, 152), R_(x, y, 15, 10), border_radius=8)
        surf.fill((70, 34, 18), R_(366, 588, 30, 68))
        for x, y in ((370,585), (400,615), (395,645)):
            pygame.draw.circle(surf, (22, 44, 22), P_(x, y), 62)
        surf.fill((198, 150, 144), R_(1062, 405, 40, 16))  # беседка
        for x in (1065, 1095):
            surf.fill((198, 150, 144), R_(x, 420, 5, 30))
        for x, y, c in self.YR_TREES:
            pygame.draw.circle(surf, (14, 24, 10), P_(x + 6, y + 14), 30)
            surf.fill((96, 36, 24), R_(x - 3, y, 7, 22))
            pygame.draw.circle(surf, self.YR_TREE_COLORS[c], P_(x, y), 38)
            pygame.draw.circle(surf, tuple(min(255, v + 30) for v in self.YR_TREE_COLORS[c]), P_(x - 4, y - 4), 14)
        surf.fill((235, 185, 185), special_flags=pygame.BLEND_RGB_MULT)  # красноватый полумрак
        self._yr_surface = surf
        return surf

    def _ensure_map(self, map_id: str) -> None:
        want = {"brandon_place": "brandon", "horror_hotel": "hotel", "yorick": "yorick"}.get(map_id, "glass")
        if want == self.layout:
            return
        self.layout = want
        if want == "brandon":
            settings.WORLD_WIDTH, settings.WORLD_HEIGHT = self._br_dims()
        elif want == "yorick":
            settings.WORLD_WIDTH, settings.WORLD_HEIGHT = round(1036 * self.YR_K), round(720 * self.YR_K)
        elif want == "hotel":
            settings.WORLD_WIDTH, settings.WORLD_HEIGHT = 601 * self.HOTEL_SCALE, 558 * self.HOTEL_SCALE
        else:
            settings.WORLD_WIDTH, settings.WORLD_HEIGHT = GLASS_W, GLASS_H
        self.explored_mask = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT), pygame.SRCALPHA)
        if want == "brandon":
            self._build_brandon_map()
        elif want == "yorick":
            self._build_yorick_map()
        elif want == "hotel":
            self._build_hotel_map()
        else:
            self._build_glass_houses_map()

    def _render_current_world(self) -> pygame.Surface:
        if self.layout == "yorick":
            return self._render_yorick_surface()
        if self.layout == "hotel":
            return self._render_hotel_surface()
        if self.layout != "brandon":
            return self._render_world_surface()
        night = self._render_brandon_surface().copy()  # копия: оригинал может быть кэширован
        night.fill((95, 105, 135), special_flags=pygame.BLEND_RGB_MULT)  # ночь, меньше числа — темнее
        return night

    @staticmethod
    def _br_pt(x: float, y: float) -> tuple[int, int]:
        a, c = _br_ac(x, y)
        return _br_world(a, c)

    @staticmethod
    def _br_paths():
        maps_dir = settings.IMAGES_DIR / "maps"
        return maps_dir / "brandon_place.jpg", maps_dir / "brandon_place_walk.png"

    def _br_dims(self) -> tuple[int, int]:
        img, mask = self._br_paths()
        cache = getattr(self, "_br_dim_cache", None)
        if cache is None and img.exists() and mask.exists():
            try:
                cache = self._br_dim_cache = pygame.image.load(str(img)).get_size()
            except Exception:
                cache = None
        return cache if cache is not None else (BR_W, BR_H)

    def _build_brandon_map(self) -> None:
        img_path, mask_path = self._br_paths()
        ww, wh, b = settings.WORLD_WIDTH, settings.WORLD_HEIGHT, settings.BORDER_SIZE
        self.br_image_mode = False
        fence_x = BR_FOREST + 80
        fence_y = BR_FOREST + 80
        fence_w = 14
        self.br_fence_bounds = pygame.Rect(fence_x, fence_y, ww - 2 * fence_x, wh - 2 * fence_y)
        self.br_forest = [
            pygame.Rect(0, 0, ww, fence_y),
            pygame.Rect(0, 0, fence_x, wh),
            pygame.Rect(0, self.br_fence_bounds.bottom, ww, wh - self.br_fence_bounds.bottom),
            pygame.Rect(self.br_fence_bounds.right, 0, ww - self.br_fence_bounds.right, wh),
        ]
        self.br_fence_walls = [
            pygame.Rect(fence_x, fence_y - fence_w // 2, self.br_fence_bounds.width, fence_w),
            pygame.Rect(fence_x, self.br_fence_bounds.bottom - fence_w // 2, self.br_fence_bounds.width, fence_w),
            pygame.Rect(fence_x - fence_w // 2, fence_y, fence_w, self.br_fence_bounds.height),
            pygame.Rect(self.br_fence_bounds.right - fence_w // 2, fence_y, fence_w, self.br_fence_bounds.height),
        ]
        self.border_walls = [
            pygame.Rect(0, 0, ww, b),
            pygame.Rect(0, wh - b, ww, b),
            pygame.Rect(0, 0, b, wh),
            pygame.Rect(ww - b, 0, b, wh),
        ] + self.br_fence_walls + self.br_forest
        self.solids = [(_br_rect(a, c, w, h, thin=kind in ("wood", "lbwall")), kind)
                       for kind, a, c, w, h in BR_SOLIDS]
        self.br_floors = [(_br_rect(410, 75, 190, 110, False), (196, 214, 232))]
        spots = {
            "gen": [self._br_pt(*p) for p in BR_GENERATORS],
            "med": [self._br_pt(*p) for p in BR_MEDKITS],
            "cola": [self._br_pt(*p) for p in BR_COLAS],
            "surv": [self._br_pt(*p) for p in BR_SURVIVORS],
            "kill": [self._br_pt(*p) for p in BR_KILLERS],
        }
        rnd = random.Random(7)
        blocked = [r.inflate(150, 150) for r, _ in self.solids]
        keep_away = [p for pts in spots.values() for p in pts]
        self.trees = []
        tree_cols = [(52, 110, 62), (64, 124, 70), (44, 96, 56)]
        for _ in range(220):
            if len(self.trees) >= 26:
                break
            a, c = rnd.uniform(20, 1160), rnd.uniform(20, 525)
            x, y = _br_world(a, c)
            if any(r.collidepoint(x, y) for r in blocked):
                continue
            if any((x - px) ** 2 + (y - py) ** 2 < 110 ** 2 for px, py in keep_away):
                continue
            if any((x - tx) ** 2 + (y - ty) ** 2 < 150 ** 2 for tx, ty, _, _ in self.trees):
                continue
            self.trees.append((x, y, rnd.randint(20, 26), rnd.choice(tree_cols)))
        for tx, ty, _, _ in self.trees:
            self.solids.append((pygame.Rect(tx - 9, ty - 9, 18, 18), "trunk"))
        forest_rng = random.Random(19)
        self.br_outer_trees = []
        forest_regions = (
            (18, 18, self.br_fence_bounds.left - 24, wh - 36),
            (self.br_fence_bounds.right + 24, 18, ww - self.br_fence_bounds.right - 42, wh - 36),
            (self.br_fence_bounds.left + 24, 18, self.br_fence_bounds.width - 48, self.br_fence_bounds.top - 36),
            (self.br_fence_bounds.left + 24, self.br_fence_bounds.bottom + 18,
             self.br_fence_bounds.width - 48, wh - self.br_fence_bounds.bottom - 36),
        )
        for region_x, region_y, region_w, region_h in forest_regions:
            if region_w <= 0 or region_h <= 0:
                continue
            area = max(1, region_w * region_h)
            count = max(4, area // 4200)
            for _ in range(count):
                self.br_outer_trees.append((
                    forest_rng.randint(region_x, region_x + region_w),
                    forest_rng.randint(region_y, region_y + region_h),
                    forest_rng.randint(20, 34),
                    forest_rng.choice(((24, 66, 42), (31, 82, 48), (39, 93, 53), (46, 103, 58))),
                ))
        self.bushes = []
        self.glass_house = self.pillar = self.pink_zone = self.big_mountain_floor = self.bridge = pygame.Rect(0, 0, 1, 1)
        self._widen_gaps()
        self.base_walls = self.border_walls + [r for r, _ in self.solids]
        self.generator_spots = [self._snap(p) for p in spots["gen"]]
        self.survivor_spawns = [self._snap(p) for p in spots["surv"]]
        self.killer_spawns = [self._snap(p) for p in spots["kill"]]
        self.medkit_spots = [self._snap(p) for p in spots["med"]]
        self.cola_spots = [self._snap(p) for p in spots["cola"]]
        self.item_spots = self.medkit_spots + self.cola_spots
        self._compute_reachable()
        self._br_surface = None
        self.world_surface = self._render_brandon_surface()

    def _render_brandon_surface(self) -> pygame.Surface:
        cached = getattr(self, "_br_surface", None)
        if cached is not None:
            return cached
        ww, wh = settings.WORLD_WIDTH, settings.WORLD_HEIGHT
        surf = pygame.Surface((ww, wh))
        g1, g2 = settings.COLOR_GRASS, settings.COLOR_GRASS_ALT
        bounds = self.br_fence_bounds
        forest_floor = (22, 52, 35)
        surf.fill(forest_floor)
        pygame.draw.rect(surf, g1, bounds)
        rnd = random.Random(11)
        for gy in range(bounds.top, bounds.bottom, 160):
            for gx in range(bounds.left, bounds.right, 160):
                if (gx // 160 + gy // 160) % 2 == 0:
                    pygame.draw.rect(surf, g2, (gx, gy, 160, 160))
        for _ in range(700):
            pygame.draw.circle(
                surf,
                (max(0, g1[0] - 14), max(0, g1[1] - 12), max(0, g1[2] - 10)),
                (rnd.randint(bounds.left, bounds.right), rnd.randint(bounds.top, bounds.bottom)),
                rnd.randint(4, 9),
            )
        for pts in BR_PATHS:
            world_pts = [self._br_pt(x, y) for x, y in pts]
            for i in range(len(world_pts) - 1):
                pygame.draw.line(surf, (152, 88, 68), world_pts[i], world_pts[i + 1], 92)
            for point in world_pts:
                pygame.draw.circle(surf, (152, 88, 68), point, 46)
        for rect, color in self.br_floors:
            pygame.draw.rect(surf, color, rect)
        for rect, kind in self.solids:
            if kind == "trunk":
                continue
            shadow, fill, trim, offset, trim_w = BR_PALETTE[kind]
            pygame.draw.rect(surf, shadow, rect.move(*offset))
            pygame.draw.rect(surf, fill, rect)
            pygame.draw.rect(surf, trim, rect, trim_w)
            if kind in RAISED_SOLID_KINDS:
                pygame.draw.polygon(surf, tuple(min(255, c + 18) for c in fill),
                                    ((rect.left, rect.top), (rect.left + 11, rect.top - 7),
                                     (rect.right + 11, rect.top - 7), (rect.right, rect.top)))
        for tx, ty, radius, color in self.trees:
            pygame.draw.circle(surf, (35, 74, 42), (tx + 8, ty + 10), radius)
            pygame.draw.circle(surf, color, (tx, ty), radius)
        for tx, ty, size, color in self.br_outer_trees:
            pygame.draw.rect(surf, (76, 54, 38), (tx - 3, ty + size // 3, 6, size // 2))
            pygame.draw.polygon(surf, (18, 45, 31), (
                (tx, ty - size), (tx - size * 0.62, ty + size * 0.38),
                (tx + size * 0.62, ty + size * 0.38),
            ))
            pygame.draw.polygon(surf, color, (
                (tx, ty - size), (tx - size * 0.48, ty + size * 0.22),
                (tx + size * 0.48, ty + size * 0.22),
            ))
            pygame.draw.polygon(surf, tuple(min(255, channel + 12) for channel in color), (
                (tx, ty - size), (tx - size * 0.22, ty - size * 0.06),
                (tx + size * 0.28, ty - size * 0.06),
            ))
        self._draw_brandon_fence(surf)
        self._br_surface = surf
        return surf

    def _draw_brandon_fence(self, surf: pygame.Surface) -> None:
        bounds = self.br_fence_bounds
        dark, wood, highlight = (54, 39, 31), (126, 83, 54), (174, 123, 80)
        for y in (bounds.top, bounds.bottom):
            pygame.draw.line(surf, dark, (bounds.left, y - 4), (bounds.right, y - 4), 10)
            pygame.draw.line(surf, wood, (bounds.left, y - 6), (bounds.right, y - 6), 5)
            pygame.draw.line(surf, wood, (bounds.left, y + 4), (bounds.right, y + 4), 5)
            pygame.draw.line(surf, highlight, (bounds.left, y - 8), (bounds.right, y - 8), 2)
            for x in range(bounds.left, bounds.right + 1, 52):
                pygame.draw.rect(surf, dark, (x - 5, y - 18, 10, 36), border_radius=2)
                pygame.draw.rect(surf, wood, (x - 3, y - 17, 6, 32), border_radius=2)
                pygame.draw.line(surf, highlight, (x - 2, y - 14), (x - 2, y + 10), 1)

        for x in (bounds.left, bounds.right):
            pygame.draw.line(surf, dark, (x - 4, bounds.top), (x - 4, bounds.bottom), 10)
            pygame.draw.line(surf, wood, (x - 6, bounds.top), (x - 6, bounds.bottom), 5)
            pygame.draw.line(surf, wood, (x + 4, bounds.top), (x + 4, bounds.bottom), 5)
            pygame.draw.line(surf, highlight, (x - 8, bounds.top), (x - 8, bounds.bottom), 2)
            for y in range(bounds.top, bounds.bottom + 1, 52):
                pygame.draw.rect(surf, dark, (x - 18, y - 5, 36, 10), border_radius=2)
                pygame.draw.rect(surf, wood, (x - 17, y - 3, 32, 6), border_radius=2)
                pygame.draw.line(surf, highlight, (x - 14, y - 2), (x + 10, y - 2), 1)

    def _widen_gaps(self) -> None:
        """Любая щель уже MIN_PASSAGE (в неё не протиснуться ни выжившему, ни убийце) расширяется:
        меньшая стена сдвигается. Деревья, застрявшие в узких местах, убираются."""
        gap_min = settings.MIN_PASSAGE
        ww, wh, b = settings.WORLD_WIDTH, settings.WORLD_HEIGHT, settings.BORDER_SIZE
        play = pygame.Rect(b, b, ww - 2 * b, wh - 2 * b)
        solids = self.solids
        dead: set[int] = set()

        def narrow(gap: int) -> bool:
            return 4 < gap < gap_min  # щель <=4 px считаем швом между частями одной постройки

        def clamp(r: pygame.Rect) -> None:
            r.x = max(0, min(r.x, ww - r.width))
            r.y = max(0, min(r.y, wh - r.height))

        for _ in range(30):
            moved = False
            for i, (r, k) in enumerate(solids):
                if i in dead:
                    continue
                for gap, sx, sy in (
                    (r.left - play.left, 1, 0),
                    (play.right - r.right, -1, 0),
                    (r.top - play.top, 0, 1),
                    (play.bottom - r.bottom, 0, -1),
                ):
                    if narrow(gap):
                        if k == "trunk":
                            dead.add(i)
                            break
                        r.x += sx * (gap_min - gap)
                        r.y += sy * (gap_min - gap)
                        clamp(r)
                        moved = True
            n = len(solids)
            for i in range(n):
                if i in dead:
                    continue
                ra, ka = solids[i]
                for j in range(i + 1, n):
                    if j in dead or i in dead:
                        continue
                    rb, kb = solids[j]
                    if (ka == "trunk") != (kb == "trunk") and ra.colliderect(rb):
                        dead.add(i if ka == "trunk" else j)
                        continue
                    gx = max(rb.left - ra.right, ra.left - rb.right)
                    gy = max(rb.top - ra.bottom, ra.top - rb.bottom)
                    if gy < -6 and narrow(gx):
                        axis, gap = "x", gx
                    elif gx < -6 and narrow(gy):
                        axis, gap = "y", gy
                    else:
                        continue
                    if ka == "trunk":
                        dead.add(i)
                        break
                    if kb == "trunk":
                        dead.add(j)
                        continue
                    if ra.width * ra.height <= rb.width * rb.height:
                        mover, other = ra, rb
                    else:
                        mover, other = rb, ra
                    need = gap_min - gap
                    if axis == "x":
                        mover.x += -need if mover.centerx < other.centerx else need
                    else:
                        mover.y += -need if mover.centery < other.centery else need
                    clamp(mover)
                    moved = True
            if not moved:
                break

        # Остаток (стены упёрлись в границы и не двигаются): закрываем щель, достраивая меньшую стену
        for i in range(len(solids)):
            for j in range(i + 1, len(solids)):
                if i in dead or j in dead:
                    continue
                ra, ka = solids[i]
                rb, kb = solids[j]
                if ka == "trunk" or kb == "trunk":
                    continue
                gx = max(rb.left - ra.right, ra.left - rb.right)
                gy = max(rb.top - ra.bottom, ra.top - rb.bottom)
                if gy < -6 and narrow(gx):
                    gap, axis = gx, "x"
                elif gx < -6 and narrow(gy):
                    gap, axis = gy, "y"
                else:
                    continue
                small, big = (ra, rb) if ra.width * ra.height <= rb.width * rb.height else (rb, ra)
                if axis == "x":
                    if small.centerx < big.centerx:
                        small.width += gap
                    else:
                        small.x -= gap
                        small.width += gap
                else:
                    if small.centery < big.centery:
                        small.height += gap
                    else:
                        small.y -= gap
                        small.height += gap

        self.solids = [s for i, s in enumerate(solids) if i not in dead]
        kept = {(r.x, r.y) for r, k in self.solids if k == "trunk"}
        self.trees = [t for t in self.trees if (t[0] - 9, t[1] - 9) in kept]

    def _compute_reachable(self) -> None:
        """Клетки сетки, где помещается персонаж и которые связаны в одну область (самую большую)."""
        cell = settings.NAV_CELL_SIZE
        half = settings.PLAYER_SIZE // 2
        cols, rows = settings.WORLD_WIDTH // cell, settings.WORLD_HEIGHT // cell
        walls = self.base_walls
        free = [[False] * rows for _ in range(cols)]
        for gx in range(cols):
            cx = gx * cell + cell // 2
            for gy in range(rows):
                cy = gy * cell + cell // 2
                free[gx][gy] = pygame.Rect(cx - half, cy - half, 2 * half, 2 * half).collidelist(walls) == -1
        seen = [[False] * rows for _ in range(cols)]
        best: list[tuple[int, int]] = []
        for sx in range(cols):
            for sy in range(rows):
                if not free[sx][sy] or seen[sx][sy]:
                    continue
                comp: list[tuple[int, int]] = []
                stack = [(sx, sy)]
                seen[sx][sy] = True
                while stack:
                    x, y = stack.pop()
                    comp.append((x, y))
                    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                        if 0 <= nx < cols and 0 <= ny < rows and free[nx][ny] and not seen[nx][ny]:
                            seen[nx][ny] = True
                            stack.append((nx, ny))
                if len(comp) > len(best):
                    best = comp
        self.nav_main = set(best)
        if not best:
            self.nav_landmarks = ()
            return
        cols, rows = settings.WORLD_WIDTH // cell, settings.WORLD_HEIGHT // cell
        candidates = best
        landmarks = []
        for fx, fy in (
            (0.2, 0.2), (0.5, 0.2), (0.8, 0.2),
            (0.2, 0.5), (0.5, 0.5), (0.8, 0.5),
            (0.2, 0.8), (0.5, 0.8), (0.8, 0.8),
        ):
            target = (round((cols - 1) * fx), round((rows - 1) * fy))
            point = min(
                candidates,
                key=lambda node: (node[0] - target[0]) ** 2 + (node[1] - target[1]) ** 2,
            )
            if point not in landmarks:
                landmarks.append(point)
        self.nav_landmarks = tuple(landmarks)

    def _snap(self, pt: tuple[int, int]) -> tuple[int, int]:
        """Переносит точку в ближайшую достижимую (чтобы спавн/генератор не оказались в тупике)."""
        cell = settings.NAV_CELL_SIZE
        gx, gy = pt[0] // cell, pt[1] // cell
        if (gx, gy) in self.nav_main:
            return pt
        for rad in range(1, 80):
            best = None
            best_d = 1e18
            for ox in range(-rad, rad + 1):
                for oy in range(-rad, rad + 1):
                    if max(abs(ox), abs(oy)) != rad or (gx + ox, gy + oy) not in self.nav_main:
                        continue
                    d = ox * ox + oy * oy
                    if d < best_d:
                        best_d, best = d, (gx + ox, gy + oy)
            if best is not None:
                return best[0] * cell + cell // 2, best[1] * cell + cell // 2
        return pt

    def _chase_target(self) -> pygame.Rect:
        targets = self._killer_targets()
        if not targets:
            return self.player.rect
        focused = self.killer_focus if self.killer_focus in targets else None
        if focused is not None:
            targets = [focused]
        p = min(targets, key=lambda target: math.hypot(
            target.rect.centerx - self.enemy.rect.centerx,
            target.rect.centery - self.enemy.rect.centery,
        ))
        return p.rect

    def _predicted_killer_target(self, target: Player, dt: float) -> pygame.Rect:
        center = target.rect.center
        snapshot = self._killer_focus_snapshot
        if snapshot is not None and snapshot[0] == id(target) and dt > 0.001:
            elapsed = max(dt, 0.05)
            velocity = (
                max(-600.0, min(600.0, (center[0] - snapshot[1]) / elapsed)),
                max(-600.0, min(600.0, (center[1] - snapshot[2]) / elapsed)),
            )
            self._killer_focus_velocity = (
                self._killer_focus_velocity[0] * 0.45 + velocity[0] * 0.55,
                self._killer_focus_velocity[1] * 0.45 + velocity[1] * 0.55,
            )
        else:
            self._killer_focus_velocity = (0.0, 0.0)
        self._killer_focus_snapshot = (id(target), center[0], center[1])
        predicted = pygame.Rect(target.rect)
        predicted.center = (
            max(0, min(settings.WORLD_WIDTH, round(center[0] + self._killer_focus_velocity[0] * settings.KILLER_INTERCEPT_LEAD_TIME))),
            max(0, min(settings.WORLD_HEIGHT, round(center[1] + self._killer_focus_velocity[1] * settings.KILLER_INTERCEPT_LEAD_TIME))),
        )
        return predicted

    def _free_point(self, pt: tuple[int, int], size: int) -> tuple[int, int]:
        half = size // 2
        candidate = pygame.Rect(pt[0] - half, pt[1] - half, size, size)
        if self.layout == "brandon":
            inside_play_area = self.br_fence_bounds.contains(candidate)
        else:
            inside_play_area = (
                60 <= candidate.left and candidate.right <= settings.WORLD_WIDTH - 60
                and 60 <= candidate.top and candidate.bottom <= settings.WORLD_HEIGHT - 60
            )
        if inside_play_area and not any(candidate.colliderect(w) for w in self.base_walls):
            return pt
        for step in range(16, 160, 16):
            for ox, oy in ((step, 0), (-step, 0), (0, step), (0, -step), (step, step), (-step, -step), (step, -step), (-step, step)):
                cand = (pt[0] + ox, pt[1] + oy)
                r = pygame.Rect(cand[0] - half, cand[1] - half, size, size)
                if self.layout == "brandon":
                    inside_play_area = self.br_fence_bounds.contains(r)
                else:
                    inside_play_area = (
                        60 <= r.left and r.right <= settings.WORLD_WIDTH - 60
                        and 60 <= r.top and r.bottom <= settings.WORLD_HEIGHT - 60
                    )
                if inside_play_area and not any(r.colliderect(w) for w in self.base_walls):
                    return cand
        return pt

    def _find_spawn_point(self, size: int, occupied: list[pygame.Rect]) -> tuple[int, int]:
        half = size // 2
        for _ in range(1200):
            anchor_x, anchor_y = random.choice(self.survivor_spawns)
            point = self._free_point((
                anchor_x + random.randint(-320, 320),
                anchor_y + random.randint(-320, 320),
            ), size)
            rect = pygame.Rect(point[0] - half, point[1] - half, size, size)
            if self.layout == "brandon":
                inside_play_area = self.br_fence_bounds.contains(rect)
            else:
                inside_play_area = (
                    60 <= rect.left and rect.right <= settings.WORLD_WIDTH - 60
                    and 60 <= rect.top and rect.bottom <= settings.WORLD_HEIGHT - 60
                )
            if inside_play_area and rect.collidelist(self.base_walls) == -1 and all(
                rect.inflate(12, 12).colliderect(other) is False for other in occupied
            ):
                return point
        raise RuntimeError("Could not find a free, non-overlapping survivor spawn")

    def _living_survivors(self) -> list[Player]:
        survivors = [bot.player for bot in self.bots if not bot.dead and bot.player.hp > 0.0]
        if not self.player_is_killer and self.player.hp > 0.0:
            survivors.append(self.player)
        return survivors

    def _killer_attack_targets(self) -> list[Player]:
        return [
            survivor for survivor in self._living_survivors()
            if survivor is not self.player
        ]

    def _process_second_life_activations(self) -> None:
        for survivor in [self.player, *(bot.player for bot in self.bots)]:
            if not survivor.second_life_just_activated:
                continue
            if survivor.second_life_teleport_position is not None:
                survivor.set_center(*survivor.second_life_teleport_position)
                survivor.second_life_teleport_position = None
            self.bleeds = [
                effect for effect in self.bleeds
                if effect.target is not survivor
            ]
            bot = next((item for item in self.bots if item.player is survivor), None)
            if bot is None:
                self.corrupt_timer = 0.0
                self.corrupt_slow_timer = 0.0
            else:
                bot.corrupt_timer = 0.0
                bot.corrupt_slow_timer = 0.0
            survivor.second_life_just_activated = False

    def _award_kill_time_for_deaths(self, survivors_at_start: list[Player]) -> None:
        for survivor in survivors_at_start:
            if survivor.hp > 0.0 or survivor.killer_kill_time_awarded:
                continue
            survivor.killer_kill_time_awarded = True
            if self.enemy.character_id == "1x1":
                self.onebyone_corpses.append(survivor.rect.center)
                self.enemy.onebyone_rejuvenate_charges = min(
                    1,
                    self.enemy.onebyone_rejuvenate_charges + 1,
                )
            if self.lms_active:
                self.time_left += random.randint(
                    settings.KILLER_KILL_TIME_BONUS_MIN,
                    settings.KILLER_KILL_TIME_BONUS_MAX,
                )

    def _killer_targets(self) -> list[Player]:
        return self._attackable_survivors() + [
            clone.player for clone in self.clones if clone.timer > 0.0 and clone.player.hp > 0.0
        ]

    def _is_lms_sparing_target(self, survivor: Player) -> bool:
        return (
            not self.player_is_killer
            and not self.lms_active
            and survivor is self.lms_sparing_target
        )

    def _attackable_survivors(self) -> list[Player]:
        return [
            survivor for survivor in self._living_survivors()
            if not self._is_lms_sparing_target(survivor)
        ]

    def _killer_target_revealed(self, survivor: Player) -> bool:
        if self.enemy.character_id == "1x1" and self.enemy.onebyone_reveal_timer > 0.0:
            return True
        if (
            self.enemy.character_id in ("johndoe", "1x1", "c00lkidd")
            and survivor.aura_revealed_timer > 0.0
        ):
            return True
        return False

    def _killer_target_in_sight(self, survivor: Player) -> bool:
        revealed = self._killer_target_revealed(survivor)
        distance = math.hypot(
            survivor.rect.centerx - self.enemy.rect.centerx,
            survivor.rect.centery - self.enemy.rect.centery,
        )
        if distance > (
            max(settings.WORLD_WIDTH, settings.WORLD_HEIGHT)
            if revealed else settings.KILLER_SIGHT_RADIUS
        ):
            return False
        return revealed or self.enemy._has_clear_line(survivor.rect, self.base_walls)

    def _killer_can_detect(self, survivor: Player) -> bool:
        if self._killer_target_revealed(survivor):
            return True
        if (
            self.enemy.character_id == "slasher"
            and survivor is self.slasher_revealed_target
            and self.enemy.slasher_reveal_timer > 0.0
        ):
            return True
        if not survivor.invisible:
            return True
        distance = math.hypot(
            survivor.rect.centerx - self.enemy.rect.centerx,
            survivor.rect.centery - self.enemy.rect.centery,
        )
        reveal_radius = (
            settings.TWO_TIME_CROUCH_REVEAL_RADIUS
            if survivor.character_id == "two_time" and survivor.crouched
            else settings.KILLER_INVISIBILITY_REVEAL_RADIUS
        )
        return (
            distance <= reveal_radius
            and self.enemy._has_clear_line(survivor.rect, self.base_walls)
        )

    def _update_lms_tracking(self, dt: float) -> None:
        self.lms_reveal_timer = max(0.0, self.lms_reveal_timer - dt)
        if not self.lms_active:
            return
        self.lms_tracking_timer -= dt
        if self.lms_tracking_timer > 0.0:
            return
        while self.lms_tracking_timer <= 0.0:
            self.lms_tracking_timer += settings.LMS_TRACKING_INTERVAL

        self.lms_killer_reveal_pos = self.enemy.rect.center
        self.lms_reveal_timer = settings.LMS_REVEAL_DURATION
        visible_survivors = [
            survivor for survivor in self._living_survivors()
            if not survivor.invisible
        ]
        if not visible_survivors:
            return
        target = min(
            visible_survivors,
            key=lambda survivor: math.hypot(
                survivor.rect.centerx - self.enemy.rect.centerx,
                survivor.rect.centery - self.enemy.rect.centery,
            ),
        )
        self.killer_focus = target
        self.killer_last_seen = target.rect.copy()
        self.chase_memory = max(self.chase_memory, settings.KILLER_MEMORY_TIME)
        self.killer_target = self.killer_last_seen.copy()
        self.enemy.chasing = True

    def _dex_spawn_point(self, owner: Player | None = None) -> tuple[int, int]:
        points = list(dict.fromkeys(self.survivor_spawns + self.killer_spawns))
        available = []
        for point in points:
            rect = pygame.Rect(0, 0, settings.PLAYER_SIZE, settings.PLAYER_SIZE)
            rect.center = point
            if rect.collidelist(self.base_walls) != -1 or rect.colliderect(self.enemy.rect):
                continue
            if any(
                survivor is not owner and rect.colliderect(survivor.rect)
                for survivor in self._living_survivors()
            ):
                continue
            if any(
                clone.timer > 0.0 and rect.colliderect(clone.player.rect)
                for clone in self.clones
            ):
                continue
            available.append(point)
        if not available:
            available = [
                point for point in points
                if pygame.Rect(0, 0, settings.PLAYER_SIZE, settings.PLAYER_SIZE).move(
                    point[0] - settings.PLAYER_SIZE // 2,
                    point[1] - settings.PLAYER_SIZE // 2,
                ).collidelist(self.base_walls) == -1
            ] or points
        point = max(
            available,
            key=lambda point: math.hypot(
                point[0] - self.enemy.rect.centerx,
                point[1] - self.enemy.rect.centery,
            ),
        )
        return self._free_point(point, settings.PLAYER_SIZE)

    def _create_clone(self, owner: Player) -> None:
        angle_x, angle_y = owner.aim_dx, owner.aim_dy
        point = self._free_point((
            owner.rect.centerx + int(angle_x * (settings.PLAYER_SIZE + 12)),
            owner.rect.centery + int(angle_y * (settings.PLAYER_SIZE + 12)),
        ), settings.PLAYER_SIZE)
        clone = Player(0, 0, "007n7")
        clone.set_center(*point)
        clone.hp = owner.hp
        clone.overheal = owner.overheal
        clone.shield = owner.shield
        clone.max_hp_override = getattr(owner, "max_hp_override", settings.PLAYER_MAX_HP)
        clone.slow_timer = owner.slow_timer
        clone.boost_timer = owner.boost_timer
        clone.speed2_timer = owner.speed2_timer
        clone.noob_slateskin_timer = owner.noob_slateskin_timer
        clone.invuln_timer = owner.invuln_timer
        clone.shielded = owner.shielded
        clone.crouched = owner.crouched
        clone.aim_dx, clone.aim_dy = owner.aim_dx, owner.aim_dy
        clone.is_clone = True
        clone.stamina = float("inf")
        clone.sprinting = True
        owner_bot = next((bot for bot in self.bots if bot.player is owner), None)
        clone.corrupt_timer = self.corrupt_timer if owner_bot is None else owner_bot.corrupt_timer
        clone.corrupt_slow_timer = self.corrupt_slow_timer if owner_bot is None else owner_bot.corrupt_slow_timer
        duration = settings.N7_CLONE_DURATION
        if owner.clone_mode == "cursor":
            duration *= settings.N7_CLONE_CURSOR_DURATION_MULT
        state = SurvivorClone(
            owner=owner,
            player=clone,
            timer=duration,
            mode=owner.clone_mode,
            direction=(angle_x, angle_y),
            initial_move_timer=settings.N7_CLONE_INITIAL_MOVE_TIME,
            mode_timer=random.uniform(
                settings.N7_CLONE_WANDER_MIN,
                settings.N7_CLONE_WANDER_MAX,
            ),
            destination=self._dex_spawn_point(owner),
        )
        self.clones.append(state)
        owner.clone_timer = max(owner.clone_timer, duration)

    def _cursor_world_position(self) -> tuple[int, int]:
        canvas_x, canvas_y = self._mouse_canvas_position(pygame.mouse.get_pos())
        return (
            int(self.cam_x + canvas_x * settings.VIEW_WIDTH / settings.SCREEN_WIDTH),
            int(self.cam_y + canvas_y * settings.VIEW_HEIGHT / settings.SCREEN_HEIGHT),
        )

    def _move_clone(self, clone: Player, dx: float, dy: float, dt: float) -> None:
        length = math.hypot(dx, dy)
        if length <= 1.0 or dt <= 0.0:
            return
        walls = self.base_walls + self.spikes
        distance = settings.PLAYER_SPRINT_SPEED * 60.0 * dt
        clone._move_axis(dx / length * distance, "x", walls)
        clone._move_axis(dy / length * distance, "y", walls)

    def _find_clone_path(
        self,
        clone: Player,
        preferred_destination: tuple[int, int],
    ) -> tuple[tuple[int, int], list[tuple[int, int]]]:
        cell = settings.NAV_CELL_SIZE
        start = (clone.rect.centerx // cell, clone.rect.centery // cell)
        candidates = sorted(
            set(self.survivor_spawns + self.killer_spawns),
            key=lambda point: math.hypot(
                point[0] - preferred_destination[0],
                point[1] - preferred_destination[1],
            ),
        )
        for destination in candidates:
            goal = (destination[0] // cell, destination[1] // cell)
            path = self.enemy._find_path(start, goal, self.base_walls)
            if path:
                return destination, path
        return preferred_destination, []

    def _update_clones(self, dt: float) -> None:
        for owner in self._living_survivors():
            if owner.character_id == "007n7" and owner.clone_spawn_pending:
                owner.clone_spawn_pending = False
                self._create_clone(owner)

        for state in self.clones[:]:
            clone = state.player
            state.timer = max(0.0, state.timer - dt)
            clone._tick_timers(dt)
            clone.corrupt_timer = max(0.0, clone.corrupt_timer - dt)
            clone.corrupt_slow_timer = max(0.0, clone.corrupt_slow_timer - dt)
            if clone.corrupt_timer > 0.0:
                clone.lose_hp(settings.CORRUPT_DOT_DPS * dt)
            clone.clone_timer = state.timer
            initial_dt = min(dt, state.initial_move_timer)
            if initial_dt > 0.0:
                self._move_clone(clone, *state.direction, initial_dt)
                state.initial_move_timer = max(0.0, state.initial_move_timer - dt)
            active_dt = max(0.0, dt - initial_dt)
            if state.timer <= 0.0 or clone.hp <= 0.0:
                self.clones.remove(state)
                if not any(other.owner is state.owner for other in self.clones):
                    state.owner.clone_timer = 0.0
                continue
            if active_dt <= 0.0:
                continue

            if state.mode == "aimless":
                state.mode_timer -= active_dt
                if state.mode_timer <= 0.0 or state.stuck_timer >= 0.15:
                    angle = random.uniform(0.0, math.tau)
                    state.direction = (math.cos(angle), math.sin(angle))
                    state.mode_timer = random.uniform(
                        settings.N7_CLONE_WANDER_MIN,
                        settings.N7_CLONE_WANDER_MAX,
                    )
                    state.stuck_timer = 0.0
                old_position = clone.rect.center
                self._move_clone(clone, *state.direction, active_dt)
                if clone.rect.center == old_position:
                    state.stuck_timer += active_dt
                else:
                    state.stuck_timer = 0.0
            elif state.mode == "cursor":
                target_x, target_y = self._cursor_world_position()
                self._move_clone(
                    clone,
                    target_x - clone.rect.centerx,
                    target_y - clone.rect.centery,
                    active_dt,
                )
            elif state.destination is not None:
                state.path_retry_timer = max(0.0, state.path_retry_timer - active_dt)
                target_x, target_y = state.destination
                cell = settings.NAV_CELL_SIZE
                while state.path and math.hypot(
                    clone.rect.centerx - (state.path[0][0] * cell + cell // 2),
                    clone.rect.centery - (state.path[0][1] * cell + cell // 2),
                ) < 8.0:
                    state.path.pop(0)
                if not state.path and state.path_retry_timer <= 0.0:
                    state.destination, state.path = self._find_clone_path(
                        clone,
                        state.destination,
                    )
                    state.path_retry_timer = 1.0
                if state.path:
                    next_x = state.path[0][0] * cell + cell // 2
                    next_y = state.path[0][1] * cell + cell // 2
                    self._move_clone(
                        clone,
                        next_x - clone.rect.centerx,
                        next_y - clone.rect.centery,
                        active_dt,
                    )

        for owner in {clone.owner for clone in self.clones}:
            owner.clone_timer = max(clone.timer for clone in self.clones if clone.owner is owner)

    def _resolve_007n7_actions(self) -> None:
        for owner in [self.player] + [bot.player for bot in self.bots]:
            if not owner.coolgui_teleport_pending:
                continue
            if owner.hp <= 0.0:
                owner.cancel_coolgui(force=True)
                continue
            point = owner.coolgui_destination or self._dex_spawn_point(owner)
            destination = pygame.Rect(0, 0, owner.rect.width, owner.rect.height)
            destination.center = point
            if destination.colliderect(self.enemy.rect) or any(
                survivor is not owner and destination.colliderect(survivor.rect)
                for survivor in self._living_survivors()
            ) or any(
                clone.timer > 0.0 and destination.colliderect(clone.player.rect)
                for clone in self.clones
            ):
                point = self._dex_spawn_point(owner)
            owner.set_center(*self._free_point(point, owner.rect.width))
            owner.cancel_coolgui(force=True)
            if self.killer_focus is owner:
                self.killer_focus = None
                self.chase_memory = 0.0

    def _viewed_survivor(self) -> Player:
        if self.spectating:
            if self.spectated_bot is not None and not self.spectated_bot.dead:
                return self.spectated_bot.player
            living = [bot for bot in self.bots if not bot.dead and bot.player.hp > 0.0]
            if living:
                self.spectated_bot = living[0]
                return living[0].player
        return self.player

    def _cycle_spectated_bot(self, step: int) -> None:
        living = [bot for bot in self.bots if not bot.dead and bot.player.hp > 0.0]
        if not living:
            return
        try:
            current = living.index(self.spectated_bot)
        except ValueError:
            current = -1 if step > 0 else 0
        self.spectated_bot = living[(current + step) % len(living)]

    def _load_highscore(self) -> int:
        try:
            data = json.loads(settings.HIGHSCORE_FILE.read_text(encoding="utf-8"))
            return max(0, int(data.get("best", 0)))
        except (OSError, ValueError, TypeError, AttributeError):
            return 0

    def _save_highscore(self) -> None:
        try:
            settings.HIGHSCORE_FILE.write_text(json.dumps({"best": self.best_score}), encoding="utf-8")
        except OSError:
            pass

    def _finish_round(self, text: str, won: bool = False) -> None:
        self.game_over = True
        self.won = won
        self.status_text = text
        self.music.stop()
        self.ambient_music.stop()
        if won:
            self.score += self.time_left
        final = int(self.score)
        if final > self.best_score:
            self.best_score = final
            self.new_record = True
            self._save_highscore()

    def _update_camera(self, dt: float) -> None:
        target_rect = self.enemy.rect if self.player_is_killer else self._viewed_survivor().rect
        target_x = target_rect.centerx - settings.VIEW_WIDTH / 2.0
        target_y = target_rect.centery - settings.VIEW_HEIGHT / 2.0

        max_x = max(0.0, float(settings.WORLD_WIDTH - settings.VIEW_WIDTH))
        max_y = max(0.0, float(settings.WORLD_HEIGHT - settings.VIEW_HEIGHT))

        target_x = max(0.0, min(target_x, max_x))
        target_y = max(0.0, min(target_y, max_y))

        smooth = min(1.0, dt * 10.0)
        self.cam_x += (target_x - self.cam_x) * smooth
        self.cam_y += (target_y - self.cam_y) * smooth

    def _create_window(self, win_w: int, win_h: int) -> pygame.Surface:
        info = pygame.display.Info()
        desk_w = win_w if win_w > 0 else max(640, int(info.current_w * 0.85))
        desk_h = win_h if win_h > 0 else max(480, int(info.current_h * 0.85))
        if self.fullscreen:
            return pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        return pygame.display.set_mode((desk_w, desk_h), pygame.RESIZABLE)

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self.screen = self._create_window(settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)

    def _present_canvas(self) -> None:
        win_w, win_h = self.screen.get_size()
        scale = min(win_w / settings.SCREEN_WIDTH, win_h / settings.SCREEN_HEIGHT)
        scaled_w = max(1, int(settings.SCREEN_WIDTH * scale))
        scaled_h = max(1, int(settings.SCREEN_HEIGHT * scale))
        offset_x = (win_w - scaled_w) // 2
        offset_y = (win_h - scaled_h) // 2

        self.screen.fill((0, 0, 0))
        scaled_surf = pygame.transform.smoothscale(self.canvas, (scaled_w, scaled_h))
        self.screen.blit(scaled_surf, (offset_x, offset_y))
        pygame.display.flip()

    def reset(self) -> None:
        self.music.stop()
        self.ambient_music.stop()
        self.lms_sparing_target = None
        self.player_is_killer = random.random() < settings.PLAYER_KILLER_CHANCE
        self.killer_m1_timer = 0.0
        self.killer_m1_cooldown = 0.0
        self.bot_count = random.randint(settings.SURVIVOR_BOT_MIN, settings.SURVIVOR_BOT_MAX)
        selected_map = settings.MAP_ROSTER[self.map_index]
        settings.COLOR_GRASS = selected_map["grass"]
        settings.COLOR_GRASS_ALT = selected_map["alt"]
        self._ensure_map(selected_map["id"])
        self.world_surface = self._render_current_world()
        spawn = self._free_point(random.choice(self.survivor_spawns), settings.PLAYER_SIZE)
        half = settings.PLAYER_SIZE // 2
        survivor = settings.SURVIVOR_ROSTER[self.survivor_index]
        self.player = Player(spawn[0] - half, spawn[1] - half, survivor["id"])
        profile = settings.DIFFICULTIES
        profile_data = profile[self.difficulty]
        character_hp = float(self.player.max_hp_override)
        if survivor["id"] == "guest":
            character_hp = float(profile_data["player_hp"])
        self.player.hp = character_hp
        if self.player_is_killer:
            self.player.hp = 0.0
        self.player.max_hp_override = character_hp
        self.item_inventory = {"medkit": 0, "cola": 0}
        self.item_use_kind: str | None = None
        self.item_use_timer = 0.0
        self.item_use_duration = 0.0
        self.item_use_damage_events = self.player.damage_events
        self.item_feedback = ""
        self.item_feedback_timer = 0.0

        self.bots: list[BotSurvivor] = []
        occupied = [self.player.rect]
        bot_roster = settings.SURVIVOR_ROSTER
        for _ in range(self.bot_count):
            pt = self._find_spawn_point(settings.PLAYER_SIZE, occupied)
            bot_character = random.choice(bot_roster)
            bot_player = Player(pt[0] - half, pt[1] - half, bot_character["id"])
            bot_hp = float(bot_player.max_hp_override)
            bot_player.max_hp_override = bot_hp
            bot_player.hp = bot_hp
            self.bots.append(BotSurvivor(bot_player, bot_character["id"], bot_hp))
            occupied.append(bot_player.rect)
        for bot in random.sample(self.bots, min(2, len(self.bots))):
            bot.protective = True
        self.trap_max = int(profile_data["trap_max"])

        far = max(self.killer_spawns, key=lambda p: (p[0] - spawn[0]) ** 2 + (p[1] - spawn[1]) ** 2)
        far = self._free_point(far, settings.KILLER_SIZE)
        killer_rect = pygame.Rect(0, 0, settings.KILLER_SIZE, settings.KILLER_SIZE)
        killer_rect.center = far
        if killer_rect.colliderect(self.player.rect) or any(
            killer_rect.colliderect(bot.player.rect) for bot in self.bots
        ):
            far = self._find_spawn_point(
                settings.KILLER_SIZE,
                occupied + [bot.player.rect for bot in self.bots],
            )
        khalf = settings.KILLER_SIZE // 2
        killer = settings.KILLER_ROSTER[self.killer_index]
        self.enemy = Enemy(
            far[0] - khalf,
            far[1] - khalf,
            speed=float(profile_data["killer_speed"]),
            character_id=killer["id"],
        )
        self.base_killer_speed = float(profile_data["killer_speed"]) * settings.KILLER_SPEED_MULT
        self.enemy.speed = self.base_killer_speed
        if not self.player_is_killer and self.mode != "LMS":
            special_lms_candidates = [
                survivor for survivor in self._living_survivors()
                if lms_track_for(self.enemy.character_id, survivor.character_id) != "lms"
            ]
            if (
                special_lms_candidates
                and random.random() < settings.KILLER_SPECIAL_LMS_SPARE_CHANCE
            ):
                self.lms_sparing_target = random.choice(special_lms_candidates)
        self.killer_focus = None if self.player_is_killer else self.player
        self._killer_focus_snapshot = None
        self._killer_focus_velocity = (0.0, 0.0)
        self.lms_locked_target = None
        self.killer_last_seen = None
        self.clones = []
        self.clone_fallback_speed = False
        self.bleeds: list[SlasherBleed] = []
        self.slasher_revealed_target: Player | None = None
        self.onebyone_projectiles: list[OneByOneProjectile] = []
        self.onebyone_minions: list[RottenMinion] = []
        self.onebyone_corpses: list[tuple[int, int]] = []
        self.c00lkidd_projectiles: list[C00lkiddProjectile] = []
        self.pizza_delivery_bots: list[PizzaDeliveryBot] = []
        self.elliot_pizzas: list[ElliotPizza] = []
        self.elliot_pizza_healing: list[ElliotPizzaHealing] = []
        self.builder_structures: list[BuilderStructure] = []
        self.builder_constructions: list[BuilderConstruction] = []
        self.c00lkidd_tag_hit_targets: set[int] = set()
        self.c00lkidd_dash_hit_targets: set[int] = set()

        chosen_spots = random.sample(self.generator_spots, settings.GENERATOR_COUNT)
        self.generators: list[GeneratorNode] = []
        gsize = settings.GENERATOR_SIZE
        for raw_pt in chosen_spots:
            pt = self._free_point(raw_pt, gsize)
            r = pygame.Rect(0, 0, gsize, gsize)
            r.center = pt
            self.generators.append(GeneratorNode(rect=r))

        self.items: list[PickupItem] = []
        if self.layout == "brandon":
            for kind, spots, count in (("medkit", getattr(self, "medkit_spots", []), 3),
                                       ("cola", getattr(self, "cola_spots", []), 3)):
                pool = [self._free_point(p, 24) for p in spots]
                for pt in random.sample(pool, min(count, len(pool))):
                    ir = pygame.Rect(0, 0, 22, 22)
                    ir.center = pt
                    self.items.append(PickupItem(kind=kind, rect=ir))
        else:
            item_pool = [self._free_point(p, 24) for p in self.item_spots]
            for idx, pt in enumerate(random.sample(item_pool, min(settings.ITEM_SPAWN_COUNT, len(item_pool)))):
                ir = pygame.Rect(0, 0, 22, 22)
                ir.center = pt
                kind = "medkit" if idx % 2 == 0 else "cola"
                self.items.append(PickupItem(kind=kind, rect=ir))

        self.near_generator: GeneratorNode | None = None
        self.repairing: GeneratorNode | None = None
        self.skillcheck_generator = None
        self.skillcheck_connections.clear()
        self.skillcheck_selected = None
        self.skillcheck_right_order.clear()
        self.skillcheck_status = ""
        self.skillcheck_status_timer = 0.0

        self.trail: list[TrailNode] = []
        self.last_trail_pos = (float(self.enemy.rect.centerx), float(self.enemy.rect.centery))
        self.traps: list[CorruptTrap] = []
        self.trap_cd = 2.0
        self.boost_timer = 0.0
        self.spike_hit_cd = 0.0

        self.error_timer = 0.0
        self.error_cd = settings.KILLER_ERROR_FIRST
        self.chase_memory = 0.0
        self.patrol_gen: GeneratorNode | None = None
        self.killer_target: pygame.Rect = self.player.rect

        self.spikes: list[pygame.Rect] = []
        self.spike_timer = 0.0
        self.spike_cd = 4.0

        self.corrupt_timer = 0.0
        self.corrupt_slow_timer = 0.0
        self.cola_timer = 0.0
        self.terror_level = 0.0
        self.in_chase = False
        self.anim_time = 0.0

        self.repaired = 0
        self.score = 0.0
        self.lms_active = self.mode == "LMS"
        self.player.lms_active = self.lms_active
        for bot in self.bots:
            bot.player.lms_active = self.lms_active
        starting_survivors = self._living_survivors()
        if self.lms_active and len(starting_survivors) == 1 and not self.player_is_killer:
            self.lms_locked_target = starting_survivors[0]
            self.killer_focus = starting_survivors[0]
            self.killer_last_seen = starting_survivors[0].rect.copy()
            self.chase_memory = settings.KILLER_MEMORY_TIME
            self.killer_target = starting_survivors[0].rect.copy()
            self.enemy.chasing = True
        starting_survivor_id = starting_survivors[0].character_id if len(starting_survivors) == 1 else None
        self._lms_timer_track = (
            lms_track_for(self.enemy.character_id, starting_survivor_id)
            if self.lms_active else None
        )
        self.time_left = (
            lms_duration_for(self.enemy.character_id, starting_survivor_id)
            if self.lms_active else float(profile_data["round_time"])
        )
        self.game_over = False
        self.won = False
        self.new_record = False
        self.spectating = self.player_is_killer
        self.spectated_bot = self.bots[0] if self.player_is_killer and self.bots else None
        self.lms_tracking_timer = settings.LMS_TRACKING_INTERVAL
        self.lms_reveal_timer = 0.0
        self.lms_killer_reveal_pos = None
        self.paused = False
        self.status_text = ""

        self.cam_x = max(
            0.0,
            min(self.player.rect.centerx - settings.VIEW_WIDTH / 2.0, float(settings.WORLD_WIDTH - settings.VIEW_WIDTH)),
        )
        self.cam_y = max(
            0.0,
            min(self.player.rect.centery - settings.VIEW_HEIGHT / 2.0, float(settings.WORLD_HEIGHT - settings.VIEW_HEIGHT)),
        )

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.screen = pygame.display.set_mode(
                    (max(640, event.w), max(480, event.h)),
                    pygame.RESIZABLE,
                )
            elif event.type == pygame.MOUSEBUTTONDOWN and self.skillcheck_generator is not None:
                if event.button == 1 and not self.paused and not self.game_over:
                    self._handle_skillcheck_click(self._mouse_canvas_position(event.pos))
            elif event.type == pygame.MOUSEBUTTONDOWN and self.menu_open and event.button == 1:
                self._handle_menu_click(self._mouse_canvas_position(event.pos))
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and not self.menu_open
                and not self.paused
                and not self.game_over
                and self.player_is_killer
            ):
                self._killer_primary_attack()
            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
                and not self.menu_open
                and not self.paused
                and not self.game_over
                and self.player.character_id == "two_time"
            ):
                self.player.use_ability1()
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_r and self.player.character_id == "two_time":
                    self.player.praying = False
            elif event.type == pygame.WINDOWFOCUSLOST:
                if not self.game_over:
                    self.paused = True
                    self.player.praying = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                elif event.key == pygame.K_ESCAPE and self.skillcheck_generator is not None:
                    self._cancel_skillcheck()
                elif self.skillcheck_generator is not None:
                    continue
                elif self.menu_open:
                    if self.loading_timer <= 0 and event.key in (pygame.K_i, pygame.K_TAB):
                        self.inventory_open = not self.inventory_open
                    elif event.key == pygame.K_ESCAPE:
                        self.inventory_open = False
                elif self.game_over and event.key == pygame.K_RETURN:
                    self._open_lobby()
                elif self.player_is_killer and not self.game_over:
                    if event.key in (pygame.K_p, pygame.K_ESCAPE):
                        self.paused = not self.paused
                    elif not self.paused and event.key in (pygame.K_SPACE, pygame.K_KP_ENTER):
                        self._killer_primary_attack()
                    elif not self.paused and event.key in (
                        pygame.K_q, pygame.K_f, pygame.K_r, pygame.K_v,
                    ):
                        self._use_player_killer_ability(event.key)
                elif self.spectating and not self.paused and not self.game_over:
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        self._cycle_spectated_bot(-1)
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self._cycle_spectated_bot(1)
                    elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self._finish_round("ROUND ENDED BY PLAYER")
                elif event.key in (pygame.K_p, pygame.K_ESCAPE) and not self.game_over:
                    self.paused = not self.paused
                elif event.key == pygame.K_r and self.game_over:
                    self.reset()
                elif not self.game_over and not self.paused:
                    if event.key == pygame.K_1:
                        self.difficulty = "EASY"
                        self.reset()
                    elif event.key == pygame.K_2:
                        self.difficulty = "NORMAL"
                        self.reset()
                    elif event.key == pygame.K_3:
                        self.difficulty = "HARD"
                        self.reset()
                    elif event.key == pygame.K_4:
                        self._start_item_use("medkit")
                    elif event.key == pygame.K_5:
                        self._start_item_use("cola")
                    elif event.key == pygame.K_e:
                        self._begin_skillcheck()
                    elif event.key == pygame.K_g:
                        self.survivor_index = (self.survivor_index + 1) % len(settings.SURVIVOR_ROSTER)
                        self.reset()
                    elif event.key == pygame.K_h:
                        self.killer_index = (self.killer_index + 1) % len(settings.KILLER_ROSTER)
                        self.reset()
                    elif event.key == pygame.K_q:
                        if self.player.character_id == "builderman":
                            self._start_builder_construction(self.player, "sentry")
                        else:
                            self.player.use_ability1()
                    elif event.key == pygame.K_f:
                        if self.player.character_id == "builderman":
                            self._start_builder_construction(self.player, "dispenser")
                        else:
                            was_crouched = self.player.crouched
                            if self.player.use_ability2():
                                if self.player.character_id == "007n7":
                                    self.player.coolgui_destination = self._dex_spawn_point(self.player)
                                elif self.player.character_id == "two_time" and was_crouched:
                                    distance = math.hypot(
                                        self.enemy.rect.centerx - self.player.rect.centerx,
                                        self.enemy.rect.centery - self.player.rect.centery,
                                    )
                                    if distance <= 30 * settings.STUD:
                                        self.player.speed2_timer = max(self.player.speed2_timer, 1.0)
                    elif event.key == pygame.K_r:
                        if self.player.character_id == "two_time":
                            self._begin_two_time_prayer()
                        else:
                            self.player.use_ability3()
                    elif event.key == pygame.K_v and self.player.character_id in ("two_time", "chance"):
                        self.player.use_ability4()
                    elif event.key == pygame.K_SPACE:
                        if self.player.character_id == "guest":
                            self._try_punch()
    def _mouse_canvas_position(self, pos: tuple[int, int]) -> tuple[int, int]:
        win_w, win_h = self.screen.get_size()
        scale = min(win_w / settings.SCREEN_WIDTH, win_h / settings.SCREEN_HEIGHT)
        scaled_w = settings.SCREEN_WIDTH * scale
        scaled_h = settings.SCREEN_HEIGHT * scale
        offset_x = (win_w - scaled_w) / 2
        offset_y = (win_h - scaled_h) / 2
        x = int((pos[0] - offset_x) / scale)
        y = int((pos[1] - offset_y) / scale)
        return (
            max(0, min(settings.SCREEN_WIDTH - 1, x)),
            max(0, min(settings.SCREEN_HEIGHT - 1, y)),
        )

    def _knock_killer(self, distance: float, survivor: Player | None = None) -> None:
        e, p = self.enemy.rect, (survivor or self.player).rect
        self.enemy.knockback(e.centerx - p.centerx, e.centery - p.centery, distance, self.base_walls)

    def _apply_noob_pending_effects(self) -> None:
        for survivor in self._living_survivors():
            bot = next((bot for bot in self.bots if bot.player is survivor), None)
            if survivor.noob_cola_cleanse_pending:
                survivor.noob_cola_cleanse_pending = False
                survivor.slow_timer = 0.0
                if bot is None:
                    self.corrupt_slow_timer = 0.0
                else:
                    bot.corrupt_slow_timer = 0.0
            if not survivor.noob_slateskin_shatter_pending:
                continue
            survivor.noob_slateskin_shatter_pending = False
            distance = math.hypot(
                self.enemy.rect.centerx - survivor.rect.centerx,
                self.enemy.rect.centery - survivor.rect.centery,
            )
            if distance <= settings.NOOB_SLATESKIN_SHATTER_RADIUS:
                self._knock_killer(settings.NOOB_SLATESKIN_SHATTER_KNOCKBACK, survivor)

    def _try_punch(self, survivor: Player | None = None, award_score: bool = True) -> None:
        p, e = survivor or self.player, self.enemy
        if not p.can_punch():
            return
        parry = p.use_punch()
        p.punch_attack_timer = 0.22
        dx, dy = e.rect.centerx - p.rect.centerx, e.rect.centery - p.rect.centery
        dist = math.hypot(dx, dy)
        in_front = dist == 0.0 or (dx * p.aim_dx + dy * p.aim_dy) / dist > 0.2
        if dist > settings.PUNCH_RANGE or not in_front:
            return  # промах — откат потрачен
        if parry:  # Parry Punch: 35 урона, отброс 13 стадов, оглушение
            self._knock_killer(settings.PARRY_KB, p)
            e.stun_timer = settings.PARRY_STUN_TIME
            if award_score:
                self.score += settings.PARRY_DAMAGE * settings.HIT_SCORE_PER_DAMAGE
        else:  # обычный удар: 25 урона, Helpless + Slowness II, без оглушения
            self._knock_killer(settings.PUNCH_KB, p)
            e.helpless_timer = settings.PUNCH_HELPLESS_TIME
            e.slow_timer = settings.PUNCH_HELPLESS_TIME
            if award_score:
                self.score += settings.PUNCH_DAMAGE * settings.HIT_SCORE_PER_DAMAGE

    def _killer_aim_direction(self) -> tuple[float, float]:
        target_x, target_y = self._mouse_world_position()
        dx = target_x - self.enemy.rect.centerx
        dy = target_y - self.enemy.rect.centery
        length = math.hypot(dx, dy)
        if length <= 0.0:
            dx, dy = self.enemy.dir_x, self.enemy.dir_y
            length = math.hypot(dx, dy) or 1.0
        direction = (dx / length, dy / length)
        self.enemy.dir_x, self.enemy.dir_y = direction
        return direction

    def _player_killer_targets_in_box(
        self,
        direction: tuple[float, float],
        length: float,
        width: float,
        start: float = 6.0,
    ) -> list[Player]:
        magnitude = math.hypot(*direction) or 1.0
        dx, dy = direction[0] / magnitude, direction[1] / magnitude
        targets = []
        ex, ey = self.enemy.rect.center
        for survivor in self._killer_attack_targets():
            tx = survivor.rect.centerx - ex
            ty = survivor.rect.centery - ey
            forward = tx * dx + ty * dy
            sideways = abs(-tx * dy + ty * dx)
            reach = survivor.rect.width / 2
            half_width = width / 2 + survivor.rect.height / 2
            if forward < start - reach or forward > start + length + reach or sideways > half_width:
                continue
            if any(
                wall.inflate(settings.PLAYER_SIZE, settings.PLAYER_SIZE).clipline(
                    (ex, ey),
                    survivor.rect.center,
                )
                for wall in self.base_walls
            ):
                continue
            targets.append(survivor)
        return targets

    def _killer_primary_attack(self) -> None:
        enemy = self.enemy
        if (
            not self.player_is_killer
            or self.killer_m1_cooldown > 0.0
            or enemy.stun_timer > 0.0
            or enemy.helpless_timer > 0.0
        ):
            return
        direction = self._killer_aim_direction()
        self.killer_m1_direction = direction
        self.killer_m1_timer = 0.22
        self.killer_m1_cooldown = settings.KILLER_M1_COOLDOWN
        dx, dy = direction
        px, py = -dy, dx
        ex, ey = enemy.rect.center
        for structure in self.builder_structures:
            tx = structure.rect.centerx - ex
            ty = structure.rect.centery - ey
            forward = tx * dx + ty * dy
            sideways = abs(tx * px + ty * py)
            if (
                0.0 <= forward <= settings.KILLER_M1_RANGE + structure.rect.width / 2
                and sideways <= settings.KILLER_M1_WIDTH / 2 + structure.rect.height / 2
                and not any(
                    wall.inflate(settings.KILLER_SIZE, settings.KILLER_SIZE).clipline(
                        enemy.rect.center,
                        structure.rect.center,
                    )
                    for wall in self.base_walls
                )
            ):
                structure.hp -= settings.BUILDER_STRUCTURE_KILLER_DAMAGE
        self.builder_structures[:] = [
            structure for structure in self.builder_structures if structure.hp > 0.0
        ]
        for target in self._player_killer_targets_in_box(
            direction,
            settings.KILLER_M1_RANGE,
            settings.KILLER_M1_WIDTH,
        ):
            if enemy.character_id == "slasher":
                enemy.slasher_attack_kind = "slash"
                enemy.slasher_attack_timer = 0.22
                enemy.slasher_slash_cd = settings.KILLER_M1_COOLDOWN
                self._slasher_hit_target(target, settings.SLASHER_SLASH_DAMAGE, bleed=True)
            elif enemy.character_id == "c00lkidd":
                self._c00lkidd_hit_target(target, settings.C00LKIDD_TAG_DAMAGE)
            elif enemy.character_id == "1x1":
                if self._onebyone_hit_target(target, settings.ONEBYONE_SLASH_DAMAGE):
                    self._onebyone_apply_poison(
                        target, 1, 5.0, settings.ONEBYONE_POISON_I_DPS,
                    )
                    target.glitched_timer = max(target.glitched_timer, 5.0)
                    target.glitched_level = max(target.glitched_level, 1)
            else:
                self._onebyone_hit_target(target, settings.PLAYER_HIT_DAMAGE)

    def _use_player_killer_ability(self, key: int) -> None:
        enemy = self.enemy
        if (
            not self.player_is_killer
            or enemy.stun_timer > 0.0
            or enemy.helpless_timer > 0.0
        ):
            return
        direction = self._killer_aim_direction()
        target_x, target_y = self._mouse_world_position()
        targets = self._killer_attack_targets()
        nearest = min(
            targets,
            key=lambda survivor: math.hypot(
                survivor.rect.centerx - enemy.rect.centerx,
                survivor.rect.centery - enemy.rect.centery,
            ),
            default=None,
        )

        if enemy.character_id == "slasher":
            if key == pygame.K_q and enemy.slasher_gashing_cd <= 0.0:
                enraged = enemy.raging_pace_timer > 0.0
                enemy.slasher_gashing_cd = (
                    settings.SLASHER_GASHING_ENRAGED_COOLDOWN
                    if enraged else settings.SLASHER_GASHING_COOLDOWN
                )
                enemy.slasher_attack_kind = "gashing"
                enemy.slasher_attack_timer = 0.55
                for survivor in self._player_killer_targets_in_box(
                    direction,
                    settings.SLASHER_GASHING_RANGE,
                    58.0,
                ):
                    self._slasher_hit_target(
                        survivor,
                        settings.SLASHER_GASHING_ENRAGED_DAMAGE
                        if enraged else settings.SLASHER_GASHING_DAMAGE,
                    )
            elif key == pygame.K_f and enemy.slasher_behead_cd <= 0.0:
                behead_targets = self._player_killer_targets_in_box(
                    direction,
                    settings.SLASHER_BEHEAD_RANGE,
                    72.0,
                )
                behead_target = min(
                    behead_targets,
                    key=lambda survivor: math.hypot(
                        survivor.rect.centerx - enemy.rect.centerx,
                        survivor.rect.centery - enemy.rect.centery,
                    ),
                    default=None,
                )
                if behead_target is not None:
                    enraged = enemy.raging_pace_timer > 0.0
                    enemy.slasher_behead_cd = (
                        settings.SLASHER_BEHEAD_ENRAGED_COOLDOWN
                        if enraged else settings.SLASHER_BEHEAD_COOLDOWN
                    )
                    enemy.slasher_attack_kind = "behead"
                    enemy.slasher_attack_timer = 0.4
                    hit = self._slasher_hit_target(
                        behead_target,
                        settings.SLASHER_BEHEAD_ENRAGED_DAMAGE
                        if enraged else settings.SLASHER_BEHEAD_DAMAGE,
                        bleed=True,
                    )
                    if hit:
                        behead_target.helpless_timer = max(
                            behead_target.helpless_timer,
                            settings.SLASHER_BEHEAD_HELPLESS_TIME,
                        )
                        behead_target.slow_timer = max(
                            behead_target.slow_timer,
                            settings.SLASHER_BEHEAD_SLOW_TIME,
                        )
            elif key == pygame.K_r and enemy.raging_pace_cd <= 0.0:
                enemy.raging_pace_timer = settings.SLASHER_RAGE_DURATION
                enemy.raging_pace_cd = settings.SLASHER_RAGE_COOLDOWN
                enemy.raging_stamina_cap_timer = settings.SLASHER_RAGE_STAMINA_CAP_TIME
                enemy.stamina = min(enemy.stamina, float(settings.KILLER_MAX_STAMINA))
                enemy.slasher_reveal_timer = settings.SLASHER_RAGE_DURATION
                self.slasher_revealed_target = nearest
            return

        if enemy.character_id == "c00lkidd":
            if key == pygame.K_q and enemy.c00lkidd_corrupt_cd <= 0.0:
                enemy.c00lkidd_corrupt_cd = settings.C00LKIDD_CORRUPT_COOLDOWN
                dx, dy = target_x - enemy.rect.centerx, target_y - enemy.rect.centery
                length = math.hypot(dx, dy) or 1.0
                self.c00lkidd_projectiles.append(C00lkiddProjectile(
                    float(enemy.rect.centerx), float(enemy.rect.centery),
                    (dx / length, dy / length), settings.C00LKIDD_CORRUPT_LIFETIME,
                ))
            elif key == pygame.K_f and enemy.c00lkidd_tag_cd <= 0.0:
                enemy.c00lkidd_tag_cd = settings.C00LKIDD_TAG_COOLDOWN
                enemy.c00lkidd_tag_direction = direction
                enemy.c00lkidd_tag_active = settings.C00LKIDD_TAG_ACTIVE_TIME
                self.c00lkidd_tag_hit_targets.clear()
                for survivor in targets:
                    self._c00lkidd_tag_hit(survivor)
            elif key == pygame.K_r and enemy.c00lkidd_override_cd <= 0.0:
                enemy.c00lkidd_override_cd = settings.C00LKIDD_OVERRIDE_COOLDOWN
                enemy.c00lkidd_dash_direction = direction
                enemy.c00lkidd_override_charge = settings.C00LKIDD_OVERRIDE_CHARGE
            elif key == pygame.K_v and enemy.c00lkidd_pizza_cd <= 0.0:
                self._spawn_pizza_delivery_bots()
                enemy.c00lkidd_pizza_cd = settings.C00LKIDD_PIZZA_COOLDOWN
            return

        if enemy.character_id == "1x1":
            if key == pygame.K_q and enemy.onebyone_slash_cd <= 0.0:
                enemy.onebyone_slash_cd = settings.ONEBYONE_SLASH_COOLDOWN
                self._onebyone_start_windup("slash", settings.ONEBYONE_SLASH_WINDUP, nearest)
            elif key == pygame.K_f and enemy.onebyone_mass_cd <= 0.0:
                enemy.onebyone_mass_cd = settings.ONEBYONE_MASS_COOLDOWN
                self._onebyone_start_windup("mass", settings.ONEBYONE_MASS_WINDUP, nearest)
            elif key == pygame.K_r and enemy.onebyone_entanglement_cd <= 0.0:
                enemy.onebyone_entanglement_cd = settings.ONEBYONE_ENTANGLEMENT_COOLDOWN
                self._onebyone_start_windup(
                    "entanglement", settings.ONEBYONE_ENTANGLEMENT_WINDUP, nearest,
                )
            elif key == pygame.K_v:
                if (
                    enemy.onebyone_rejuvenate_charges > 0
                    and self.onebyone_corpses
                    and enemy.onebyone_rejuvenate_cd <= 0.0
                ):
                    enemy.onebyone_rejuvenate_cd = settings.ONEBYONE_REJUVENATE_COOLDOWN
                    self._onebyone_start_windup(
                        "rejuvenate", settings.ONEBYONE_REJUVENATE_WINDUP, nearest,
                    )
                elif enemy.onebyone_eye_cd <= 0.0:
                    enemy.onebyone_eye_cd = settings.ONEBYONE_EYE_COOLDOWN
                    self._onebyone_fire_ability("eye")
            return

        if enemy.character_id == "johndoe":
            if key == pygame.K_q and self.trap_cd <= 0.0 and len(self.traps) < self.trap_max:
                point_distance = math.hypot(target_x - enemy.rect.centerx, target_y - enemy.rect.centery)
                trap_rect = pygame.Rect(round(target_x - 18), round(target_y - 18), 36, 36)
                spaced = all(
                    math.hypot(target_x - trap.x, target_y - trap.y) >= settings.KILLER_TRAP_MIN_SPACING
                    for trap in self.traps
                )
                if (
                    point_distance <= settings.KILLER_SIGHT_RADIUS
                    and spaced
                    and trap_rect.collidelist(self.base_walls) == -1
                ):
                    self.traps.append(CorruptTrap(target_x, target_y, settings.KILLER_TRAP_RADIUS))
                    self.trap_cd = settings.KILLER_TRAP_COOLDOWN
            elif key == pygame.K_f and self.spike_cd <= 0.0 and self.spike_timer <= 0.0 and nearest is not None:
                self._spawn_spike_wall(nearest)
                self.spike_timer = settings.KILLER_SPIKE_DURATION
                self.spike_cd = settings.KILLER_SPIKE_COOLDOWN
            elif key == pygame.K_r and self.error_cd <= 0.0:
                self.error_timer = settings.KILLER_ERROR_DURATION
                self.error_cd = settings.KILLER_ERROR_COOLDOWN
                for survivor in targets:
                    survivor.aura_revealed_timer = max(survivor.aura_revealed_timer, self.error_timer)

    def _move_player_killer(self, dt: float, keys) -> None:
        enemy = self.enemy
        self.killer_m1_timer = max(0.0, self.killer_m1_timer - dt)
        self.killer_m1_cooldown = max(0.0, self.killer_m1_cooldown - dt)
        if enemy.stun_timer > 0.0 or enemy.c00lkidd_dash_timer > 0.0:
            return
        dx = float(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - float(keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = float(keys[pygame.K_s] or keys[pygame.K_DOWN]) - float(keys[pygame.K_w] or keys[pygame.K_UP])
        length = math.hypot(dx, dy)
        if length <= 0.0:
            enemy.sprinting = False
            return
        dx, dy = dx / length, dy / length
        shift_held = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        sprinting = (
            shift_held
            and enemy.stamina > settings.KILLER_STAMINA_RESERVE
            and enemy.raging_pace_timer <= 0.0
        )
        speed_mult = settings.KILLER_SPRINT_MULT if sprinting else 1.0
        if sprinting:
            enemy.stamina = max(0.0, enemy.stamina - settings.KILLER_STAMINA_DRAIN * dt)
        else:
            enemy.stamina = min(
                settings.KILLER_MAX_STAMINA,
                enemy.stamina + settings.KILLER_STAMINA_REGEN * dt,
            )
        enemy.sprinting = sprinting
        enemy.dir_x, enemy.dir_y = dx, dy
        slow = settings.SLOWNESS_II_MULT if enemy.slow_timer > 0.0 else 1.0
        step = enemy.speed * speed_mult * slow * 60.0 * dt
        survivor_rects = [survivor.rect for survivor in self._living_survivors()]
        enemy._move_with_walls(dx * step, "x", self.base_walls, survivor_rects)
        enemy._move_with_walls(dy * step, "y", self.base_walls, survivor_rects)

    def _begin_two_time_prayer(self) -> None:
        player = self.player
        ritual = player.two_time_ritual_position
        if player.character_id != "two_time":
            return
        if ritual is None or not player.two_time_ritual_used:
            player.ritual_feedback = "Place a Ritual first"
            player.ritual_feedback_timer = 2.0
            return
        distance = math.hypot(
            player.rect.centerx - ritual[0],
            player.rect.centery - ritual[1],
        )
        if distance > settings.TWO_TIME_RITUAL_RANGE:
            player.ritual_reveal_timer = settings.TWO_TIME_RITUAL_REVEAL_TIME
            player.ritual_feedback = "Too far from Ritual"
            player.ritual_feedback_timer = 2.0
            return
        if not player.use_ability3():
            return
        player.ritual_feedback = "Praying"
        player.ritual_feedback_timer = 0.5

    def _resolve_two_time_dagger(self, survivor: Player) -> None:
        enemy = self.enemy
        direction_x, direction_y = survivor.dagger_direction
        crouched_cast = survivor.dagger_crouched_cast
        if crouched_cast:
            remaining = settings.TWO_TIME_DAGGER_LUNGE
            while remaining > 0.0:
                target_distance = math.hypot(
                    enemy.rect.centerx - survivor.rect.centerx,
                    enemy.rect.centery - survivor.rect.centery,
                )
                if target_distance <= settings.TWO_TIME_DAGGER_RANGE:
                    break
                step = min(8.0, remaining)
                survivor._move_axis(direction_x * step, "x", self.base_walls + self.spikes)
                survivor._move_axis(direction_y * step, "y", self.base_walls + self.spikes)
                remaining -= step
            survivor.crouched = False
            survivor.crouch_timer = 0.0
            survivor.crouch_speed_ramp = 0.0
            survivor.dagger_endlag_timer = settings.TWO_TIME_DAGGER_ENDLAG

        survivor.dagger_attack_timer = 0.25
        survivor.dagger_windup_active = False
        survivor.dagger_crouched_cast = False
        dx = enemy.rect.centerx - survivor.rect.centerx
        dy = enemy.rect.centery - survivor.rect.centery
        distance = math.hypot(dx, dy)
        if distance > settings.TWO_TIME_DAGGER_RANGE:
            return
        if distance > 0.0 and (dx * direction_x + dy * direction_y) / distance < 0.2:
            return
        if any(
            wall.inflate(settings.PLAYER_SIZE, settings.PLAYER_SIZE).clipline(
                survivor.rect.center,
                enemy.rect.center,
            )
            for wall in self.base_walls
        ):
            return

        minions = [*self.onebyone_minions, *self.pizza_delivery_bots]
        closer_minion = min(
            (
                minion for minion in minions
                if math.hypot(
                    minion.rect.centerx - survivor.rect.centerx,
                    minion.rect.centery - survivor.rect.centery,
                ) <= settings.TWO_TIME_DAGGER_RANGE
                and (
                    (minion.rect.centerx - survivor.rect.centerx) * direction_x
                    + (minion.rect.centery - survivor.rect.centery) * direction_y
                ) > 0.0
            ),
            key=lambda minion: math.hypot(
                minion.rect.centerx - survivor.rect.centerx,
                minion.rect.centery - survivor.rect.centery,
            ),
            default=None,
        )
        if closer_minion is not None:
            minion_distance = math.hypot(
                closer_minion.rect.centerx - survivor.rect.centerx,
                closer_minion.rect.centery - survivor.rect.centery,
            )
            if minion_distance < distance:
                closer_minion.hp = max(0.0, closer_minion.hp - settings.TWO_TIME_DAGGER_FRONT_DAMAGE)
                return

        behind_enemy = (
            -dx * enemy.dir_x - dy * enemy.dir_y
        ) / max(1.0, distance) < -0.35
        stun_immune = (
            enemy.character_id == "slasher" and enemy.raging_pace_timer > 0.0
            or enemy.character_id == "c00lkidd" and enemy.c00lkidd_dash_timer > 0.0
        )
        if behind_enemy:
            damage = settings.TWO_TIME_DAGGER_BACK_DAMAGE
            if not stun_immune:
                stun_time = (
                    settings.TWO_TIME_DAGGER_CROUCH_STUN
                    if crouched_cast
                    else settings.TWO_TIME_DAGGER_BACK_STUN
                )
                enemy.stun_timer = max(enemy.stun_timer, stun_time)
            oblation_gain = settings.TWO_TIME_OBLATION_BACK_GAIN
        else:
            damage = settings.TWO_TIME_DAGGER_FRONT_DAMAGE
            enemy.slow_timer = max(enemy.slow_timer, settings.TWO_TIME_DAGGER_FRONT_EFFECT_TIME)
            enemy.helpless_timer = max(enemy.helpless_timer, settings.TWO_TIME_DAGGER_FRONT_EFFECT_TIME)
            oblation_gain = settings.TWO_TIME_OBLATION_FRONT_GAIN

        if not stun_immune:
            survivor.two_time_oblation = min(
                100.0,
                survivor.two_time_oblation + oblation_gain,
            )
        if survivor is self.player:
            self.score += damage * settings.HIT_SCORE_PER_DAMAGE

    def _update_two_time_abilities(self, dt: float) -> None:
        for survivor in self._living_survivors():
            if survivor.character_id != "two_time":
                continue
            if survivor.dagger_windup_active and survivor.dagger_windup_timer <= 0.0:
                self._resolve_two_time_dagger(survivor)

        player = self.player
        if player.character_id != "two_time":
            return
        if player.ritual_feedback_timer <= 0.0:
            player.ritual_feedback = ""
        if player.ritual_channel_active:
            if player.damage_events != player.ritual_channel_damage_events:
                player.ritual_channel_active = False
                player.ritual_channel_timer = 0.0
                player.ritual_feedback = "Ritual interrupted"
                player.ritual_feedback_timer = 2.0
            elif player.ritual_channel_timer <= 0.0:
                if player.ritual_channel_position is None:
                    raise RuntimeError("Two Time ritual channel has no placement position")
                player.two_time_ritual_position = player.ritual_channel_position
                player.two_time_ritual_used = True
                player.ritual_channel_active = False
                player.ritual_feedback = "Ritual placed"
                player.ritual_feedback_timer = 2.0

        ritual = player.two_time_ritual_position
        if not player.praying or ritual is None:
            return
        distance = math.hypot(
            player.rect.centerx - ritual[0],
            player.rect.centery - ritual[1],
        )
        if distance > settings.TWO_TIME_RITUAL_RANGE:
            player.praying = False
            player.ritual_reveal_timer = settings.TWO_TIME_RITUAL_REVEAL_TIME
            player.ritual_feedback = "Too far from Ritual"
            player.ritual_feedback_timer = 2.0
            return
        max_hp = float(getattr(player, "max_hp_override", settings.PLAYER_MAX_HP))
        hp_needed = max(0.0, max_hp - player.hp)
        healing_needed = min(hp_needed, max(0.0, 50.0 - player.two_time_prayer_healed))
        progress_needed = healing_needed * 1.5
        progress_spent = min(
            player.two_time_oblation,
            settings.TWO_TIME_PRAYER_RATE * dt,
            progress_needed,
        )
        player.two_time_oblation -= progress_spent
        healed = progress_spent / 1.5
        player.hp = min(max_hp, player.hp + healed)
        player.two_time_prayer_healed += healed

    def _update_chance_abilities(self) -> None:
        for survivor in self._living_survivors():
            if (
                survivor.character_id != "chance"
                or not survivor.chance_shot_pending
                or survivor.chance_shot_windup_timer > 0.0
            ):
                continue
            survivor.chance_shot_pending = False
            survivor.chance_shot_visual_timer = 0.25
            charges = min(2, survivor.chance_shot_charges)
            survivor.chance_shot_charges = 0
            explosion_chance = 0.25 - 0.10 * charges
            misfire_chance = explosion_chance
            roll = random.random()
            if roll < explosion_chance:
                survivor.chance_explosion_timer = 0.25
                survivor.lose_hp(settings.CHANCE_EXPLOSION_SELF_DAMAGE)
                survivor.chance_gun_broken = True
                blast_size = settings.CHANCE_EXPLOSION_SIZE
                blast = pygame.Rect(
                    survivor.rect.centerx - blast_size // 2,
                    survivor.rect.centery - blast_size // 2,
                    blast_size,
                    blast_size,
                )
                if blast.colliderect(self.enemy.rect):
                    self.enemy.stun_timer = max(
                        self.enemy.stun_timer,
                        settings.CHANCE_EXPLOSION_STUN,
                    )
                survivor.chance_feedback = "Explosion! Gun broken"
            elif roll < explosion_chance + misfire_chance:
                survivor.chance_feedback = "Misfire"
            else:
                distance = math.hypot(
                    self.enemy.rect.centerx - survivor.rect.centerx,
                    self.enemy.rect.centery - survivor.rect.centery,
                )
                if distance <= settings.CHANCE_ONE_SHOT_RANGE:
                    distance_ratio = distance / settings.CHANCE_ONE_SHOT_RANGE
                    stun_time = (
                        settings.CHANCE_ONE_SHOT_STUN_MAX
                        - distance_ratio
                        * (
                            settings.CHANCE_ONE_SHOT_STUN_MAX
                            - settings.CHANCE_ONE_SHOT_STUN_MIN
                        )
                    )
                    self.enemy.stun_timer = max(self.enemy.stun_timer, stun_time)
                    if survivor is self.player:
                        self.score += (
                            settings.CHANCE_ONE_SHOT_DAMAGE
                            * settings.HIT_SCORE_PER_DAMAGE
                        )
                    survivor.chance_feedback = (
                        f"Hit: {settings.CHANCE_ONE_SHOT_DAMAGE:.0f} damage, "
                        f"{stun_time:.1f}s stun"
                    )
                else:
                    survivor.chance_feedback = "Shot out of range"
            survivor.chance_feedback_timer = 2.5

    def _resolve_shedletsky_slashes(self) -> None:
        e = self.enemy
        for survivor in self._living_survivors():
            if (
                survivor.character_id != "shedletsky"
                or survivor.shedletsky_slash_active_timer <= 0.0
                or survivor.shedletsky_slash_hit
            ):
                continue
            dx = e.rect.centerx - survivor.rect.centerx
            dy = e.rect.centery - survivor.rect.centery
            distance = math.hypot(dx, dy)
            if distance > settings.SHEDLETSKY_SLASH_RANGE:
                continue
            if distance > 0.0:
                direction = survivor.shedletsky_slash_direction
                if (dx * direction[0] + dy * direction[1]) / distance < settings.SHEDLETSKY_SLASH_ARC_COS:
                    continue
            if any(
                wall.inflate(settings.PLAYER_SIZE, settings.PLAYER_SIZE).clipline(
                    survivor.rect.center,
                    e.rect.center,
                )
                for wall in self.base_walls
            ):
                continue

            survivor.shedletsky_slash_hit = True
            e.stun_timer = max(e.stun_timer, settings.SHEDLETSKY_SLASH_STUN)
            if survivor is self.player:
                self.score += settings.SHEDLETSKY_SLASH_DAMAGE * settings.HIT_SCORE_PER_DAMAGE

    def _update_slasher_bleeds(self, dt: float) -> None:
        for effect in self.bleeds[:]:
            if effect.target.hp <= 0.0:
                self.bleeds.remove(effect)
                continue
            effect.timer = max(0.0, effect.timer - dt)
            effect.tick_timer -= dt
            while effect.tick_timer <= 0.000001 and effect.ticks_left > 0:
                effect.target.lose_hp(settings.SLASHER_BLEED_DAMAGE)
                effect.ticks_left -= 1
                effect.tick_timer += 1.0
            if effect.timer <= 0.0 or effect.ticks_left <= 0:
                self.bleeds.remove(effect)

    def _add_slasher_bleed(self, target: Player) -> None:
        effect = next((bleed for bleed in self.bleeds if bleed.target is target), None)
        if effect is None:
            self.bleeds.append(SlasherBleed(target, settings.SLASHER_BLEED_DURATION))
        else:
            effect.timer = settings.SLASHER_BLEED_DURATION
            effect.tick_timer = 1.0
            effect.ticks_left = 5

    def _slasher_hit_target(self, target: Player, damage: float, bleed: bool = False) -> bool:
        bot = next((bot for bot in self.bots if bot.player is target), None)
        if (
            self._is_lms_sparing_target(target)
            or
            target.hp <= 0.0
            or target.invuln_timer > 0.0
            or bot is not None and bot.invuln_timer > 0.0
        ):
            return False
        if target.blocking:
            target.on_block_success()
            self.enemy.slow_timer = max(self.enemy.slow_timer, settings.BLOCK_KILLER_SLOW_TIME)
            return False

        target.take_damage(damage)
        if bleed and target.hp > 0.0:
            self._add_slasher_bleed(target)
        if target is self.player:
            self.score += damage * settings.HIT_SCORE_PER_DAMAGE
        if bot is not None:
            bot.invuln_timer = settings.PLAYER_INVULN_TIME
            if target.hp <= 0.0:
                bot.dead = True
        self.killer_focus = target
        self.killer_last_seen = target.rect.copy()
        return True

    def _update_slasher_abilities(self, target: Player | None, distance: float) -> None:
        enemy = self.enemy
        if enemy.character_id != "slasher":
            return
        if self.player_is_killer:
            return

        if (
            target is not None
            and not self.player_is_killer
            and enemy.raging_pace_timer <= 0.0
            and enemy.raging_pace_cd <= 0.0
            and distance <= settings.SLASHER_RAGE_TRIGGER_RANGE
            and enemy.stun_timer <= 0.0
        ):
            enemy.raging_pace_timer = settings.SLASHER_RAGE_DURATION
            enemy.raging_pace_cd = settings.SLASHER_RAGE_COOLDOWN
            enemy.raging_stamina_cap_timer = settings.SLASHER_RAGE_STAMINA_CAP_TIME
            enemy.stamina = min(enemy.stamina, float(settings.KILLER_MAX_STAMINA))
            enemy.slasher_reveal_timer = settings.SLASHER_RAGE_DURATION
            self.slasher_revealed_target = target

        if target is None or enemy.stun_timer > 0.0 or target.invuln_timer > 0.0:
            return
        bot = next((bot for bot in self.bots if bot.player is target), None)
        if bot is not None and bot.invuln_timer > 0.0:
            return

        if enemy.slasher_gashing_cd <= 0.0 and distance <= settings.SLASHER_GASHING_RANGE:
            enraged = enemy.raging_pace_timer > 0.0
            enemy.slasher_attack_kind = "gashing"
            enemy.slasher_attack_timer = 0.55
            enemy.slasher_gashing_cd = (
                settings.SLASHER_GASHING_ENRAGED_COOLDOWN
                if enraged else settings.SLASHER_GASHING_COOLDOWN
            )
            dx = target.rect.centerx - enemy.rect.centerx
            dy = target.rect.centery - enemy.rect.centery
            enemy.knockback(dx, dy, 38.0, self.base_walls)
            targets = []
            for survivor in self._attackable_survivors():
                sx = survivor.rect.centerx - enemy.rect.centerx
                sy = survivor.rect.centery - enemy.rect.centery
                survivor_distance = math.hypot(sx, sy)
                if survivor_distance > settings.SLASHER_GASHING_RANGE:
                    continue
                if survivor_distance > 0.0 and (
                    sx * enemy.dir_x + sy * enemy.dir_y
                ) / survivor_distance < 0.15:
                    continue
                targets.append(survivor)
            for survivor in targets:
                self._slasher_hit_target(
                    survivor,
                    settings.SLASHER_GASHING_ENRAGED_DAMAGE
                    if enraged else settings.SLASHER_GASHING_DAMAGE,
                )
            return

        if distance <= settings.SLASHER_BEHEAD_RANGE and enemy.slasher_behead_cd <= 0.0:
            enraged = enemy.raging_pace_timer > 0.0
            enemy.slasher_attack_kind = "behead"
            enemy.slasher_attack_timer = 0.4
            enemy.slasher_behead_cd = (
                settings.SLASHER_BEHEAD_ENRAGED_COOLDOWN
                if enraged else settings.SLASHER_BEHEAD_COOLDOWN
            )
            hit = self._slasher_hit_target(
                target,
                settings.SLASHER_BEHEAD_ENRAGED_DAMAGE
                if enraged else settings.SLASHER_BEHEAD_DAMAGE,
                bleed=True,
            )
            if hit:
                target.helpless_timer = max(
                    target.helpless_timer,
                    settings.SLASHER_BEHEAD_HELPLESS_TIME,
                )
                target.slow_timer = max(
                    target.slow_timer,
                    settings.SLASHER_BEHEAD_SLOW_TIME,
                )

    def _onebyone_hit_target(self, target: Player, damage: float) -> bool:
        bot = next((bot for bot in self.bots if bot.player is target), None)
        if (
            self._is_lms_sparing_target(target)
            or
            target.hp <= 0.0
            or target.invuln_timer > 0.0
            or bot is not None and bot.invuln_timer > 0.0
        ):
            return False
        if target.blocking:
            target.on_block_success()
            return False
        target.take_damage(damage)
        if target is self.player:
            self.score += damage * settings.HIT_SCORE_PER_DAMAGE
        if bot is not None:
            bot.invuln_timer = settings.PLAYER_INVULN_TIME
            if target.hp <= 0.0:
                bot.dead = True
        return True

    def _onebyone_start_windup(self, kind: str, duration: float, target: Player | None) -> None:
        enemy = self.enemy
        enemy.onebyone_windup_kind = kind
        enemy.onebyone_windup_timer = duration
        if target is not None:
            dx = target.rect.centerx - enemy.rect.centerx
            dy = target.rect.centery - enemy.rect.centery
            distance = math.hypot(dx, dy) or 1.0
            enemy.onebyone_aim_direction = (dx / distance, dy / distance)

    @staticmethod
    def _onebyone_apply_poison(
        target: Player,
        level: int,
        duration: float,
        damage_per_second: float,
    ) -> None:
        if level < target.poisoned_level:
            return
        if level > target.poisoned_level:
            target.poisoned_level = level
            target.poisoned_dps = damage_per_second
            target.poisoned_timer = duration
        else:
            target.poisoned_timer = max(target.poisoned_timer, duration)

    def _onebyone_fire_ability(self, kind: str) -> None:
        enemy = self.enemy
        ex, ey = enemy.rect.center
        dx, dy = enemy.onebyone_aim_direction
        if kind == "slash":
            enemy.onebyone_attack_kind = kind
            enemy.onebyone_attack_timer = 0.35
            for target in self._player_killer_targets_in_box(
                (dx, dy),
                settings.ONEBYONE_SLASH_RANGE,
                40.0,
            ):
                if self._onebyone_hit_target(target, settings.ONEBYONE_SLASH_DAMAGE):
                    self._onebyone_apply_poison(
                        target, 1, 5.0, settings.ONEBYONE_POISON_I_DPS,
                    )
                    target.glitched_timer = max(target.glitched_timer, 5.0)
                    target.glitched_level = max(target.glitched_level, 1)
        elif kind in ("mass", "entanglement"):
            speed = (
                settings.ONEBYONE_MASS_SPEED
                if kind == "mass" else settings.ONEBYONE_ENTANGLEMENT_SPEED
            )
            duration = (
                settings.ONEBYONE_MASS_DURATION
                if kind == "mass"
                else settings.ONEBYONE_ENTANGLEMENT_RANGE / speed
            )
            self.onebyone_projectiles.append(OneByOneProjectile(
                kind=kind,
                x=float(ex),
                y=float(ey),
                direction=(dx, dy),
                speed=speed,
                timer=duration,
                origin=(float(ex), float(ey)),
                radius=17.0 if kind == "mass" else 10.0,
            ))
            enemy.onebyone_attack_kind = kind
            enemy.onebyone_attack_timer = 0.45
            if kind == "mass":
                for target in self._player_killer_targets_in_box(
                    (dx, dy),
                    settings.ONEBYONE_MASS_CLOSE_RANGE * 2.0,
                    settings.ONEBYONE_MASS_CLOSE_RANGE * 2.0,
                    start=0.0,
                ):
                    if self._onebyone_hit_target(target, settings.ONEBYONE_MASS_CLOSE_DAMAGE):
                        self._onebyone_apply_poison(
                            target, 5, 3.0, settings.ONEBYONE_POISON_V_DPS,
                        )
        elif kind == "eye":
            enemy.onebyone_reveal_timer = settings.ONEBYONE_EYE_REVEAL_DURATION
            enemy.onebyone_speed_timer = settings.ONEBYONE_EYE_SPEED_DURATION
            enemy.onebyone_blindness_timer = max(
                enemy.onebyone_blindness_timer,
                settings.ONEBYONE_EYE_BLIND_DURATION,
            )
            enemy.onebyone_attack_kind = kind
            enemy.onebyone_attack_timer = 0.6
            for target in self._attackable_survivors():
                target.aura_revealed_timer = max(
                    target.aura_revealed_timer,
                    settings.ONEBYONE_EYE_REVEAL_DURATION,
                )
        elif kind == "rejuvenate":
            if not self.onebyone_corpses or enemy.onebyone_rejuvenate_charges <= 0:
                return
            corpse = min(
                self.onebyone_corpses,
                key=lambda point: math.hypot(point[0] - ex, point[1] - ey),
            )
            self.onebyone_corpses.remove(corpse)
            rect = pygame.Rect(0, 0, 26, 30)
            rect.center = corpse
            appearance = Player(
                rect.x,
                rect.y,
                random.choice(settings.SURVIVOR_ROSTER)["id"],
            )
            appearance.model_tint = (90, 255, 100)
            self.onebyone_minions.append(RottenMinion(
                rect,
                float(rect.x),
                float(rect.y),
                appearance=appearance,
            ))
            enemy.onebyone_rejuvenate_charges -= 1
            enemy.onebyone_attack_kind = kind
            enemy.onebyone_attack_timer = 0.7

    def _update_onebyone_projectiles(self, dt: float) -> None:
        survivors = self._attackable_survivors()
        for projectile in self.onebyone_projectiles[:]:
            travel = projectile.speed * dt
            steps = max(1, int(math.ceil(travel / 8.0)))
            step_x = projectile.direction[0] * travel / steps
            step_y = projectile.direction[1] * travel / steps
            remove = False
            for _ in range(steps):
                projectile.x += step_x
                projectile.y += step_y
                projectile.timer -= dt / steps
                hitbox = pygame.Rect(
                    round(projectile.x - projectile.radius),
                    round(projectile.y - projectile.radius),
                    round(projectile.radius * 2),
                    round(projectile.radius * 2),
                )
                if hitbox.collidelist(self.base_walls) != -1:
                    remove = True
                    break
                for target in survivors:
                    if id(target) in projectile.hit_targets or not hitbox.colliderect(target.rect):
                        continue
                    projectile.hit_targets.add(id(target))
                    if projectile.kind == "mass":
                        hit = self._onebyone_hit_target(target, settings.ONEBYONE_MASS_DAMAGE)
                        if hit:
                            self._onebyone_apply_poison(
                                target, 5, 3.0, settings.ONEBYONE_POISON_V_DPS,
                            )
                    elif self._onebyone_hit_target(target, settings.ONEBYONE_ENTANGLEMENT_DAMAGE):
                        target.entangled_timer = max(
                            target.entangled_timer,
                            settings.ONEBYONE_ENTANGLEMENT_DURATION,
                        )
                        target.slowness_x_timer = max(
                            target.slowness_x_timer,
                            settings.ONEBYONE_ENTANGLEMENT_SLOW_DURATION,
                        )
                        target.aura_revealed_timer = max(
                            target.aura_revealed_timer,
                            settings.ONEBYONE_ENTANGLEMENT_DURATION,
                        )
                    if projectile.kind == "entanglement":
                        remove = True
                        break
                if remove or projectile.timer <= 0.0:
                    remove = True
                    break
            if remove:
                self.onebyone_projectiles.remove(projectile)

    def _update_onebyone_minions(self, dt: float) -> None:
        survivors = self._attackable_survivors()
        for minion in self.onebyone_minions[:]:
            if minion.hp <= 0.0:
                self.onebyone_minions.remove(minion)
                continue
            minion.attack_timer = max(0.0, minion.attack_timer - dt)
            if minion.target not in survivors or (
                minion.target is not None
                and math.hypot(
                    minion.target.rect.centerx - minion.rect.centerx,
                    minion.target.rect.centery - minion.rect.centery,
                ) > settings.ONEBYONE_MINION_FORGET_RANGE
            ):
                minion.target = None
            if minion.target is None:
                candidates = [
                    survivor for survivor in survivors
                    if math.hypot(
                        survivor.rect.centerx - minion.rect.centerx,
                        survivor.rect.centery - minion.rect.centery,
                    ) <= settings.ONEBYONE_MINION_TARGET_RANGE
                ]
                minion.target = min(
                    candidates,
                    key=lambda survivor: math.hypot(
                        survivor.rect.centerx - minion.rect.centerx,
                        survivor.rect.centery - minion.rect.centery,
                    ),
                    default=None,
                )
            if minion.target is None:
                minion.wander_timer = max(0.0, minion.wander_timer - dt)
                if minion.wander_timer <= 0.0:
                    angle = random.random() * math.tau
                    minion.wander_direction = (math.cos(angle), math.sin(angle))
                    minion.wander_timer = 1.5
                dx, dy = minion.wander_direction
            else:
                dx = minion.target.rect.centerx - minion.rect.centerx
                dy = minion.target.rect.centery - minion.rect.centery
                distance = math.hypot(dx, dy)
                if distance <= 24.0:
                    if minion.attack_timer <= 0.0:
                        self._onebyone_hit_target(minion.target, settings.ONEBYONE_MINION_DAMAGE)
                        minion.attack_timer = settings.ONEBYONE_MINION_ATTACK_COOLDOWN
                    continue
                cell = settings.NAV_CELL_SIZE
                goal = (
                    minion.target.rect.centerx // cell,
                    minion.target.rect.centery // cell,
                )
                minion.path_timer = max(0.0, minion.path_timer - dt)
                if goal != minion.path_goal or minion.path_timer <= 0.0:
                    minion.path_goal = goal
                    minion.path = self.enemy._find_path(
                        (minion.rect.centerx // cell, minion.rect.centery // cell),
                        goal,
                        self.base_walls,
                    )
                    minion.path_timer = 0.4
                while minion.path:
                    waypoint = (
                        minion.path[0][0] * cell + cell // 2,
                        minion.path[0][1] * cell + cell // 2,
                    )
                    if math.hypot(
                        waypoint[0] - minion.rect.centerx,
                        waypoint[1] - minion.rect.centery,
                    ) >= 8.0:
                        break
                    minion.path.pop(0)
                if minion.path:
                    waypoint = (
                        minion.path[0][0] * cell + cell // 2,
                        minion.path[0][1] * cell + cell // 2,
                    )
                    dx = waypoint[0] - minion.rect.centerx
                    dy = waypoint[1] - minion.rect.centery
                    distance = math.hypot(dx, dy) or 1.0
                else:
                    continue
                dx, dy = dx / distance, dy / distance
            minion.direction = (dx, dy)
            old_x, old_y = minion.pos_x, minion.pos_y
            minion.pos_x += dx * settings.ONEBYONE_MINION_SPEED * dt
            minion.pos_y += dy * settings.ONEBYONE_MINION_SPEED * dt
            minion.rect.topleft = (round(minion.pos_x), round(minion.pos_y))
            if minion.rect.collidelist(self.base_walls) != -1:
                minion.pos_x, minion.pos_y = old_x, old_y
                minion.rect.topleft = (round(old_x), round(old_y))
                minion.path.clear()
                minion.path_timer = 0.0
            if minion.appearance is not None:
                minion.appearance.set_center(*minion.rect.center)
                minion.appearance.aim_dx, minion.appearance.aim_dy = minion.direction
                minion.appearance.sprinting = True

    def _update_onebyone_abilities(self, target: Player | None, distance: float, dt: float) -> None:
        enemy = self.enemy
        if enemy.character_id != "1x1":
            return
        enemy.onebyone_slash_cd = max(0.0, enemy.onebyone_slash_cd - dt)
        enemy.onebyone_mass_cd = max(0.0, enemy.onebyone_mass_cd - dt)
        enemy.onebyone_entanglement_cd = max(0.0, enemy.onebyone_entanglement_cd - dt)
        enemy.onebyone_eye_cd = max(0.0, enemy.onebyone_eye_cd - dt)
        enemy.onebyone_rejuvenate_cd = max(0.0, enemy.onebyone_rejuvenate_cd - dt)
        enemy.onebyone_attack_timer = max(0.0, enemy.onebyone_attack_timer - dt)
        enemy.onebyone_reveal_timer = max(0.0, enemy.onebyone_reveal_timer - dt)
        enemy.onebyone_speed_timer = max(0.0, enemy.onebyone_speed_timer - dt)
        enemy.onebyone_blindness_timer = max(0.0, enemy.onebyone_blindness_timer - dt)
        self._update_onebyone_projectiles(dt)
        self._update_onebyone_minions(dt)

        if enemy.onebyone_windup_kind is not None:
            enemy.onebyone_windup_timer = max(0.0, enemy.onebyone_windup_timer - dt)
            if enemy.onebyone_windup_timer <= 0.0:
                kind = enemy.onebyone_windup_kind
                enemy.onebyone_windup_kind = None
                self._onebyone_fire_ability(kind)
            return
        if self.player_is_killer:
            return
        if target is None:
            if (
                self._living_survivors()
                and enemy.onebyone_eye_cd <= 0.0
                and enemy.stun_timer <= 0.0
                and enemy.helpless_timer <= 0.0
            ):
                enemy.onebyone_eye_cd = settings.ONEBYONE_EYE_COOLDOWN
                self._onebyone_start_windup(
                    "eye",
                    settings.ONEBYONE_EYE_WINDUP,
                    None,
                )
            return
        if enemy.stun_timer > 0.0 or enemy.helpless_timer > 0.0:
            return
        if (
            enemy.onebyone_rejuvenate_charges > 0
            and self.onebyone_corpses
            and enemy.onebyone_rejuvenate_cd <= 0.0
        ):
            enemy.onebyone_rejuvenate_cd = settings.ONEBYONE_REJUVENATE_COOLDOWN
            self._onebyone_start_windup(
                "rejuvenate", settings.ONEBYONE_REJUVENATE_WINDUP, target,
            )
        elif enemy.onebyone_eye_cd <= 0.0:
            enemy.onebyone_eye_cd = settings.ONEBYONE_EYE_COOLDOWN
            self._onebyone_start_windup("eye", settings.ONEBYONE_EYE_WINDUP, target)
        elif distance <= settings.ONEBYONE_SLASH_RANGE and enemy.onebyone_slash_cd <= 0.0:
            enemy.onebyone_slash_cd = settings.ONEBYONE_SLASH_COOLDOWN
            self._onebyone_start_windup("slash", settings.ONEBYONE_SLASH_WINDUP, target)
        elif (
            distance <= settings.ONEBYONE_ENTANGLEMENT_RANGE
            and distance > settings.ONEBYONE_SLASH_RANGE
            and enemy.onebyone_entanglement_cd <= 0.0
        ):
            enemy.onebyone_entanglement_cd = settings.ONEBYONE_ENTANGLEMENT_COOLDOWN
            self._onebyone_start_windup(
                "entanglement", settings.ONEBYONE_ENTANGLEMENT_WINDUP, target,
            )
        elif distance > settings.ONEBYONE_SLASH_RANGE and enemy.onebyone_mass_cd <= 0.0:
            enemy.onebyone_mass_cd = settings.ONEBYONE_MASS_COOLDOWN
            self._onebyone_start_windup("mass", settings.ONEBYONE_MASS_WINDUP, target)

    def _update_onebyone_poison(self, dt: float) -> None:
        for survivor in self._living_survivors():
            if survivor.poisoned_timer <= 0.0:
                survivor.poisoned_dps = 0.0
                survivor.poisoned_level = 0
                continue
            elapsed = min(dt, survivor.poisoned_timer)
            survivor.lose_hp(survivor.poisoned_dps * elapsed)
            survivor.poisoned_timer = max(0.0, survivor.poisoned_timer - dt)
            if survivor.hp <= 0.0:
                bot = next((bot for bot in self.bots if bot.player is survivor), None)
                if bot is not None:
                    bot.dead = True

    def _mouse_world_position(self) -> tuple[float, float]:
        mx, my = self._mouse_canvas_position(pygame.mouse.get_pos())
        return (
            self.cam_x + mx * settings.VIEW_WIDTH / settings.SCREEN_WIDTH,
            self.cam_y + my * settings.VIEW_HEIGHT / settings.SCREEN_HEIGHT,
        )

    def _c00lkidd_hit_target(self, target: Player, damage: float) -> bool:
        bot = next((bot for bot in self.bots if bot.player is target), None)
        if (
            self._is_lms_sparing_target(target)
            or
            target.hp <= 0.0
            or target.invuln_timer > 0.0
            or bot is not None and bot.invuln_timer > 0.0
        ):
            return False
        if target.blocking:
            target.on_block_success()
            return False
        target.take_damage(damage)
        if target is self.player:
            self.score += damage * settings.HIT_SCORE_PER_DAMAGE
        if bot is not None:
            bot.invuln_timer = settings.PLAYER_INVULN_TIME
            if target.hp <= 0.0:
                bot.dead = True
        return True

    @staticmethod
    def _apply_burning(target: Player, duration: float, total_damage: float) -> None:
        if duration >= target.burning_timer:
            target.burning_timer = duration
            target.burning_dps = total_damage / duration

    def _c00lkidd_tag_hit(self, target: Player) -> bool:
        enemy = self.enemy
        target_id = id(target)
        if (
            self._is_lms_sparing_target(target)
            or enemy.c00lkidd_tag_active <= 0.0
            or target_id in self.c00lkidd_tag_hit_targets
        ):
            return False
        dx = target.rect.centerx - enemy.rect.centerx
        dy = target.rect.centery - enemy.rect.centery
        aim_x, aim_y = enemy.c00lkidd_tag_direction
        forward = dx * aim_x + dy * aim_y
        sideways = abs(-dy * aim_x + dx * aim_y)
        if (
            forward < 0.0
            or forward > settings.C00LKIDD_TAG_RANGE + target.rect.width / 2
            or sideways > 22.0 + target.rect.height / 2
            or any(
                wall.inflate(settings.PLAYER_SIZE, settings.PLAYER_SIZE).clipline(
                    enemy.rect.center,
                    target.rect.center,
                )
                for wall in self.base_walls
            )
        ):
            return False
        self.c00lkidd_tag_hit_targets.add(target_id)
        return self._c00lkidd_hit_target(target, settings.C00LKIDD_TAG_DAMAGE)

    def _c00lkidd_override_hit(self, target: Player) -> bool:
        if self._is_lms_sparing_target(target):
            return False
        target_id = id(target)
        if target_id in self.c00lkidd_dash_hit_targets:
            return False
        self.c00lkidd_dash_hit_targets.add(target_id)
        hit = self._c00lkidd_hit_target(target, settings.C00LKIDD_OVERRIDE_DAMAGE)
        self.enemy.c00lkidd_dash_timer = 0.0
        if not hit:
            return False
        self._apply_burning(
            target,
            settings.C00LKIDD_OVERRIDE_BURN_DURATION,
            settings.C00LKIDD_OVERRIDE_TOTAL_DAMAGE - settings.C00LKIDD_OVERRIDE_DAMAGE,
        )
        target.aura_revealed_timer = max(
            target.aura_revealed_timer,
            settings.C00LKIDD_OVERRIDE_REVEAL_DURATION,
        )
        dx = target.rect.centerx - self.enemy.rect.centerx
        dy = target.rect.centery - self.enemy.rect.centery
        length = math.hypot(dx, dy) or 1.0
        for _ in range(int(settings.C00LKIDD_OVERRIDE_KNOCKBACK // 8.0)):
            target._move_axis(dx / length * 8.0, "x", self.base_walls)
            target._move_axis(dy / length * 8.0, "y", self.base_walls)
        return True

    def _update_c00lkidd_projectiles(self, dt: float) -> None:
        for projectile in self.c00lkidd_projectiles[:]:
            travel = settings.C00LKIDD_CORRUPT_SPEED * dt
            steps = max(1, int(math.ceil(travel / 8.0)))
            step_x = projectile.direction[0] * travel / steps
            step_y = projectile.direction[1] * travel / steps
            projectile.timer -= dt
            for _ in range(steps):
                projectile.x += step_x
                projectile.y += step_y
                hitbox = pygame.Rect(round(projectile.x - 8), round(projectile.y - 8), 16, 16)
                for target in self._attackable_survivors():
                    if id(target) in projectile.hit_targets or not hitbox.colliderect(target.rect):
                        continue
                    projectile.hit_targets.add(id(target))
                    if self._c00lkidd_hit_target(target, settings.C00LKIDD_CORRUPT_DAMAGE):
                        target.slow1_timer = max(
                            target.slow1_timer,
                            settings.C00LKIDD_CORRUPT_SLOW_DURATION,
                        )
                        target.aura_revealed_timer = max(
                            target.aura_revealed_timer,
                            settings.C00LKIDD_CORRUPT_REVEAL_DURATION,
                        )
                if projectile.timer <= 0.0:
                    break
            if projectile.timer <= 0.0:
                self.c00lkidd_projectiles.remove(projectile)

    def _spawn_pizza_delivery_bots(self) -> None:
        ex, ey = self.enemy.rect.center
        for offset in (-16, 16):
            rect = pygame.Rect(0, 0, 24, 28)
            rect.center = (ex + offset, ey)
            self.pizza_delivery_bots.append(
                PizzaDeliveryBot(rect, float(rect.x), float(rect.y))
            )

    def _update_pizza_delivery_bots(self, dt: float) -> None:
        cell = settings.NAV_CELL_SIZE
        for minion in self.pizza_delivery_bots[:]:
            minion.timer -= dt
            minion.spawn_lock = max(0.0, minion.spawn_lock - dt)
            if minion.timer <= 0.0 or minion.hp <= 0.0:
                self.pizza_delivery_bots.remove(minion)
                continue
            survivors = self._attackable_survivors()
            if minion.target not in survivors:
                nearest = sorted(
                    survivors,
                    key=lambda survivor: math.hypot(
                        survivor.rect.centerx - minion.rect.centerx,
                        survivor.rect.centery - minion.rect.centery,
                    ),
                )[:3]
                minion.target = random.choice(nearest) if nearest else None
            target = minion.target
            if target is None or minion.spawn_lock > 0.0:
                continue
            dx = target.rect.centerx - minion.rect.centerx
            dy = target.rect.centery - minion.rect.centery
            distance = math.hypot(dx, dy)
            if distance <= settings.C00LKIDD_PIZZA_RANGE:
                if self._c00lkidd_hit_target(target, settings.C00LKIDD_PIZZA_DAMAGE):
                    self._apply_burning(
                        target,
                        settings.C00LKIDD_PIZZA_EFFECT_DURATION,
                        settings.C00LKIDD_PIZZA_TOTAL_DAMAGE - settings.C00LKIDD_PIZZA_DAMAGE,
                    )
                    target.slow_timer = max(target.slow_timer, settings.C00LKIDD_PIZZA_EFFECT_DURATION)
                    target.aura_revealed_timer = max(
                        target.aura_revealed_timer,
                        settings.C00LKIDD_PIZZA_REVEAL_DURATION,
                    )
                self.pizza_delivery_bots.remove(minion)
                continue
            minion.direction = (dx / distance, dy / distance)
            goal = (target.rect.centerx // cell, target.rect.centery // cell)
            minion.path_timer = max(0.0, minion.path_timer - dt)
            if minion.path_timer <= 0.0 or goal != minion.path_goal:
                minion.path_goal = goal
                minion.path = self.enemy._find_path(
                    (minion.rect.centerx // cell, minion.rect.centery // cell),
                    goal,
                    self.base_walls,
                )
                minion.path_timer = 0.4
            if minion.path:
                waypoint = minion.path[0]
                wx = waypoint[0] * cell + cell // 2
                wy = waypoint[1] * cell + cell // 2
                if math.hypot(wx - minion.rect.centerx, wy - minion.rect.centery) < 8.0:
                    minion.path.pop(0)
                    if minion.path:
                        wx = minion.path[0][0] * cell + cell // 2
                        wy = minion.path[0][1] * cell + cell // 2
                dx, dy = wx - minion.rect.centerx, wy - minion.rect.centery
                distance = math.hypot(dx, dy) or 1.0
                minion.direction = (dx / distance, dy / distance)
            speed = (
                settings.C00LKIDD_PIZZA_FAR_SPEED
                if distance > settings.C00LKIDD_PIZZA_FAR_RANGE
                else settings.C00LKIDD_PIZZA_SPEED
            )
            step = speed * dt
            minion.pos_x += minion.direction[0] * step
            minion.pos_y += minion.direction[1] * step
            minion.rect.topleft = (round(minion.pos_x), round(minion.pos_y))
            if minion.rect.collidelist(self.base_walls) != -1:
                minion.pos_x -= minion.direction[0] * step
                minion.pos_y -= minion.direction[1] * step
                minion.rect.topleft = (round(minion.pos_x), round(minion.pos_y))

    def _update_c00lkidd_abilities(self, target: Player | None, distance: float, dt: float) -> None:
        enemy = self.enemy
        if enemy.character_id != "c00lkidd":
            return
        enemy.c00lkidd_tag_cd = max(0.0, enemy.c00lkidd_tag_cd - dt)
        enemy.c00lkidd_corrupt_cd = max(0.0, enemy.c00lkidd_corrupt_cd - dt)
        enemy.c00lkidd_override_cd = max(0.0, enemy.c00lkidd_override_cd - dt)
        enemy.c00lkidd_pizza_cd = max(0.0, enemy.c00lkidd_pizza_cd - dt)
        enemy.c00lkidd_tag_active = max(0.0, enemy.c00lkidd_tag_active - dt)
        self._update_c00lkidd_projectiles(dt)
        self._update_pizza_delivery_bots(dt)

        if enemy.c00lkidd_tag_windup > 0.0:
            enemy.c00lkidd_tag_windup = max(0.0, enemy.c00lkidd_tag_windup - dt)
            if enemy.c00lkidd_tag_windup <= 0.0:
                enemy.c00lkidd_tag_active = settings.C00LKIDD_TAG_ACTIVE_TIME
            return
        if enemy.c00lkidd_tag_active > 0.0:
            for survivor in self._attackable_survivors():
                self._c00lkidd_tag_hit(survivor)

        if enemy.c00lkidd_override_charge > 0.0:
            enemy.c00lkidd_override_charge = max(0.0, enemy.c00lkidd_override_charge - dt)
            if enemy.c00lkidd_override_charge <= 0.0:
                enemy.c00lkidd_override_windup = settings.C00LKIDD_OVERRIDE_WINDUP
            return
        if enemy.c00lkidd_override_windup > 0.0:
            enemy.c00lkidd_override_windup = max(0.0, enemy.c00lkidd_override_windup - dt)
            if enemy.c00lkidd_override_windup <= 0.0:
                enemy.c00lkidd_dash_timer = settings.C00LKIDD_OVERRIDE_DURATION
                self.c00lkidd_dash_hit_targets.clear()
            return
        if enemy.c00lkidd_dash_timer > 0.0 or enemy.stun_timer > 0.0:
            return
        if target is None:
            if (
                self._living_survivors()
                and enemy.c00lkidd_pizza_cd <= 0.0
                and enemy.helpless_timer <= 0.0
            ):
                self._spawn_pizza_delivery_bots()
                enemy.c00lkidd_pizza_cd = settings.C00LKIDD_PIZZA_COOLDOWN
            return
        if enemy.helpless_timer > 0.0:
            return
        if self.player_is_killer:
            return

        if (
            enemy.c00lkidd_override_cd <= 0.0
            and 80.0 < distance <= 720.0
        ):
            dx = target.rect.centerx - enemy.rect.centerx
            dy = target.rect.centery - enemy.rect.centery
            length = math.hypot(dx, dy) or 1.0
            enemy.c00lkidd_dash_direction = (dx / length, dy / length)
            enemy.c00lkidd_override_cd = settings.C00LKIDD_OVERRIDE_COOLDOWN
            enemy.c00lkidd_override_charge = settings.C00LKIDD_OVERRIDE_CHARGE
            return
        if enemy.c00lkidd_pizza_cd <= 0.0 and distance <= settings.KILLER_SIGHT_RADIUS:
            self._spawn_pizza_delivery_bots()
            enemy.c00lkidd_pizza_cd = settings.C00LKIDD_PIZZA_COOLDOWN
        if enemy.c00lkidd_corrupt_cd <= 0.0:
            mx, my = self._mouse_world_position()
            dx, dy = mx - enemy.rect.centerx, my - enemy.rect.centery
            length = math.hypot(dx, dy)
            if length < 1.0:
                dx = target.rect.centerx - enemy.rect.centerx
                dy = target.rect.centery - enemy.rect.centery
                length = math.hypot(dx, dy) or 1.0
            self.c00lkidd_projectiles.append(C00lkiddProjectile(
                float(enemy.rect.centerx),
                float(enemy.rect.centery),
                (dx / length, dy / length),
                settings.C00LKIDD_CORRUPT_LIFETIME,
            ))
            enemy.c00lkidd_corrupt_cd = settings.C00LKIDD_CORRUPT_COOLDOWN
        if distance <= settings.C00LKIDD_TAG_RANGE and enemy.c00lkidd_tag_cd <= 0.0:
            dx = target.rect.centerx - enemy.rect.centerx
            dy = target.rect.centery - enemy.rect.centery
            length = math.hypot(dx, dy) or 1.0
            enemy.c00lkidd_tag_direction = (dx / length, dy / length)
            enemy.c00lkidd_tag_cd = settings.C00LKIDD_TAG_COOLDOWN
            enemy.c00lkidd_tag_windup = settings.C00LKIDD_TAG_WINDUP
            self.c00lkidd_tag_hit_targets.clear()

    def _update_burning(self, dt: float) -> None:
        for survivor in self._living_survivors():
            if survivor.burning_timer <= 0.0:
                survivor.burning_dps = 0.0
                continue
            elapsed = min(dt, survivor.burning_timer)
            survivor.lose_hp(survivor.burning_dps * elapsed)
            survivor.burning_timer = max(0.0, survivor.burning_timer - dt)
            if survivor.hp <= 0.0:
                bot = next((bot for bot in self.bots if bot.player is survivor), None)
                if bot is not None:
                    bot.dead = True

    def _resolve_killer_contact(self) -> None:
        if self.player_is_killer:
            return
        p, e = self.player, self.enemy
        touch_rect = e.rect.inflate(2, 2)
        survivors = [
            survivor for survivor in self._attackable_survivors()
            if survivor.rect.colliderect(touch_rect)
        ]
        clones = [
            clone for clone in self.clones
            if clone.timer > 0.0 and clone.player.hp > 0.0
            and clone.player.rect.colliderect(touch_rect)
        ]
        if clones and survivors:
            target_clone = max(clones, key=lambda clone: clone.player.hp)
            target_survivor = max(survivors, key=lambda survivor: survivor.hp)
            if target_clone.player.hp >= target_survivor.hp:
                self._resolve_one_survivor_contact(target_clone.player)
                return
        for survivor in survivors:
            bot = next((bot for bot in self.bots if bot.player is survivor), None)
            if bot is not None and bot.invuln_timer > 0.0:
                continue
            hp_before = survivor.hp
            self._resolve_one_survivor_contact(survivor)
            if bot is not None and (
                e.character_id != "slasher" or survivor.hp < hp_before
            ):
                bot.invuln_timer = settings.PLAYER_INVULN_TIME
                if survivor.hp <= 0.0:
                    bot.dead = True
        if survivors:
            return
        for state in clones:
            if state.player.hp <= 0.0:
                continue
            self._resolve_one_survivor_contact(state.player)
            if state.player.hp <= 0.0:
                state.timer = 0.0

    def _resolve_one_survivor_contact(self, p: Player) -> None:
        e = self.enemy
        if self._is_lms_sparing_target(p):
            return
        if e.character_id == "c00lkidd" and e.c00lkidd_dash_timer > 0.0:
            self._c00lkidd_override_hit(p)
            return
        if p.charging:  # Charge: 5 урона и отброс на 6–11 стадов
            frac = min(1.0, p.charge_elapsed / settings.CHARGE_DURATION)
            dist = settings.CHARGE_KB_MIN + (settings.CHARGE_KB_MAX - settings.CHARGE_KB_MIN) * frac
            self._knock_killer(dist, p)
            p.end_charge()
            self.score += settings.CHARGE_DAMAGE * settings.HIT_SCORE_PER_DAMAGE
            return
        if e.stun_timer > 0.0 or p.invuln_timer > 0.0:
            return
        if p.blocking:  # успешный блок M1: урон отменён, убийца замедлен
            p.on_block_success()
            e.slow_timer = max(e.slow_timer, settings.BLOCK_KILLER_SLOW_TIME)
            return
        if e.character_id == "slasher":
            if e.slasher_slash_cd > 0.0:
                return
            enraged = e.raging_pace_timer > 0.0
            e.slasher_slash_cd = (
                settings.SLASHER_SLASH_ENRAGED_COOLDOWN
                if enraged else settings.SLASHER_SLASH_COOLDOWN
            )
            e.slasher_attack_kind = "slash"
            e.slasher_attack_timer = 0.25
            self._slasher_hit_target(p, settings.SLASHER_SLASH_DAMAGE, bleed=True)
            return
        if e.character_id == "c00lkidd":
            self._c00lkidd_tag_hit(p)
            return
        p.take_damage(settings.PLAYER_HIT_DAMAGE)

    def _spawn_spike_wall(self, target: Player | None = None) -> None:
        ex, ey = self.enemy.rect.center
        target = target or self.killer_focus or self.player
        px, py = target.rect.center
        dx, dy = px - ex, py - ey
        self.spikes.clear()
        half = settings.KILLER_SPIKE_COUNT // 2
        if abs(dx) >= abs(dy):
            dir_x = 1 if dx >= 0 else -1
            base_x = int(ex + dir_x * 64)
            for i in range(-half, half + 1):
                r = pygame.Rect(base_x - 14, int(ey + i * 32 - 14), 28, 28)
                if not any(r.colliderect(w) for w in self.base_walls) and not r.colliderect(target.rect):
                    self.spikes.append(r)
        else:
            dir_y = 1 if dy >= 0 else -1
            base_y = int(ey + dir_y * 64)
            for i in range(-half, half + 1):
                r = pygame.Rect(int(ex + i * 32 - 14), base_y - 14, 28, 28)
                if not any(r.colliderect(w) for w in self.base_walls) and not r.colliderect(target.rect):
                    self.spikes.append(r)
        self.spike_timer = settings.KILLER_SPIKE_DURATION
        self.spike_cd = settings.KILLER_SPIKE_COOLDOWN

    def _start_item_use(self, kind: str) -> None:
        if self.spectating or self.player.hp <= 0.0 or self.item_use_kind is not None:
            return
        if self.item_inventory.get(kind, 0) <= 0:
            return
        if kind == "medkit":
            max_hp = float(getattr(self.player, "max_hp_override", settings.PLAYER_MAX_HP))
            if self.player.hp >= max_hp:
                self.item_feedback = "Already at full health"
                self.item_feedback_timer = 1.5
                return
            duration = settings.ITEM_USE_MEDKIT_TIME
        elif kind == "cola":
            duration = settings.ITEM_USE_COLA_TIME
        else:
            return
        self.item_use_kind = kind
        self.item_use_timer = duration
        self.item_use_duration = duration
        self.item_use_damage_events = self.player.damage_events
        self.item_feedback = ""
        self.item_feedback_timer = 0.0

    def _update_item_use(self, dt: float) -> None:
        if self.item_feedback_timer > 0.0:
            self.item_feedback_timer = max(0.0, self.item_feedback_timer - dt)
        kind = self.item_use_kind
        if kind is None:
            return
        if self.player.hp <= 0.0 or self.player.damage_events != self.item_use_damage_events:
            self.item_use_kind = None
            self.item_use_timer = 0.0
            self.item_use_duration = 0.0
            self.item_feedback = "Interrupted - item kept"
            self.item_feedback_timer = 2.0
            return
        self.item_use_timer = max(0.0, self.item_use_timer - dt)
        if self.item_use_timer > 0.0:
            return

        self.item_inventory[kind] -= 1
        if kind == "medkit":
            max_hp = float(getattr(self.player, "max_hp_override", settings.PLAYER_MAX_HP))
            self.player.hp = min(max_hp, self.player.hp + settings.MEDKIT_HEAL)
            self.item_feedback = "Medkit used"
        else:
            self.cola_timer = settings.COLA_BOOST_TIME
            self.player.stamina = min(
                float(settings.PLAYER_MAX_STAMINA),
                self.player.stamina + settings.COLA_STAMINA_GAIN,
            )
            self.player.exhausted = False
            self.item_feedback = "Bloxy Cola used"
        self.item_use_kind = None
        self.item_use_duration = 0.0
        self.item_feedback_timer = 1.5

    def _update_items(self, dt: float) -> None:
        if self.cola_timer > 0.0:
            self.cola_timer = max(0.0, self.cola_timer - dt)

        for item in self.items[:]:
            collectors = [(self.player, None)] if self.player.hp > 0.0 else []
            collectors.extend(
                (bot.player, bot)
                for bot in self.bots
                if not bot.dead and bot.player.hp > 0.0
            )
            for survivor, bot in collectors:
                if not survivor.rect.colliderect(item.rect):
                    continue
                if survivor.coolgui_channel_timer > 0.0 or survivor.coolgui_teleport_pending:
                    continue
                if bot is None:
                    if self.item_inventory.get(item.kind, 0) >= 1:
                        continue
                    self.items.remove(item)
                    self.item_inventory[item.kind] = self.item_inventory.get(item.kind, 0) + 1
                    self.score += 15.0
                    self.item_feedback = f"Picked up {item.kind}"
                    self.item_feedback_timer = 1.5
                    break
                if bot is not None:
                    max_hp = getattr(survivor, "max_hp_override", settings.PLAYER_MAX_HP)
                    useful = (
                        item.kind == "medkit" and survivor.hp < max_hp
                        or item.kind == "cola" and (
                            survivor.stamina < settings.PLAYER_MAX_STAMINA or survivor.exhausted
                        )
                    )
                    if not useful:
                        continue
                self.items.remove(item)
                if item.kind == "medkit":
                    max_hp = getattr(survivor, "max_hp_override", settings.PLAYER_MAX_HP)
                    survivor.hp = min(float(max_hp), survivor.hp + settings.MEDKIT_HEAL)
                elif item.kind == "cola":
                    if bot is None:
                        self.cola_timer = settings.COLA_BOOST_TIME
                    else:
                        survivor.boost_timer = max(survivor.boost_timer, settings.COLA_BOOST_TIME)
                    survivor.stamina = min(float(settings.PLAYER_MAX_STAMINA), survivor.stamina + settings.COLA_STAMINA_GAIN)
                    survivor.exhausted = False
                break

    def _active_elliot_count(self) -> int:
        count = int(
            not self.player_is_killer
            and self.player.hp > 0.0
            and self.player.character_id == "elliot"
        )
        return count + sum(
            not bot.dead
            and bot.player.hp > 0.0
            and bot.player.character_id == "elliot"
            for bot in self.bots
        )

    def _throw_elliot_pizza(self, owner: Player) -> None:
        direction_length = math.hypot(owner.aim_dx, owner.aim_dy) or 1.0
        dx, dy = owner.aim_dx / direction_length, owner.aim_dy / direction_length
        size = settings.ELLIOT_PIZZA_SIZE
        for distance in (
            settings.ELLIOT_PIZZA_THROW_DISTANCE,
            settings.ELLIOT_PIZZA_THROW_DISTANCE / 2.0,
            0.0,
        ):
            rect = pygame.Rect(0, 0, size, size)
            rect.center = (
                round(owner.rect.centerx + dx * distance),
                round(owner.rect.centery + dy * distance),
            )
            if (
                0 <= rect.left
                and rect.right <= settings.WORLD_WIDTH
                and 0 <= rect.top
                and rect.bottom <= settings.WORLD_HEIGHT
                and rect.collidelist(self.base_walls + self.spikes) == -1
            ):
                extra_elliots = max(0, self._active_elliot_count() - 1)
                healing_multiplier = max(
                    settings.ELLIOT_PIZZA_MIN_HEAL_MULT,
                    1.0 - settings.ELLIOT_PIZZA_HEAL_REDUCTION_PER_EXTRA * extra_elliots,
                )
                self.elliot_pizzas.append(ElliotPizza(
                    owner,
                    rect,
                    settings.ELLIOT_PIZZA_LIFETIME,
                    settings.ELLIOT_PIZZA_HIGHLIGHT_DURATION,
                    healing_multiplier,
                ))
                return

        owner.ability1_cd = 0.0
        if owner is self.player:
            self.skillcheck_status = "NO ROOM TO THROW PIZZA"
            self.skillcheck_status_timer = 2.0

    def _award_elliot_rush_charge(self, owner: Player, target: Player) -> None:
        if (
            owner.character_id == "elliot"
            and owner.hp > 0.0
            and target is not owner
            and target.character_id != "elliot"
        ):
            owner.elliot_rush_charges = min(
                settings.ELLIOT_RUSH_HOUR_MAX_CHARGES,
                owner.elliot_rush_charges + 1,
            )

    def _update_elliot_abilities(self, dt: float) -> None:
        players = [self.player, *(bot.player for bot in self.bots if not bot.dead)]
        for owner in players:
            if (
                owner.character_id != "elliot"
                or owner.hp <= 0.0
                or owner is self.player and self.player_is_killer
            ):
                owner.elliot_pizza_throw_pending = False
                owner.elliot_rush_pending = False
                continue
            if owner.elliot_pizza_throw_pending:
                owner.elliot_pizza_throw_pending = False
                self._throw_elliot_pizza(owner)
            if owner.elliot_rush_pending:
                owner.elliot_rush_pending = False
                if owner.ability2_cd > 0.0:
                    continue
                distance = math.hypot(
                    owner.rect.centerx - self.enemy.rect.centerx,
                    owner.rect.centery - self.enemy.rect.centery,
                )
                near_killer = distance <= settings.ELLIOT_RUSH_HOUR_RANGE
                charges = min(
                    settings.ELLIOT_RUSH_HOUR_MAX_CHARGES,
                    max(0, owner.elliot_rush_charges),
                )
                if near_killer and charges > 0:
                    owner.elliot_rush_stacks = charges
                    owner.elliot_rush_charges = 0
                    owner.elliot_rush_exhausted_pending = charges >= 2
                else:
                    owner.elliot_rush_stacks = 1
                    owner.elliot_rush_exhausted_pending = False
                owner.elliot_rush_timer = settings.ELLIOT_RUSH_HOUR_DURATION
                owner.ability2_cd = settings.ELLIOT_RUSH_HOUR_COOLDOWN

        for healing in self.elliot_pizza_healing[:]:
            target = healing.target
            if (
                target.hp <= 0.0
                or target.large_hp_damage_events > healing.large_hp_damage_events
            ):
                self.elliot_pizza_healing.remove(healing)
                continue
            elapsed = min(dt, healing.timer)
            if elapsed <= 0.0:
                self.elliot_pizza_healing.remove(healing)
                continue
            due_heal = min(
                healing.remaining_heal,
                healing.remaining_heal * elapsed / max(0.001, healing.timer),
            )
            max_hp = float(getattr(target, "max_hp_override", settings.PLAYER_MAX_HP))
            actual_heal = min(max(0.0, max_hp - target.hp), due_heal)
            target.hp += actual_heal
            healing.remaining_heal -= due_heal
            healing.timer = max(0.0, healing.timer - elapsed)
            if actual_heal > 0.0 and not healing.rush_charge_awarded:
                self._award_elliot_rush_charge(healing.owner, target)
                healing.rush_charge_awarded = True
            if healing.timer <= 0.0 or healing.remaining_heal <= 0.001:
                self.elliot_pizza_healing.remove(healing)

        for pizza in self.elliot_pizzas[:]:
            pizza.timer = max(0.0, pizza.timer - dt)
            pizza.highlight_timer = max(0.0, pizza.highlight_timer - dt)
            if pizza.timer <= 0.0:
                self.elliot_pizzas.remove(pizza)
                continue
            for target in self._living_survivors():
                if target.character_id == "elliot" or not target.rect.colliderect(pizza.rect):
                    continue
                max_hp = float(getattr(target, "max_hp_override", settings.PLAYER_MAX_HP))
                instant_heal = (
                    settings.ELLIOT_PIZZA_INSTANT_HEAL * pizza.healing_multiplier
                )
                actual_heal = min(max(0.0, max_hp - target.hp), instant_heal)
                target.hp += actual_heal
                charge_awarded = actual_heal > 0.0
                if charge_awarded:
                    self._award_elliot_rush_charge(pizza.owner, target)
                healing = (
                    settings.ELLIOT_PIZZA_REGEN_HEAL
                    + min(self.repaired, 5) * 2.0
                ) * pizza.healing_multiplier
                if healing > 0.0:
                    self.elliot_pizza_healing.append(ElliotPizzaHealing(
                        pizza.owner,
                        target,
                        healing,
                        settings.ELLIOT_PIZZA_REGEN_DURATION,
                        target.large_hp_damage_events,
                        charge_awarded,
                    ))
                self.elliot_pizzas.remove(pizza)
                break

    def _apply_killer_speed(self) -> None:
        # Speed comes from traps, spike hits, or chasing a distant survivor through a clone.
        self.enemy.spike_boosted = self.boost_timer > 0.0
        if self.enemy.character_id == "c00lkidd" and self.enemy.c00lkidd_dash_timer > 0.0:
            self.enemy.speed = settings.C00LKIDD_OVERRIDE_SPEED / 60.0
            return
        if self.enemy.raging_pace_timer > 0.0:
            self.enemy.speed = settings.SLASHER_RAGE_SPEED
            return
        speed_mult = settings.SPEED_I_MULT if self.boost_timer > 0.0 else 1.0
        if self.enemy.character_id == "1x1" and self.enemy.onebyone_speed_timer > 0.0:
            speed_mult *= settings.ONEBYONE_EYE_SPEED_MULT
        if self.enemy.ability2_timer > 0.0:
            speed_mult *= 1.35
        if self.clone_fallback_speed:
            speed_mult *= settings.N7_CLONE_FALLBACK_SPEED_MULT
        self.enemy.speed = self.base_killer_speed * speed_mult

    def _pick_patrol_generator(self) -> GeneratorNode | None:
        pending = [g for g in self.generators if not g.done and g is not self.patrol_gen]
        if not pending:
            pending = [g for g in self.generators if not g.done]
        return random.choice(pending) if pending else None

    def _update_killer_target(self, dt: float, dist_to_player: float) -> None:
        """Killer sees nearby survivors, hears repairs, and searches their last known location."""
        if self.error_timer > 0.0:
            self.error_timer = max(0.0, self.error_timer - dt)
        else:
            self.error_cd -= dt
            nearby_target_exists = any(
                self._killer_can_detect(survivor)
                and self._killer_target_in_sight(survivor)
                for survivor in self._killer_targets()
            )
            if (
                self.error_cd <= 0.0
                and self.enemy.helpless_timer <= 0.0
                and (self.enemy.character_id != "johndoe" or not nearby_target_exists)
            ):
                self.error_timer = settings.KILLER_ERROR_DURATION
                self.error_cd = settings.KILLER_ERROR_COOLDOWN
        if self.enemy.character_id == "johndoe" and self.error_timer > 0.0:
            for survivor in self._living_survivors():
                survivor.aura_revealed_timer = max(
                    survivor.aura_revealed_timer,
                    self.error_timer,
                )

        survivors = self._living_survivors()
        if not survivors:
            self.enemy.chasing = False
            self.killer_focus = None
            self._killer_focus_snapshot = None
            self._killer_focus_velocity = (0.0, 0.0)
            self.lms_locked_target = None
            self.killer_last_seen = None
            self.chase_memory = 0.0
            self.killer_target = self.enemy.rect
            return
        if self.lms_active:
            if self.lms_locked_target not in survivors:
                self.lms_locked_target = None
            else:
                self.killer_focus = self.lms_locked_target
                self.killer_last_seen = self.lms_locked_target.rect.copy()
                self.chase_memory = settings.KILLER_MEMORY_TIME
                self.enemy.chasing = True
                self.killer_target = self._predicted_killer_target(
                    self.lms_locked_target,
                    dt,
                )
                return
        if self.killer_focus is not None and not self._killer_can_detect(self.killer_focus):
            self.killer_focus = None

        targets = self._killer_targets()
        visible = [
            survivor for survivor in targets
            if self._killer_can_detect(survivor)
            and self._killer_target_in_sight(survivor)
        ]
        if self.lms_active:
            visible_survivors = [survivor for survivor in visible if survivor in survivors]
            if visible_survivors:
                visible = visible_survivors
        if visible:
            self.killer_focus = min(
                visible,
                key=lambda survivor: (
                    0 if survivor.character_id == "noob" and survivor.noob_slateskin_timer > 0.0 else 1,
                    math.hypot(
                        survivor.rect.centerx - self.enemy.rect.centerx,
                        survivor.rect.centery - self.enemy.rect.centery,
                    ),
                ),
            )
            if self.lms_active and self.killer_focus in survivors:
                self.lms_locked_target = self.killer_focus
            self.killer_last_seen = self._chase_target().copy()
            self.chase_memory = settings.KILLER_MEMORY_TIME
        else:
            self._killer_focus_snapshot = None
            self._killer_focus_velocity = (0.0, 0.0)
            repairers = []
            if self.repairing is not None and self.player in survivors and not self.player.invisible:
                repairers.append(self.player)
            repairers.extend(
                bot.player for bot in self.bots
                if bot.player in survivors and bot.repair_target is not None
                and not bot.player.invisible
                and math.hypot(
                    bot.player.rect.centerx - self.enemy.rect.centerx,
                    bot.player.rect.centery - self.enemy.rect.centery,
                ) <= settings.KILLER_HEARING_RADIUS
            )
            audible = [
                survivor for survivor in repairers
                if math.hypot(
                    survivor.rect.centerx - self.enemy.rect.centerx,
                    survivor.rect.centery - self.enemy.rect.centery,
                ) <= settings.KILLER_HEARING_RADIUS
            ]
            if audible:
                self.killer_focus = min(
                    audible,
                    key=lambda survivor: math.hypot(
                        survivor.rect.centerx - self.enemy.rect.centerx,
                        survivor.rect.centery - self.enemy.rect.centery,
                    ),
                )
                self.killer_last_seen = self._chase_target().copy()
                self.chase_memory = settings.KILLER_MEMORY_TIME
            elif self.error_timer > 0.0 and any(
                self._killer_can_detect(survivor) for survivor in survivors
            ):
                self.killer_focus = min(
                    [survivor for survivor in survivors if self._killer_can_detect(survivor)],
                    key=lambda survivor: math.hypot(
                        survivor.rect.centerx - self.enemy.rect.centerx,
                        survivor.rect.centery - self.enemy.rect.centery,
                    ),
                )
                self.killer_last_seen = self._chase_target().copy()
                self.chase_memory = settings.KILLER_MEMORY_TIME
            else:
                self.chase_memory = max(0.0, self.chase_memory - dt)

        focused_clone = next(
            (clone for clone in self.clones if clone.player is self.killer_focus),
            None,
        )
        self.clone_fallback_speed = focused_clone is not None and math.hypot(
            focused_clone.player.rect.centerx - self.enemy.rect.centerx,
            focused_clone.player.rect.centery - self.enemy.rect.centery,
        ) <= settings.N7_CLONE_FALLBACK_RADIUS and not any(
            math.hypot(
                survivor.rect.centerx - self.enemy.rect.centerx,
                survivor.rect.centery - self.enemy.rect.centery,
            ) <= settings.N7_CLONE_FALLBACK_RADIUS
            for survivor in survivors
        )
        if self.chase_memory > 0.0 and self.killer_last_seen is not None:
            self.enemy.chasing = True
            if self.killer_focus in visible:
                self.killer_target = self._predicted_killer_target(
                    self.killer_focus,
                    dt,
                )
            else:
                self.killer_target = self.killer_last_seen.copy()
            return

        gen = self.patrol_gen
        if gen is None or gen.done:
            self.patrol_gen = gen = self._pick_patrol_generator()
        if gen is None:
            self.enemy.chasing = False
            self.killer_target = self.enemy.rect
            return
        if math.hypot(self.enemy.rect.centerx - gen.rect.centerx, self.enemy.rect.centery - gen.rect.centery) < 70.0:
            self.patrol_gen = gen = self._pick_patrol_generator() or gen
        self.enemy.chasing = False
        self.killer_target = gen.rect

    def _update_john_doe(self, dt: float) -> None:
        ex, ey = float(self.enemy.rect.centerx), float(self.enemy.rect.centery)
        survivors = self._living_survivors()
        if not survivors:
            self.music.stop()
            self.ambient_music.stop()
            return
        detectable = [
            survivor for survivor in self._killer_targets()
            if self._killer_can_detect(survivor)
        ]
        target = min(
            detectable,
            key=lambda survivor: math.hypot(
                survivor.rect.centerx - ex,
                survivor.rect.centery - ey,
            ),
        ) if detectable else None
        dist_to_player = (
            math.hypot(target.rect.centerx - ex, target.rect.centery - ey)
            if target is not None else float("inf")
        )
        nearby_targets = [
            survivor for survivor in self._killer_targets()
            if self._killer_can_detect(survivor)
            and math.hypot(
                survivor.rect.centerx - ex,
                survivor.rect.centery - ey,
            ) <= settings.KILLER_SIGHT_RADIUS
            and self.enemy._has_clear_line(survivor.rect, self.base_walls)
        ]
        nearby_target = min(
            nearby_targets,
            key=lambda survivor: math.hypot(
                survivor.rect.centerx - ex,
                survivor.rect.centery - ey,
            ),
            default=None,
        )
        ability_distance = (
            math.hypot(
                nearby_target.rect.centerx - ex,
                nearby_target.rect.centery - ey,
            )
            if nearby_target is not None else float("inf")
        )
        human_distance = (
            math.hypot(self.player.rect.centerx - ex, self.player.rect.centery - ey)
            if self.player.hp > 0.0 and self._killer_can_detect(self.player) else float("inf")
        )
        survivor_id = survivors[0].character_id if len(survivors) == 1 else None
        self.music.update(
            self.enemy.character_id,
            human_distance,
            self.lms_active,
            survivor_id,
        )
        if self.lms_active and survivor_id is not None:
            track = lms_track_for(self.enemy.character_id, survivor_id)
            if track != self._lms_timer_track:
                self._lms_timer_track = track
                self.time_left = lms_duration_for(self.enemy.character_id, survivor_id)
        self.ambient_music.update(
            settings.MAP_ROSTER[self.map_index]["id"],
            self.lms_active or human_distance <= settings.TERROR_RADIUS,
        )

        if self.enemy.character_id != "johndoe":
            self.terror_level = max(0.0, min(1.0, 1.0 - dist_to_player / settings.TERROR_RADIUS))
            self.in_chase = dist_to_player <= settings.CHASE_RADIUS
            self.boost_timer = max(0.0, self.boost_timer - dt)
            self._update_slasher_abilities(nearby_target, ability_distance)
            self._update_onebyone_abilities(nearby_target, ability_distance, dt)
            self._update_c00lkidd_abilities(nearby_target, ability_distance, dt)
            self._apply_killer_speed()
            self._update_killer_target(dt, dist_to_player)
            if (
                self.enemy.character_id == "c00lkidd"
                and nearby_target is None
                and self.enemy.c00lkidd_override_charge <= 0.0
                and self.enemy.c00lkidd_override_windup <= 0.0
                and self.enemy.c00lkidd_dash_timer <= 0.0
                and self.pizza_delivery_bots
            ):
                minion = min(
                    self.pizza_delivery_bots,
                    key=lambda bot: math.hypot(
                        bot.rect.centerx - self.enemy.rect.centerx,
                        bot.rect.centery - self.enemy.rect.centery,
                    ),
                )
                self.killer_focus = None
                self.enemy.chasing = False
                self.killer_target = minion.rect
            if (
                self.enemy.character_id == "c00lkidd"
                and (
                    self.enemy.c00lkidd_override_charge > 0.0
                    or self.enemy.c00lkidd_override_windup > 0.0
                )
            ):
                self.killer_target = self.enemy.rect
            return

        self.terror_level = max(0.0, min(1.0, 1.0 - dist_to_player / settings.TERROR_RADIUS))
        self.in_chase = dist_to_player <= settings.CHASE_RADIUS

        if ((ex - self.last_trail_pos[0]) ** 2 + (ey - self.last_trail_pos[1]) ** 2) ** 0.5 >= settings.KILLER_TRAIL_SPAWN_DIST:
            self.trail.append(TrailNode(ex, ey, settings.KILLER_TRAIL_LIFETIME))
            self.last_trail_pos = (ex, ey)
        for node in self.trail:
            node.ttl -= dt
        self.trail = [n for n in self.trail if n.ttl > 0.0]

        # Digital Footprint: ловушки ставятся у незавершённых генераторов и не кучкуются
        self.trap_cd = max(0.0, self.trap_cd - dt)
        if (
            not self.player_is_killer
            and nearby_target is not None
            and self.trap_cd <= 0.0
            and len(self.traps) < self.trap_max
            and self.enemy.helpless_timer <= 0.0
            and self.enemy.stun_timer <= 0.0
        ):
            near_gen = any(
                not g.done and math.hypot(ex - g.rect.centerx, ey - g.rect.centery) <= settings.KILLER_TRAP_GEN_DIST
                for g in self.generators
            )
            spaced = all(math.hypot(ex - t.x, ey - t.y) >= settings.KILLER_TRAP_MIN_SPACING for t in self.traps)
            trap_rect = pygame.Rect(int(ex) - 18, int(ey) - 18, 36, 36)
            if near_gen and spaced and trap_rect.collidelist(self.base_walls) == -1:
                self.traps.append(CorruptTrap(ex, ey, settings.KILLER_TRAP_RADIUS))
                self.trap_cd = settings.KILLER_TRAP_COOLDOWN

        if self.spike_timer > 0.0:
            self.spike_timer = max(0.0, self.spike_timer - dt)
            if self.spike_timer == 0.0:
                self.spikes.clear()
        else:
            self.spike_cd = max(0.0, self.spike_cd - dt)
            if (
                not self.player_is_killer
                and self.spike_cd <= 0.0
                and nearby_target is not None
                and dist_to_player < 260.0
                and self.enemy.helpless_timer <= 0.0
                and self.enemy.stun_timer <= 0.0
            ):
                self._spawn_spike_wall(target)

        for trap in self.traps[:]:
            for survivor in survivors:
                if math.hypot(
                    survivor.rect.centerx - trap.x,
                    survivor.rect.centery - trap.y,
                ) > trap.radius + 14.0:
                    continue
                self.traps.remove(trap)
                if survivor is self.player:
                    self.corrupt_timer = max(self.corrupt_timer, 4.0)
                    self.corrupt_slow_timer = max(
                        self.corrupt_slow_timer,
                        settings.CORRUPT_TRAP_SLOW_TIME,
                    )
                else:
                    bot = next(bot for bot in self.bots if bot.player is survivor)
                    bot.corrupt_timer = max(bot.corrupt_timer, 4.0)
                    bot.corrupt_slow_timer = max(
                        bot.corrupt_slow_timer,
                        settings.CORRUPT_TRAP_SLOW_TIME,
                    )
                self.boost_timer = max(self.boost_timer, settings.KILLER_TRAP_SPEED_TIME)
                self.killer_focus = survivor
                self.killer_last_seen = survivor.rect.copy()
                self.chase_memory = settings.KILLER_MEMORY_TIME + 1.0
                break
            else:
                triggered = next(
                    (
                        state for state in self.clones
                        if math.hypot(
                            state.player.rect.centerx - trap.x,
                            state.player.rect.centery - trap.y,
                        ) <= trap.radius + 14.0
                    ),
                    None,
                )
                if triggered is not None:
                    self.traps.remove(trap)
                    triggered.player.corrupt_timer = max(triggered.player.corrupt_timer, 4.0)
                    triggered.player.corrupt_slow_timer = max(
                        triggered.player.corrupt_slow_timer,
                        settings.CORRUPT_TRAP_SLOW_TIME,
                    )
                    self.boost_timer = max(self.boost_timer, settings.KILLER_TRAP_SPEED_TIME)
                    self.killer_focus = triggered.player
                    self.killer_last_seen = triggered.player.rect.copy()
                    self.chase_memory = settings.KILLER_MEMORY_TIME + 1.0

        for node in self.trail:
            for survivor in survivors:
                if math.hypot(
                    survivor.rect.centerx - node.x,
                    survivor.rect.centery - node.y,
                ) > 22.0:
                    continue
                if survivor is self.player:
                    self.corrupt_timer = max(self.corrupt_timer, 2.0)
                else:
                    bot = next(bot for bot in self.bots if bot.player is survivor)
                    bot.corrupt_timer = max(bot.corrupt_timer, 2.0)
            for state in self.clones:
                clone = state.player
                if math.hypot(clone.rect.centerx - node.x, clone.rect.centery - node.y) <= 22.0:
                    clone.corrupt_timer = max(clone.corrupt_timer, 2.0)

        # Corrupt Energy: шипы наносят урон при касании
        self.spike_hit_cd = max(0.0, self.spike_hit_cd - dt)
        if self.spikes and self.spike_hit_cd <= 0.0:
            hit_survivors = [
                survivor for survivor in survivors
                if survivor.rect.inflate(6, 6).collidelist(self.spikes) != -1
            ]
            hit_clones = [
                state for state in self.clones
                if state.player.rect.inflate(6, 6).collidelist(self.spikes) != -1
            ]
            for survivor in hit_survivors:
                survivor.take_special_damage(settings.KILLER_SPIKE_DAMAGE)
            for state in hit_clones:
                state.player.take_special_damage(settings.KILLER_SPIKE_DAMAGE)
                if state.player.hp <= 0.0:
                    state.timer = 0.0
            if hit_survivors or hit_clones:
                self.spike_hit_cd = settings.KILLER_SPIKE_HIT_COOLDOWN
                self.boost_timer = max(self.boost_timer, settings.KILLER_SPIKE_HIT_SPEED_TIME)

        self.boost_timer = max(0.0, self.boost_timer - dt)
        self._apply_killer_speed()
        self._update_killer_target(dt, dist_to_player)

        if self.corrupt_slow_timer > 0.0:
            self.corrupt_slow_timer = max(0.0, self.corrupt_slow_timer - dt)

        if self.corrupt_timer > 0.0:
            self.corrupt_timer = max(0.0, self.corrupt_timer - dt)
            if not self.player_is_killer:
                self.player.lose_hp(settings.CORRUPT_DOT_DPS * dt)

    def _begin_skillcheck(self) -> None:
        if self.skillcheck_generator is not None:
            return
        generator = self.near_generator
        if generator is None or generator.done or self.player.hp <= 0.0:
            return
        if math.hypot(
            self.player.rect.centerx - generator.rect.centerx,
            self.player.rect.centery - generator.rect.centery,
        ) > settings.GENERATOR_RANGE:
            return
        self.player.cancel_coolgui(force=True)
        self.skillcheck_generator = generator
        self.skillcheck_connections.clear()
        self.skillcheck_selected = None
        self.skillcheck_right_order = random.sample(list(WIRE_COLORS), len(WIRE_COLORS))
        self.skillcheck_status = "Select a wire, then its matching color"
        self.skillcheck_status_timer = 0.0

    def _cancel_skillcheck(self, status: str = "Repair interrupted") -> None:
        self.skillcheck_generator = None
        self.skillcheck_connections.clear()
        self.skillcheck_selected = None
        self.skillcheck_status = status
        self.skillcheck_status_timer = 1.5

    def _skillcheck_layout(self):
        panel = pygame.Rect(250, 150, 460, 340)
        left = {
            color: (panel.left + 72, panel.top + 124 + index * 48)
            for index, color in enumerate(WIRE_COLORS)
        }
        right = {
            color: (panel.right - 72, panel.top + 124 + index * 48)
            for index, color in enumerate(self.skillcheck_right_order)
        }
        return panel, left, right

    def _handle_skillcheck_click(self, position: tuple[int, int]) -> None:
        if self.skillcheck_generator is None:
            return
        _, left, right = self._skillcheck_layout()
        for color, point in left.items():
            if color not in self.skillcheck_connections and math.dist(position, point) <= 23:
                self.skillcheck_selected = color
                self.skillcheck_status = f"Selected {color.upper()} wire"
                self.skillcheck_status_timer = 1.0
                return
        for color, point in right.items():
            if math.dist(position, point) > 23:
                continue
            selected = self.skillcheck_selected
            self.skillcheck_selected = None
            if selected is None:
                self.skillcheck_status = "Select a wire on the left first"
            elif selected != color:
                self.skillcheck_status = "Wrong color — try again"
            else:
                self.skillcheck_connections.add(color)
                self.skillcheck_status = f"Connected {len(self.skillcheck_connections)}/4"
                if len(self.skillcheck_connections) == len(WIRE_COLORS):
                    self._complete_generator_stage(self.skillcheck_generator, human=True)
                    return
            self.skillcheck_status_timer = 1.5
            return

    def _complete_generator_stage(self, generator: GeneratorNode, human: bool = False) -> None:
        if generator.done:
            if human:
                self._cancel_skillcheck("Generator already complete")
            return
        generator.progress = min(
            1.0,
            generator.progress + 1.0 / settings.GENERATOR_STAGE_COUNT,
        )
        if not self.lms_active:
            self.time_left = max(
                0.0,
                self.time_left - settings.GENERATOR_STAGE_TIME_PENALTY,
            )
        if human:
            self.skillcheck_generator = None
            self.skillcheck_connections.clear()
            self.skillcheck_selected = None
        if generator.done:
            self.repaired += 1
            if human:
                self.score_combo = min(5.0, self.score_combo + 0.5)
                self.combo_timer = 6.0
                self.score += settings.GENERATOR_SCORE * self.score_combo
            if human:
                self.skillcheck_status = "GENERATOR COMPLETE"
        elif human:
            stage = round(generator.progress * settings.GENERATOR_STAGE_COUNT)
            self.skillcheck_status = f"STAGE {stage}/4 COMPLETE — PRESS E TO CONTINUE"
        if human:
            self.skillcheck_status_timer = 2.0

    def _update_repair(self, dt: float, keys) -> None:
        self.near_generator = None
        self.repairing = self.skillcheck_generator
        best_dist = float("inf")
        if self.player.hp <= 0.0:
            if self.skillcheck_generator is not None:
                self._cancel_skillcheck()
            self.repairing = None
            return

        for gen in self.generators:
            if gen.done:
                continue
            dx = self.player.rect.centerx - gen.rect.centerx
            dy = self.player.rect.centery - gen.rect.centery
            d = (dx * dx + dy * dy) ** 0.5
            if d <= settings.GENERATOR_RANGE and d < best_dist:
                best_dist = d
                self.near_generator = gen

        if self.skillcheck_generator is not None:
            distance = math.hypot(
                self.player.rect.centerx - self.skillcheck_generator.rect.centerx,
                self.player.rect.centery - self.skillcheck_generator.rect.centery,
            )
            if distance > settings.GENERATOR_RANGE or self.player.invuln_timer > 0.0:
                self._cancel_skillcheck()
            else:
                self.repairing = self.skillcheck_generator

    def _bot_navigation_point(
        self,
        bot: BotSurvivor,
        target_x: int,
        target_y: int,
        dt: float,
        walls: list[pygame.Rect],
    ) -> tuple[float, float]:
        cell = settings.NAV_CELL_SIZE
        goal = (target_x // cell, target_y // cell)
        bot.navigation_repath_timer -= dt
        if bot.navigation_goal != goal or bot.navigation_repath_timer <= 0.0:
            start = (
                bot.player.rect.centerx // cell,
                bot.player.rect.centery // cell,
            )
            bot.navigation_goal = goal
            bot.navigation_path = self.enemy._find_path(start, goal, walls)
            if not bot.navigation_path and self.nav_landmarks:
                routed_path = None
                routed_length = float("inf")
                nearest_landmark_path = None
                nearest_landmark_score = float("inf")
                for landmark in self.nav_landmarks:
                    landmark_cell = (landmark[0] // cell, landmark[1] // cell)
                    route_to_landmark = self.enemy._find_path(
                        start,
                        landmark_cell,
                        walls,
                    )
                    if not route_to_landmark:
                        continue
                    route_from_landmark = self.enemy._find_path(
                        landmark_cell,
                        goal,
                        walls,
                    )
                    if route_from_landmark:
                        complete_route = route_to_landmark + route_from_landmark
                        if len(complete_route) < routed_length:
                            routed_path = complete_route
                            routed_length = len(complete_route)
                    else:
                        distance_to_goal = math.hypot(
                            landmark[0] - target_x,
                            landmark[1] - target_y,
                        )
                        score = distance_to_goal + len(route_to_landmark) * cell * 0.1
                        if score < nearest_landmark_score:
                            nearest_landmark_path = route_to_landmark
                            nearest_landmark_score = score
                bot.navigation_path = routed_path or nearest_landmark_path or []
            bot.navigation_end = None
            if bot.navigation_path:
                end_x, end_y = bot.navigation_path[-1]
                bot.navigation_end = (
                    end_x * cell + cell // 2,
                    end_y * cell + cell // 2,
                )
            bot.navigation_repath_timer = 0.35

        while bot.navigation_path:
            next_x, next_y = bot.navigation_path[0]
            point = (next_x * cell + cell // 2, next_y * cell + cell // 2)
            if math.hypot(
                bot.player.rect.centerx - point[0],
                bot.player.rect.centery - point[1],
            ) >= 8.0:
                return point
            bot.navigation_path.pop(0)

        if bot.navigation_end is not None:
            return bot.navigation_end
        return float(bot.player.rect.centerx), float(bot.player.rect.centery)

    def _bot_evasion_goal(
        self,
        bot: BotSurvivor,
        walls: list[pygame.Rect],
    ) -> tuple[int, int] | None:
        player = bot.player
        killer_rect = self.enemy.rect
        ex, ey = killer_rect.center
        px, py = player.rect.center
        away_angle = math.atan2(py - ey, px - ex)
        cell = settings.NAV_CELL_SIZE
        start = (px // cell, py // cell)
        best_goal = None
        best_score = float("-inf")
        for index in range(16):
            angle = away_angle + math.tau * index / 16.0 + random.uniform(-0.12, 0.12)
            distance = random.uniform(
                settings.BOT_ESCAPE_MIN_DISTANCE,
                settings.BOT_ESCAPE_MAX_DISTANCE,
            )
            point = (
                round(max(64, min(settings.WORLD_WIDTH - 64, px + math.cos(angle) * distance))),
                round(max(64, min(settings.WORLD_HEIGHT - 64, py + math.sin(angle) * distance))),
            )
            rect = pygame.Rect(0, 0, settings.PLAYER_SIZE, settings.PLAYER_SIZE)
            rect.center = point
            if rect.collidelist(walls) != -1:
                continue
            path = self.enemy._find_path(
                start,
                (point[0] // cell, point[1] // cell),
                walls,
            )
            if not path:
                continue
            gx, gy = path[-1]
            candidate = (gx * cell + cell // 2, gy * cell + cell // 2)
            rect.center = candidate
            distance_from_killer = math.hypot(candidate[0] - ex, candidate[1] - ey)
            has_cover = not self.enemy._has_clear_line(rect, walls)
            score = (
                distance_from_killer
                + (260.0 if has_cover else 0.0)
                - len(path) * cell * 0.2
                + random.uniform(0.0, 32.0)
            )
            if score > best_score:
                best_goal, best_score = candidate, score
        return best_goal

    def _builder_build_position(
        self,
        owner: Player,
        kind: str,
    ) -> pygame.Rect | None:
        direction_length = math.hypot(owner.aim_dx, owner.aim_dy) or 1.0
        dx, dy = owner.aim_dx / direction_length, owner.aim_dy / direction_length
        blockers = self.base_walls + self.spikes
        existing = [
            (structure.kind, structure.rect, structure.owner)
            for structure in self.builder_structures
        ]
        existing.extend(
            (construction.kind, construction.rect, construction.owner)
            for construction in self.builder_constructions
        )
        for distance in (6, 9, 12, 15, 18):
            point = self._snap((
                round(owner.rect.centerx + dx * distance * settings.STUD),
                round(owner.rect.centery + dy * distance * settings.STUD),
            ))
            candidate = pygame.Rect(0, 0, settings.BUILDER_STRUCTURE_SIZE, settings.BUILDER_STRUCTURE_SIZE)
            candidate.center = point
            if (
                candidate.left < 0
                or candidate.top < 0
                or candidate.right > settings.WORLD_WIDTH
                or candidate.bottom > settings.WORLD_HEIGHT
                or candidate.collidelist(blockers) != -1
            ):
                continue
            clear = True
            for other_kind, other_rect, other_owner in existing:
                if other_owner is owner and other_kind == kind:
                    continue
                spacing = (
                    settings.BUILDER_SENTRY_SPACING
                    if other_kind == "sentry"
                    else settings.BUILDER_DISPENSER_SPACING
                )
                if math.hypot(
                    candidate.centerx - other_rect.centerx,
                    candidate.centery - other_rect.centery,
                ) < spacing:
                    clear = False
                    break
            if clear:
                return candidate
        return None

    def _start_builder_construction(self, owner: Player, kind: str) -> bool:
        if owner.character_id != "builderman" or owner.hp <= 0.0:
            return False
        slot = 1 if kind == "sentry" else 2
        cooldown_name = f"ability{slot}_cd"
        if (
            getattr(owner, cooldown_name) > 0.0
            or any(build.owner is owner for build in self.builder_constructions)
        ):
            return False
        rect = self._builder_build_position(owner, kind)
        if rect is None:
            if owner is self.player:
                self.skillcheck_status = "NO ROOM TO BUILD HERE"
                self.skillcheck_status_timer = 2.0
            return False
        setattr(owner, cooldown_name, settings.BUILDER_ABILITY_COOLDOWN)
        self.builder_constructions.append(BuilderConstruction(
            owner,
            kind,
            rect,
            settings.BUILDER_BUILD_TIME,
            owner.damage_events,
            slot,
        ))
        if owner is self.player:
            self.skillcheck_status = f"BUILDING {kind.upper()} — DON'T TAKE DAMAGE"
            self.skillcheck_status_timer = settings.BUILDER_BUILD_TIME
        return True

    def _update_builder_structures(self, dt: float) -> None:
        for construction in self.builder_constructions[:]:
            if construction.owner.hp <= 0.0:
                self.builder_constructions.remove(construction)
                continue
            if construction.owner.damage_events != construction.damage_events:
                self.builder_constructions.remove(construction)
                if construction.owner is self.player:
                    self.skillcheck_status = "BUILD INTERRUPTED"
                    self.skillcheck_status_timer = 2.0
                continue
            construction.timer = max(0.0, construction.timer - dt)
            if construction.timer > 0.0:
                continue
            self.builder_constructions.remove(construction)
            self.builder_structures[:] = [
                structure for structure in self.builder_structures
                if not (
                    structure.owner is construction.owner
                    and structure.kind == construction.kind
                )
            ]
            health = (
                settings.BUILDER_SENTRY_HEALTH
                if construction.kind == "sentry"
                else settings.BUILDER_DISPENSER_HEALTH
            )
            self.builder_structures.append(BuilderStructure(
                construction.owner,
                construction.kind,
                construction.rect.copy(),
                health,
                health,
            ))
            if construction.owner is self.player:
                self.skillcheck_status = f"{construction.kind.upper()} BUILT"
                self.skillcheck_status_timer = 2.0

        living_owners = {id(self.player)} if self.player.hp > 0.0 else set()
        living_owners.update(
            id(bot.player) for bot in self.bots
            if not bot.dead and bot.player.hp > 0.0
        )
        self.builder_structures[:] = [
            structure for structure in self.builder_structures
            if id(structure.owner) in living_owners and structure.hp > 0.0
        ]
        dispensers = [
            structure for structure in self.builder_structures
            if structure.kind == "dispenser"
        ]
        survivors = self._living_survivors()
        for structure in self.builder_structures:
            if structure.kind == "dispenser":
                rate = max(
                    0.3,
                    1.0 - settings.BUILDER_DISPENSER_STACK_REDUCTION * (len(dispensers) - 1),
                ) * settings.BUILDER_DISPENSER_HEAL_RATE
                for survivor in survivors:
                    if math.hypot(
                        survivor.rect.centerx - structure.rect.centerx,
                        survivor.rect.centery - structure.rect.centery,
                    ) <= settings.BUILDER_DISPENSER_RANGE:
                        max_hp = float(getattr(survivor, "max_hp_override", settings.PLAYER_MAX_HP))
                        survivor.hp = min(max_hp, survivor.hp + rate * dt)
                continue

            structure.fire_timer = max(0.0, structure.fire_timer - dt)
            dx = self.enemy.rect.centerx - structure.rect.centerx
            dy = self.enemy.rect.centery - structure.rect.centery
            distance = math.hypot(dx, dy)
            if distance <= 0.0:
                continue
            structure.direction = (dx / distance, dy / distance)
            if (
                distance > settings.BUILDER_SENTRY_RANGE
                or structure.fire_timer > 0.0
                or any(
                    wall.inflate(settings.KILLER_SIZE, settings.KILLER_SIZE).clipline(
                        structure.rect.center,
                        self.enemy.rect.center,
                    )
                    for wall in self.base_walls
                )
            ):
                continue
            blocked_by_survivor = any(
                survivor.rect.inflate(6, 6).clipline(
                    structure.rect.center,
                    self.enemy.rect.center,
                )
                for survivor in survivors
            )
            if blocked_by_survivor:
                continue
            self.enemy.stamina = max(
                0.0,
                self.enemy.stamina - settings.BUILDER_SENTRY_STAMINA_DAMAGE,
            )
            self.enemy.slow_timer = max(
                self.enemy.slow_timer,
                settings.BUILDER_SENTRY_SLOW_TIME,
            )
            structure.fire_timer = settings.BUILDER_SENTRY_FIRE_COOLDOWN

    def _draw_builder_structures(self, cam_x: int, cam_y: int) -> None:
        for structure in self.builder_structures:
            rect = structure.rect.move(-cam_x, -cam_y)
            if structure.kind == "sentry":
                platform = pygame.Rect(rect.x - 4, rect.bottom - 8, rect.width + 8, 10)
                pygame.draw.rect(self.view_surface, (52, 62, 70), platform, border_radius=3)
                pygame.draw.rect(self.view_surface, (188, 208, 218), platform, 2, border_radius=3)
                pygame.draw.rect(self.view_surface, (78, 112, 132), rect, border_radius=5)
                pygame.draw.rect(self.view_surface, (214, 230, 238), rect, 2, border_radius=5)
                center = rect.center
                dx, dy = structure.direction
                pygame.draw.circle(self.view_surface, (44, 58, 68), center, 9)
                pygame.draw.line(
                    self.view_surface,
                    (236, 184, 70),
                    center,
                    (round(center[0] + dx * 19), round(center[1] + dy * 19)),
                    7,
                )
            else:
                pygame.draw.rect(self.view_surface, (52, 100, 72), rect, border_radius=5)
                pygame.draw.rect(self.view_surface, (156, 232, 168), rect, 2, border_radius=5)
                pygame.draw.rect(
                    self.view_surface,
                    (235, 250, 234),
                    (rect.centerx - 3, rect.centery - 10, 6, 20),
                )
                pygame.draw.rect(
                    self.view_surface,
                    (235, 250, 234),
                    (rect.centerx - 10, rect.centery - 3, 20, 6),
                )
            bar = pygame.Rect(rect.x, rect.top - 7, rect.width, 4)
            pygame.draw.rect(self.view_surface, (32, 38, 42), bar)
            pygame.draw.rect(
                self.view_surface,
                (108, 230, 120) if structure.kind == "dispenser" else (110, 202, 232),
                (bar.x, bar.y, round(bar.width * structure.hp / structure.max_hp), bar.height),
            )

        for construction in self.builder_constructions:
            rect = construction.rect.move(-cam_x, -cam_y)
            color = (100, 188, 120) if construction.kind == "dispenser" else (114, 166, 192)
            pygame.draw.rect(self.view_surface, (42, 52, 58), rect)
            pygame.draw.rect(self.view_surface, color, rect, 2)
            bar = pygame.Rect(rect.x, rect.top - 7, rect.width, 4)
            pygame.draw.rect(self.view_surface, (32, 38, 42), bar)
            progress = 1.0 - construction.timer / settings.BUILDER_BUILD_TIME
            pygame.draw.rect(self.view_surface, color, (bar.x, bar.y, round(bar.width * progress), bar.height))

    def _recover_bot_position(
        self,
        bot: BotSurvivor,
        walls: list[pygame.Rect],
        force: bool = False,
    ) -> bool:
        player = bot.player
        if player.rect.collidelist(walls) == -1 and not force:
            return False
        cell = settings.NAV_CELL_SIZE
        origin = (player.rect.centerx // cell, player.rect.centery // cell)
        for radius in range(1, settings.BOT_RECOVERY_RADIUS + 1):
            best_center = None
            best_distance = float("inf")
            for gy in range(origin[1] - radius, origin[1] + radius + 1):
                for gx in range(origin[0] - radius, origin[0] + radius + 1):
                    if max(abs(gx - origin[0]), abs(gy - origin[1])) != radius:
                        continue
                    if self.nav_main and (gx, gy) not in self.nav_main:
                        continue
                    center = (gx * cell + cell // 2, gy * cell + cell // 2)
                    candidate = pygame.Rect(0, 0, *player.rect.size)
                    candidate.center = center
                    if (
                        0 <= candidate.left
                        and candidate.right <= settings.WORLD_WIDTH
                        and 0 <= candidate.top
                        and candidate.bottom <= settings.WORLD_HEIGHT
                        and candidate.collidelist(walls) == -1
                    ):
                        distance = (
                            (gx - origin[0]) ** 2 + (gy - origin[1]) ** 2
                        )
                        if distance < best_distance:
                            best_center = center
                            best_distance = distance
            if best_center is not None:
                player.set_center(*best_center)
                bot.navigation_path.clear()
                bot.navigation_goal = None
                bot.navigation_end = None
                bot.navigation_repath_timer = 0.0
                bot.navigation_stuck_timer = 0.0
                return True
        return False

    def _cancel_bot_tasks(self, bot: BotSurvivor) -> None:
        bot.repair_target = None
        bot.repair_stage_timer = 0.0
        bot.known_generators.clear()
        bot.scout_goal = None
        bot.protecting_target = None
        bot.navigation_path.clear()
        bot.navigation_goal = None
        bot.navigation_end = None
        bot.navigation_repath_timer = 0.0
        bot.player.cancel_coolgui(force=True)
        self.builder_constructions[:] = [
            construction
            for construction in self.builder_constructions
            if construction.owner is not bot.player
        ]
        bot.lms_tasks_cancelled = True

    def _update_bots(self, dt: float, walls: list[pygame.Rect] | None = None) -> None:
        walls = self.base_walls + self.spikes if walls is None else walls
        living = [bot for bot in self.bots if not bot.dead and bot.player.hp > 0.0]
        living_survivors = self._living_survivors()
        killer_rect = self.enemy.rect
        threatened = None
        if not self.player_is_killer and self.enemy.chasing and self.chase_memory > 0.0:
            focus = self.killer_focus
            if (
                focus is not None
                and focus.hp > 0.0
                and math.hypot(
                    focus.rect.centerx - killer_rect.centerx,
                    focus.rect.centery - killer_rect.centery,
                ) <= settings.BOT_ASSIST_TRIGGER_RADIUS
            ):
                threatened = focus
        helpers = [
            bot for bot in living
            if (
                bot.protective
                or bot.character_id in settings.BOT_DEFENDER_CHARACTER_IDS
            )
            and bot.player is not threatened
            and threatened is not None
            and bot.player.hp
            > getattr(bot.player, "max_hp_override", settings.PLAYER_MAX_HP)
            * settings.BOT_PROTECT_RETREAT_HP_RATIO
            and math.hypot(
                bot.player.rect.centerx - threatened.rect.centerx,
                bot.player.rect.centery - threatened.rect.centery,
            ) <= settings.BOT_ASSIST_RANGE
        ]
        helper = min(
            helpers,
            key=lambda bot: math.hypot(
                bot.player.rect.centerx - threatened.rect.centerx,
                bot.player.rect.centery - threatened.rect.centery,
            ),
            default=None,
        )

        for bot in self.bots:
            p = bot.player
            if bot.dead:
                continue
            bot.invuln_timer = max(0.0, bot.invuln_timer - dt)
            bot.corrupt_slow_timer = max(0.0, bot.corrupt_slow_timer - dt)
            if bot.corrupt_timer > 0.0:
                bot.corrupt_timer = max(0.0, bot.corrupt_timer - dt)
                p.lose_hp(settings.CORRUPT_DOT_DPS * dt)
            if p.hp <= 0.0:
                bot.dead = True
                continue

            ex, ey = killer_rect.center
            px, py = p.rect.center
            distance = math.hypot(px - ex, py - ey)
            bot.flee_rethink_timer = max(0.0, bot.flee_rethink_timer - dt)
            max_hp = float(getattr(p, "max_hp_override", settings.PLAYER_MAX_HP))
            in_sight = (
                distance <= settings.KILLER_SIGHT_RADIUS
                if self.player_is_killer
                else self._killer_can_detect(p) and self._killer_target_in_sight(p)
            )
            threat_close = distance <= settings.BOT_EVADE_RADIUS and (
                in_sight
                or not self.player_is_killer and self.enemy.chasing
                or self.player_is_killer
            )
            if self.lms_active:
                if not bot.lms_tasks_cancelled:
                    self._cancel_bot_tasks(bot)
            else:
                for index, generator in enumerate(self.generators):
                    if generator.done or index in bot.known_generators:
                        continue
                    generator_distance = math.hypot(
                        p.rect.centerx - generator.rect.centerx,
                        p.rect.centery - generator.rect.centery,
                    )
                    if (
                        generator_distance <= settings.BOT_GENERATOR_SIGHT_RADIUS
                        and not any(
                            wall.inflate(settings.PLAYER_SIZE, settings.PLAYER_SIZE).clipline(
                                p.rect.center, generator.rect.center
                            )
                            for wall in self.base_walls
                        )
                    ):
                        bot.known_generators.add(index)

            if (
                bot.protecting_target is not None
                and p.hp <= max_hp * settings.BOT_PROTECT_RETREAT_HP_RATIO
            ):
                bot.protecting_target = None
                bot.retreating = True
            if bot.protecting_target is not None:
                protected = bot.protecting_target
                protected_max_hp = float(getattr(
                    protected, "max_hp_override", settings.PLAYER_MAX_HP
                ))
                protected_distance = math.hypot(
                    protected.rect.centerx - killer_rect.centerx,
                    protected.rect.centery - killer_rect.centery,
                )
                if (
                    protected not in living_survivors
                    or protected is p
                    or protected.hp > protected_max_hp * settings.BOT_PROTECT_LOW_HP_RATIO
                    or protected_distance > settings.BOT_PROTECT_KILLER_RANGE * 1.5
                ):
                    bot.protecting_target = None

            if (
                bot.retreating
                and p.hp >= max_hp * settings.BOT_PROTECT_RECOVER_HP_RATIO
                and distance >= settings.BOT_RETREAT_CLEAR_DISTANCE
            ):
                bot.retreating = False

            if (
                not self.lms_active
                and not self.player_is_killer
                and not bot.retreating
                and bot.character_id in settings.BOT_DEFENDER_CHARACTER_IDS
            ):
                candidates = []
                for survivor in living_survivors:
                    if survivor is p:
                        continue
                    survivor_max_hp = float(getattr(
                        survivor, "max_hp_override", settings.PLAYER_MAX_HP
                    ))
                    if survivor.hp > survivor_max_hp * settings.BOT_PROTECT_LOW_HP_RATIO:
                        continue
                    survivor_distance = math.hypot(
                        survivor.rect.centerx - killer_rect.centerx,
                        survivor.rect.centery - killer_rect.centery,
                    )
                    if (
                        survivor_distance > settings.BOT_PROTECT_KILLER_RANGE
                        and not (
                            survivor is self.killer_focus
                            and self.chase_memory > 0.0
                        )
                    ):
                        continue
                    bot_to_survivor = math.hypot(
                        survivor.rect.centerx - px,
                        survivor.rect.centery - py,
                    )
                    if bot_to_survivor <= settings.BOT_PROTECT_SURVIVOR_RANGE:
                        candidates.append((
                            survivor.hp / survivor_max_hp,
                            bot_to_survivor,
                            survivor,
                        ))
                if candidates:
                    bot.protecting_target = min(candidates, key=lambda item: item[:2])[2]

            guarding = (
                bot.protecting_target is not None
                and not bot.retreating
                and not self.lms_active
            )
            assisting = bot is helper or guarding
            if self.lms_active or bot.retreating or (threat_close and not guarding):
                if (
                    bot.flee_goal is None
                    or bot.flee_rethink_timer <= 0.0
                    or math.hypot(px - bot.flee_goal[0], py - bot.flee_goal[1]) < 48.0
                ):
                    bot.flee_goal = self._bot_evasion_goal(bot, walls)
                    bot.flee_rethink_timer = random.uniform(1.6, 2.8)
                if bot.flee_goal is None:
                    bot.flee_goal = self._snap((
                        int(max(80, min(settings.WORLD_WIDTH - 80, px + (px - ex)))),
                        int(max(80, min(settings.WORLD_HEIGHT - 80, py + (py - ey)))),
                    ))
                tx, ty = bot.flee_goal
                p.sprinting = True
            elif guarding:
                bot.flee_goal = None
                tx, ty = ex, ey
                p.sprinting = distance > 150.0
            elif bot is helper and threatened is not None:
                bot.flee_goal = None
                tx, ty = threatened.rect.center
                p.sprinting = distance > 90.0
            else:
                bot.flee_goal = None
                p.sprinting = False
                pending = [
                    (index, g) for index, g in enumerate(self.generators)
                    if not g.done and index in bot.known_generators
                ]
                if pending:
                    _, target = min(
                        pending,
                        key=lambda entry: math.hypot(
                            p.rect.centerx - entry[1].rect.centerx,
                            p.rect.centery - entry[1].rect.centery,
                        ),
                    )
                    tx, ty = target.rect.center
                    if math.hypot(px - tx, py - ty) <= settings.GENERATOR_RANGE:
                        if bot.repair_target is not target:
                            p.cancel_coolgui(force=True)
                            bot.repair_target = target
                            bot.repair_stage_timer = random.uniform(
                                settings.BOT_GENERATOR_STAGE_MIN_TIME,
                                settings.BOT_GENERATOR_STAGE_MAX_TIME,
                            )
                        bot.repair_stage_timer -= dt
                        if bot.repair_stage_timer <= 0.0:
                            bot.repair_stage_timer = random.uniform(
                                settings.BOT_GENERATOR_STAGE_MIN_TIME,
                                settings.BOT_GENERATOR_STAGE_MAX_TIME,
                            )
                            self._complete_generator_stage(target)
                            if target.done:
                                bot.repair_target = None
                    else:
                        bot.repair_target = None
                        bot.repair_stage_timer = random.uniform(
                            settings.BOT_GENERATOR_STAGE_MIN_TIME,
                            settings.BOT_GENERATOR_STAGE_MAX_TIME,
                        )
                else:
                    bot.repair_target = None
                    bot.repair_stage_timer = 0.0
                    if bot.scout_goal is None or math.hypot(
                        p.rect.centerx - bot.scout_goal[0],
                        p.rect.centery - bot.scout_goal[1],
                    ) < 40.0:
                        bot.scout_goal = self._snap((
                            random.randint(80, settings.WORLD_WIDTH - 80),
                            random.randint(80, settings.WORLD_HEIGHT - 80),
                        ))
                    tx, ty = bot.scout_goal

            nav_x, nav_y = self._bot_navigation_point(bot, tx, ty, dt, walls)
            dx, dy = nav_x - px, nav_y - py
            length = math.hypot(dx, dy)
            bot_keys = defaultdict(bool)
            if length > 4.0:
                bot_keys[pygame.K_d] = dx > abs(dy) * 0.4
                bot_keys[pygame.K_a] = dx < -abs(dy) * 0.4
                bot_keys[pygame.K_s] = dy > abs(dx) * 0.4
                bot_keys[pygame.K_w] = dy < -abs(dx) * 0.4
                bot_keys[pygame.K_LSHIFT] = p.sprinting
            slow_mult = settings.CORRUPT_TRAP_SLOW if bot.corrupt_slow_timer > 0.0 else 1.0
            old_position = p.rect.center
            p.update(
                dt,
                bot_keys,
                self.base_walls + self.spikes + [killer_rect],
                speed_mult=slow_mult,
                crouch_target=killer_rect.center,
            )
            if length > 4.0 and p.rect.center == old_position:
                bot.navigation_stuck_timer += dt
                if bot.navigation_stuck_timer >= settings.BOT_STUCK_RECOVER_TIME:
                    bot.navigation_goal = None
                    bot.navigation_path.clear()
                    bot.navigation_end = None
                    bot.navigation_repath_timer = 0.0
                    self._recover_bot_position(bot, walls, force=True)
                    bot.navigation_stuck_timer = 0.0
            else:
                bot.navigation_stuck_timer = 0.0

            max_hp = getattr(p, "max_hp_override", settings.PLAYER_MAX_HP)
            if p.character_id == "noob":
                if p.ability1_cd <= 0.0 and (
                    p.slow_timer > 0.0
                    or bot.corrupt_slow_timer > 0.0
                    or distance < 250.0 and p.noob_cola_speed_timer <= 0.0
                ):
                    p.use_ability1()
                if p.ability2_cd <= 0.0 and distance < 150.0:
                    p.use_ability2()
                if p.ability3_cd <= 0.0 and (
                    p.hp <= max_hp * 0.8 or distance < 200.0
                ):
                    p.use_ability3()
            elif p.character_id == "007n7":
                if p.ability1_cd <= 0.0 and distance < 320.0:
                    p.use_ability1()
                if p.ability2_cd <= 0.0 and distance > 450.0 and p.hp <= max_hp * 0.6:
                    if p.use_ability2():
                        p.coolgui_destination = self._dex_spawn_point(p)
            elif p.character_id == "shedletsky":
                if (
                    not self.player_is_killer
                    and p.ability1_cd <= 0.0
                    and distance <= settings.SHEDLETSKY_SLASH_RANGE + 24.0
                ):
                    aim_x = ex - p.rect.centerx
                    aim_y = ey - p.rect.centery
                    aim_length = math.hypot(aim_x, aim_y) or 1.0
                    p.aim_dx, p.aim_dy = aim_x / aim_length, aim_y / aim_length
                    p.use_ability1()
                if (
                    p.ability2_cd <= 0.0
                    and p.shedletsky_chicken_charges > 0
                    and p.hp < max_hp
                ):
                    p.use_ability2()
            elif p.character_id == "builderman" and not self.lms_active:
                aim_x, aim_y = ex - p.rect.centerx, ey - p.rect.centery
                aim_length = math.hypot(aim_x, aim_y) or 1.0
                if p.hp < max_hp * 0.8 and p.ability2_cd <= 0.0:
                    p.aim_dx, p.aim_dy = -aim_x / aim_length, -aim_y / aim_length
                    self._start_builder_construction(p, "dispenser")
                elif distance <= settings.BUILDER_SENTRY_RANGE and p.ability1_cd <= 0.0:
                    p.aim_dx, p.aim_dy = aim_x / aim_length, aim_y / aim_length
                    self._start_builder_construction(p, "sentry")
            elif p.character_id == "two_time":
                if guarding and not self.player_is_killer:
                    if not p.crouched and p.ability2_cd <= 0.0:
                        p.use_ability2()
                    if (
                        p.ability1_cd <= 0.0
                        and distance
                        <= settings.TWO_TIME_DAGGER_RANGE
                        + settings.TWO_TIME_DAGGER_LUNGE
                    ):
                        aim_x = ex - p.rect.centerx
                        aim_y = ey - p.rect.centery
                        aim_length = math.hypot(aim_x, aim_y) or 1.0
                        p.aim_dx, p.aim_dy = aim_x / aim_length, aim_y / aim_length
                        p.use_ability1()
            elif p.character_id == "elliot":
                injured_survivors = [
                    survivor for survivor in self._living_survivors()
                    if survivor is not p
                    and survivor.character_id != "elliot"
                    and survivor.hp < getattr(
                        survivor, "max_hp_override", settings.PLAYER_MAX_HP
                    ) - 1.0
                ]
                if p.ability1_cd <= 0.0 and injured_survivors:
                    target = min(
                        injured_survivors,
                        key=lambda survivor: math.hypot(
                            survivor.rect.centerx - p.rect.centerx,
                            survivor.rect.centery - p.rect.centery,
                        ),
                    )
                    target_distance = math.hypot(
                        target.rect.centerx - p.rect.centerx,
                        target.rect.centery - p.rect.centery,
                    )
                    if target_distance <= settings.ELLIOT_BOT_PIZZA_RANGE:
                        p.aim_dx = target.rect.centerx - p.rect.centerx
                        p.aim_dy = target.rect.centery - p.rect.centery
                        p.use_ability1()
                if (
                    p.ability2_cd <= 0.0
                    and distance <= settings.ELLIOT_RUSH_HOUR_RANGE
                ):
                    p.use_ability2()
            elif p.ability1_cd <= 0.0 and p.hp <= max_hp * 0.7:
                p.use_ability1()
            if (
                p.character_id not in (
                    "noob", "007n7", "shedletsky", "guest", "builderman",
                    "elliot", "two_time",
                )
                and not self.player_is_killer
                and p.ability2_cd <= 0.0
                and distance < (
                    settings.CHANCE_ONE_SHOT_RANGE
                    if p.character_id == "chance" and guarding
                    else 240.0
                )
            ):
                aim_x, aim_y = ex - p.rect.centerx, ey - p.rect.centery
                aim_length = math.hypot(aim_x, aim_y) or 1.0
                p.aim_dx, p.aim_dy = aim_x / aim_length, aim_y / aim_length
                p.use_ability2()
            if (
                p.character_id == "guest"
                and assisting
                and not self.player_is_killer
                and distance <= settings.PUNCH_RANGE
            ):
                aim_x, aim_y = ex - p.rect.centerx, ey - p.rect.centery
                aim_length = math.hypot(aim_x, aim_y) or 1.0
                p.aim_dx, p.aim_dy = aim_x / aim_length, aim_y / aim_length
                if guarding:
                    p.parry_timer = max(p.parry_timer, settings.PARRY_WINDOW)
                self._try_punch(p, award_score=False)

            if (
                p.rect.colliderect(self.enemy.rect)
                and bot.invuln_timer <= 0.0
            ):
                if self.enemy.character_id == "c00lkidd":
                    if self.enemy.c00lkidd_dash_timer > 0.0:
                        self._c00lkidd_override_hit(p)
                    else:
                        self._c00lkidd_tag_hit(p)
                else:
                    p.take_damage(settings.PLAYER_HIT_DAMAGE)
                    bot.invuln_timer = settings.PLAYER_INVULN_TIME

    def update(self, dt: float) -> None:
        if self.game_over:
            self.music.stop()
            self.ambient_music.stop()
            return
        if self.menu_open:
            self.music.stop()
            self.ambient_music.stop()
            self._update_lobby(dt)
            return
        if self.paused:
            self.music.pause()
            self.ambient_music.pause()
            return
        self.music.resume()
        self.ambient_music.resume()

        survivors_at_start = self._living_survivors()
        self.anim_time += dt
        self._update_lms_tracking(dt)
        self.skillcheck_status_timer = max(0.0, self.skillcheck_status_timer - dt)
        if self.combo_timer > 0.0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer == 0.0:
                self.score_combo = 1.0
        active_walls = self.base_walls + self.spikes
        keys = pygame.key.get_pressed()
        if self.spectating or self.player.hp <= 0.0 or self.skillcheck_generator is not None:
            player_keys = defaultdict(bool)
        else:
            player_keys = keys

        speed_mult = 1.0
        if self.corrupt_slow_timer > 0.0:
            speed_mult *= settings.CORRUPT_TRAP_SLOW
        if self.cola_timer > 0.0:
            speed_mult *= settings.COLA_SPEED_MULT
        if self.item_use_kind is not None:
            speed_mult *= settings.ITEM_USE_SPEED_MULT

        if self.player.hp > 0.0 and not self.player_is_killer:
            self.player.update(
                dt,
                player_keys,
                active_walls + [self.enemy.rect],
                speed_mult=speed_mult,
                crouch_target=self.enemy.rect.center,
            )
        self._update_bots(dt, active_walls)
        self._update_elliot_abilities(dt)
        self._update_builder_structures(dt)
        self._update_two_time_abilities(dt)
        self._update_chance_abilities()
        self._update_slasher_bleeds(dt)
        self._update_onebyone_poison(dt)
        self._update_burning(dt)
        self._update_clones(dt)
        self._resolve_007n7_actions()
        self._apply_noob_pending_effects()
        self._update_items(dt)
        self._update_john_doe(dt)
        # Шипы — препятствие для выжившего; убийце они не мешают (как в игре)
        if self.player_is_killer:
            self.enemy.chasing = False
            self.enemy.target_sprinting = False
            self._apply_killer_speed()
            self.enemy.update(
                dt,
                self.enemy.rect,
                self.base_walls,
                [survivor.rect for survivor in self._living_survivors()],
            )
            self._move_player_killer(dt, keys)
        else:
            focus = self.killer_focus
            following_c00lkidd_minion = (
                self.enemy.character_id == "c00lkidd"
                and any(self.killer_target is minion.rect for minion in self.pizza_delivery_bots)
            )
            if focus is None and not following_c00lkidd_minion:
                focus = next(
                    (
                        survivor for survivor in self._living_survivors()
                        if self._killer_can_detect(survivor)
                    ),
                    None,
                )
            if focus is not None and focus.is_clone:
                nearby_survivors = [
                    survivor for survivor in self._living_survivors()
                    if math.hypot(
                        survivor.rect.centerx - self.enemy.rect.centerx,
                        survivor.rect.centery - self.enemy.rect.centery,
                    ) <= settings.N7_CLONE_FALLBACK_RADIUS
                ]
                focus = min(
                    nearby_survivors,
                    key=lambda survivor: math.hypot(
                        survivor.rect.centerx - self.enemy.rect.centerx,
                        survivor.rect.centery - self.enemy.rect.centery,
                    ),
                    default=None,
                )
            self.enemy.target_sprinting = bool(focus and (focus.sprinting or focus.charging))
            self.enemy.update(
                dt,
                self.killer_target,
                self.base_walls,
                [survivor.rect for survivor in self._living_survivors()],
            )
        self._resolve_shedletsky_slashes()
        self._update_camera(dt)

        self.score += dt
        self.time_left = max(0.0, self.time_left - dt)

        self._update_repair(dt, keys)

        self._resolve_killer_contact()
        self._update_item_use(dt)
        self._process_second_life_activations()
        self._award_kill_time_for_deaths(survivors_at_start)

        if self.player.hp <= 0.0 and not self.spectating:
            living_bots = [bot for bot in self.bots if not bot.dead and bot.player.hp > 0.0]
            if living_bots:
                if self.skillcheck_generator is not None:
                    self._cancel_skillcheck()
                self.spectating = True
                self.spectated_bot = living_bots[0]
                self._update_camera(dt)
            elif not any(not bot.dead and bot.player.hp > 0.0 for bot in self.bots):
                self._finish_round(f"SLAIN BY {self.enemy.character['name']}")
                return

        if self.spectating:
            living_bots = [bot for bot in self.bots if not bot.dead and bot.player.hp > 0.0]
            if not living_bots:
                self._finish_round("ALL SURVIVORS ELIMINATED", won=self.player_is_killer)
                return
            if self.spectated_bot not in living_bots:
                self._cycle_spectated_bot(1)

        living_count = len(self._living_survivors())
        if living_count == 0:
            self._finish_round(
                f"ALL SURVIVORS ELIMINATED BY {self.enemy.character['name']}",
                won=self.player_is_killer,
            )
            return
        if living_count == 1 and not self.lms_active:
            last_survivor = self._living_survivors()[0]
            survivor_id = last_survivor.character_id
            self.lms_active = True
            for survivor in self._living_survivors():
                survivor.lms_active = True
            for bot in self.bots:
                self._cancel_bot_tasks(bot)
            if not self.player_is_killer:
                self.lms_locked_target = last_survivor
                self.killer_focus = last_survivor
                self.killer_last_seen = last_survivor.rect.copy()
                self.chase_memory = settings.KILLER_MEMORY_TIME
                self.killer_target = last_survivor.rect.copy()
                self.enemy.chasing = True
            self._lms_timer_track = lms_track_for(self.enemy.character_id, survivor_id)
            self.time_left = lms_duration_for(self.enemy.character_id, survivor_id)
            self.lms_tracking_timer = settings.LMS_TRACKING_INTERVAL
            self.lms_reveal_timer = 0.0
            self.lms_killer_reveal_pos = None

        if self.time_left <= 0.0 and not self.game_over:
            self._finish_round("SURVIVORS SURVIVED — TIME EXPIRED", won=not self.player_is_killer)

    def _draw_bar(self, x: int, y: int, w: int, h: int, ratio: float, color: tuple[int, int, int]) -> None:
        pygame.draw.rect(self.canvas, (36, 40, 48), (x, y, w, h), border_radius=2)
        fill_w = int(w * max(0.0, min(1.0, ratio)))
        if fill_w > 0:
            pygame.draw.rect(self.canvas, color, (x, y, fill_w, h), border_radius=2)
        pygame.draw.rect(self.canvas, (112, 118, 132), (x, y, w, h), 1, border_radius=2)

    def _init_hud(self) -> None:
        """Шрифты и кэши интерфейса. Свой шрифт: положи assets/fonts/hud.ttf."""
        path = settings.FONTS_DIR / "hud.ttf"
        names = "garamond,georgia,palatinolinotype,bookantiqua,cambria,timesnewroman,dejavuserif"

        def mk(size: int, italic: bool = True, bold: bool = False):
            try:
                if path.exists():
                    f = pygame.font.Font(str(path), size)
                    f.set_italic(italic)
                    return f
                return pygame.font.SysFont(names, size, bold=bold, italic=italic)
            except Exception:
                return pygame.font.Font(None, size + 4)

        self.ui_round = mk(21)
        self.ui_time = mk(27)
        self.ui_title = mk(33)
        self.ui_sub = mk(16)
        self.ui_name = mk(18)
        self.ui_user = mk(13)
        self.ui_pct = mk(14, bold=True)
        self.ui_num = mk(22, italic=False)
        self.ui_key = mk(19, italic=False)
        self.ui_btn = mk(17)
        self.ui_eff = mk(19, italic=False)
        self._ui_cache: dict = {}
        self._hud_marker_y = 80

    def _ui_text(self, font, text: str, color, pos, anchor: str = "topleft", shadow: bool = True):
        img = font.render(text, True, color)
        rect = img.get_rect(**{anchor: pos})
        if shadow:
            sh = font.render(text, True, (0, 0, 0))
            self.canvas.blit(sh, rect.move(1, 2))
        self.canvas.blit(img, rect)
        return rect

    def _ring_surface(self, r: int, color, width: int = 3) -> pygame.Surface:
        """Белое «рваное» кольцо, как нарисованное кистью."""
        key = ("ring", r, color, width)
        s = self._ui_cache.get(key)
        if s is None:
            size = (r + 5) * 2
            s = pygame.Surface((size, size), pygame.SRCALPHA)
            rnd = random.Random(r * 7 + width)
            c = size // 2
            for pass_i in range(3):
                off = rnd.random() * 6.28
                pts = []
                for i in range(56):
                    a = i / 56 * 6.28318
                    rr = r + rnd.uniform(-1.3, 1.3) + math.sin(a * 3 + off) * 0.9
                    pts.append((c + math.cos(a) * rr, c + math.sin(a) * rr))
                pygame.draw.polygon(s, color, pts, max(1, width - (1 if pass_i == 2 else 0)))
            self._ui_cache[key] = s
        return s

    def _brush_panel(self, w: int, h: int) -> pygame.Surface:
        """Чёрная панель с неровными краями, как мазок кистью."""
        key = ("panel", w, h)
        s = self._ui_cache.get(key)
        if s is None:
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            rnd = random.Random(11)
            step = 9
            pts = [(x, rnd.uniform(1, 8)) for x in range(0, w + 1, step)]
            pts += [(w - rnd.uniform(0, 7), y) for y in range(0, h + 1, step)]
            pts += [(x, h - rnd.uniform(1, 8)) for x in reversed(range(0, w + 1, step))]
            pts += [(rnd.uniform(0, 7), y) for y in reversed(range(0, h + 1, step))]
            pygame.draw.polygon(s, (9, 11, 8, 238), pts)
            for _ in range(26):                                     # сухие мазки по краям
                y = rnd.uniform(6, h - 6)
                x0 = rnd.choice((rnd.uniform(0, 14), w - rnd.uniform(10, 30)))
                pygame.draw.line(s, (26, 30, 22, 150), (x0, y), (x0 + rnd.uniform(8, 22), y + rnd.uniform(-1, 1)), 1)
            self._ui_cache[key] = s
        return s

    def _render_image(self, character_id: str, d: int) -> pygame.Surface | None:
        """Рендер выжившего из assets/images/renders/ (квадрат d x d) или None."""
        key = ("render", character_id, d)
        if key not in self._ui_cache:
            path = settings.IMAGES_DIR / "renders" / f"{character_id}.png"
            self._ui_cache[key] = None
            if path.is_file():
                image = pygame.image.load(str(path)).convert_alpha()
                self._ui_cache[key] = pygame.transform.smoothscale(image, (d, d))
        return self._ui_cache[key]

    def _portrait(self, character_id: str, d: int, body=(90, 90, 100)) -> pygame.Surface:
        """Круглый портрет: голова и плечи модели из characters.py."""
        key = ("portrait", character_id, d)
        s = self._ui_cache.get(key)
        image = self._render_image(character_id, d) if s is None else None
        if image is not None:  # круглый портрет из рендера
            s = pygame.Surface((d, d), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 255, 255, 255), (d // 2, d // 2), d // 2)
            s.blit(image, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            self._ui_cache[key] = s
        if s is None:
            s = pygame.Surface((d, d), pygame.SRCALPHA)
            pygame.draw.circle(s, (13, 14, 17, 255), (d // 2, d // 2), d // 2)
            try:
                import characters
                if character_id in characters.CHARACTERS:
                    u = 24
                    big = characters.draw_character(character_id, u, None, None)
                    crop = pygame.Surface((int(2.8 * u), int(2.8 * u)), pygame.SRCALPHA)
                    crop.blit(big, (0, 0), pygame.Rect(int(3.6 * u), int(3.9 * u), int(2.8 * u), int(2.8 * u)))
                    crop = pygame.transform.smoothscale(crop, (d, d))
                    mask = pygame.Surface((d, d), pygame.SRCALPHA)
                    pygame.draw.circle(mask, (255, 255, 255, 255), (d // 2, d // 2), d // 2 - 1)
                    crop.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    s.blit(crop, (0, 0))
                else:
                    pygame.draw.circle(s, body, (d // 2, d // 2), d // 2 - 3)
            except Exception:
                pygame.draw.circle(s, body, (d // 2, d // 2), d // 2 - 3)
            self._ui_cache[key] = s
        return s

    def _ui_bar(self, x: int, y: int, w: int, h: int, ratio: float, top, bottom) -> None:
        ratio = max(0.0, min(1.0, ratio))
        pygame.draw.rect(self.canvas, (44, 46, 44), (x, y, w, h), border_radius=h // 2)
        fw = int(w * ratio)
        if fw > 1:
            pygame.draw.rect(self.canvas, bottom, (x, y, fw, h), border_radius=h // 2)
            pygame.draw.rect(self.canvas, top, (x, y, fw, max(1, h // 2)), border_radius=h // 2)

    def _draw_heart(self, cx: int, cy: int, w: int, col) -> None:
        r = int(w * 0.27)
        pygame.draw.circle(self.canvas, col, (cx - r, cy - int(r * 0.45)), r)
        pygame.draw.circle(self.canvas, col, (cx + r, cy - int(r * 0.45)), r)
        pygame.draw.polygon(self.canvas, col, [(cx - w // 2 + 1, cy - int(w * 0.02)), (cx + w // 2 - 1, cy - int(w * 0.02)),
                                               (cx, cy + int(w * 0.46))])
        pts = [(cx - 0.36 * w, cy), (cx - 0.15 * w, cy), (cx - 0.07 * w, cy - 0.2 * w), (cx + 0.03 * w, cy + 0.2 * w),
               (cx + 0.11 * w, cy - 0.04 * w), (cx + 0.36 * w, cy - 0.04 * w)]
        pygame.draw.lines(self.canvas, (250, 218, 218), False, [(int(a), int(b)) for a, b in pts], 2)

    def _draw_runner(self, cx: int, cy: int, s: int, col) -> None:
        c = self.canvas
        pygame.draw.circle(c, col, (int(cx + 0.12 * s), int(cy - 0.38 * s)), max(2, int(0.12 * s)))
        pygame.draw.line(c, col, (cx + 0.06 * s, cy - 0.22 * s), (cx - 0.05 * s, cy + 0.12 * s), max(2, int(0.2 * s)))
        pygame.draw.line(c, col, (cx + 0.05 * s, cy - 0.16 * s), (cx + 0.32 * s, cy - 0.06 * s), max(2, int(0.1 * s)))
        pygame.draw.line(c, col, (cx, cy - 0.12 * s), (cx - 0.25 * s, cy + 0.02 * s), max(2, int(0.1 * s)))
        pygame.draw.line(c, col, (cx - 0.05 * s, cy + 0.12 * s), (cx + 0.2 * s, cy + 0.26 * s), max(2, int(0.12 * s)))
        pygame.draw.line(c, col, (cx + 0.2 * s, cy + 0.26 * s), (cx + 0.14 * s, cy + 0.44 * s), max(2, int(0.1 * s)))
        pygame.draw.line(c, col, (cx - 0.05 * s, cy + 0.12 * s), (cx - 0.3 * s, cy + 0.32 * s), max(2, int(0.12 * s)))
        for dy in (-0.22, 0.0, 0.22):
            pygame.draw.line(c, col, (cx - 0.62 * s, cy + dy * s), (cx - 0.36 * s, cy + dy * s), max(1, int(0.05 * s)))

    def _draw_icon(self, name: str, cx: int, cy: int, s: int, col) -> None:
        """Простые значки способностей. Свои значки: assets/images/icons/<название>.png"""
        key = ("icon", name.lower())
        img = self._ui_cache.get(key, 0)
        if img == 0:
            img = None
            try:
                path = settings.IMAGES_DIR / "icons" / (name.lower().replace(" ", "_") + ".png")
                if path.exists():
                    img = pygame.image.load(str(path)).convert_alpha()
            except Exception:
                img = None
            self._ui_cache[key] = img
        if img is not None:
            self.canvas.blit(pygame.transform.smoothscale(img, (s * 2, s * 2)), (cx - s, cy - s))
            return
        c = self.canvas
        n = name.lower()
        if "block" in n or "shield" in n or "protection" in n:
            pygame.draw.polygon(c, col, [(cx - s * 0.7, cy - s * 0.7), (cx + s * 0.7, cy - s * 0.7), (cx + s * 0.7, cy + s * 0.1),
                                         (cx, cy + s * 0.85), (cx - s * 0.7, cy + s * 0.1)])
        elif "charge" in n or "rush" in n or "dash" in n or "pace" in n:
            for dx in (-0.45, 0.15):
                pygame.draw.lines(c, col, False, [(cx + (dx - 0.2) * s, cy - 0.6 * s), (cx + (dx + 0.35) * s, cy),
                                                  (cx + (dx - 0.2) * s, cy + 0.6 * s)], max(3, int(s * 0.22)))
        elif "punch" in n or "fist" in n:
            pygame.draw.rect(c, col, (cx - s * 0.6, cy - s * 0.15, s * 1.2, s * 0.85), border_radius=int(s * 0.2))
            for i in range(4):
                pygame.draw.circle(c, col, (int(cx - s * 0.45 + i * s * 0.3), int(cy - s * 0.2)), max(2, int(s * 0.17)))
        elif "slash" in n or "sword" in n or "behead" in n or "lash" in n or "dagger" in n:
            pygame.draw.line(c, col, (cx - s * 0.6, cy + s * 0.6), (cx + s * 0.6, cy - s * 0.6), max(3, int(s * 0.25)))
            pygame.draw.line(c, col, (cx - s * 0.55, cy + s * 0.05), (cx - s * 0.05, cy + s * 0.55), max(2, int(s * 0.18)))
        elif "pulse" in n or "radar" in n or "shatter" in n:
            for rr in (0.25, 0.55, 0.85):
                pygame.draw.circle(c, col, (cx, cy), max(2, int(s * rr)), max(2, int(s * 0.1)))
        elif "inspire" in n or "ritual" in n or "reroll" in n or "clone" in n:
            pts = []
            for i in range(10):
                r = s * (0.85 if i % 2 == 0 else 0.38)
                a = i * math.pi / 5 - math.pi / 2
                pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
            pygame.draw.polygon(c, col, pts)
        elif "chicken" in n or "cola" in n or "pizza" in n or "burger" in n or "battery" in n or "dispenser" in n:
            pygame.draw.circle(c, col, (cx, cy), int(s * 0.7))
            pygame.draw.circle(c, (10, 11, 14), (cx, cy), int(s * 0.32))
        else:
            letter = self.ui_name.render(name[:1].upper(), True, col)
            c.blit(letter, letter.get_rect(center=(cx, cy)))

    def _wrap(self, font, text: str, width: int) -> list:
        lines, cur = [], ""
        for word in text.split():
            test = (cur + " " + word).strip()
            if font.size(test)[0] <= width:
                cur = test
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines

    def _draw_hud(self) -> None:
        W, H = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        p = self._viewed_survivor()
        white = (245, 245, 245)

        # ---- таймер раунда (сверху по центру)
        t = max(0, int(math.ceil(self.time_left)))
        stamp = f"{t // 60}:{t % 60:02d}"
        self.canvas.blit(self._brush_panel(176, 72), (W // 2 - 88, 4))        # тёмная подложка таймера
        timer_label = "LAST MAN STANDING" if self.lms_active else "Round ends in:"
        self._ui_text(self.ui_round, timer_label, white, (W // 2, 12), "midtop")
        tr = self._ui_text(self.ui_time, stamp, settings.COLOR_WARNING if self.lms_active or t <= 10 else white, (W // 2, 38), "midtop")
        pygame.draw.rect(self.canvas, (225, 225, 225), tr.inflate(18, 6), 1)   # время всегда в рамке

        # ---- статусы под таймером
        status = []
        if self.player_is_killer:
            status.append(("YOU ARE THE KILLER  |  M1 / SPACE: ATTACK", (255, 110, 110)))
            status.append(("WASD: MOVE  |  Q / F / R / V: ABILITIES", (255, 180, 180)))
        if not self.player_is_killer:
            if p.parry_timer > 0.0:
                status.append((f"PARRY {p.parry_timer:.1f}s", (255, 214, 90)))
            elif p.blocking:
                status.append(("BLOCK", settings.COLOR_COLA))
            if p.character_id == "007n7":
                status.append((f"INJECT: {p.clone_mode.upper()}", (170, 210, 255)))
            if p.character_id == "shedletsky":
                status.append((
                    f"CHICKEN CHARGES: {p.shedletsky_chicken_charges}/{settings.SHEDLETSKY_CHICKEN_CHARGES}",
                    (246, 214, 142),
                ))
            if p.character_id == "builderman":
                construction = next(
                    (build for build in self.builder_constructions if build.owner is p),
                    None,
                )
                if construction is not None:
                    status.append((
                        f"BUILDING {construction.kind.upper()} {construction.timer:.1f}s",
                        (142, 224, 172),
                    ))
        if self.lms_reveal_timer > 0.0:
            status.append(("KILLER LOCATION REVEALED", (255, 115, 95)))
        if self.enemy.stun_timer > 0.0:
            status.append(("KILLER STUNNED", (255, 230, 90)))
        if self.score_combo > 1.0:
            status.append((f"COMBO x{self.score_combo:.1f}", (255, 214, 90)))
        y = 82
        for text, color in status[:5]:
            self._ui_text(self.ui_sub, text, color, (W // 2, y), "midtop")
            y += 19

        # ---- цель раунда (справа сверху)
        if self.player_is_killer:
            title, sub = "Hunt the survivors", "Eliminate them before time runs out."
        elif self.lms_active or self.mode == "LMS":
            title, sub = "Last Man Standing", "Stay alive until the round ends."
        else:
            title = "Setup Generators"
            sub = f"Complete the puzzles on each generator to get them up & running. ({self.repaired}/{len(self.generators)})"
        ox = W - 14 - 300
        r = self._ui_text(self.ui_title, title, white, (ox, 10))
        yy = r.bottom + 2
        for line in self._wrap(self.ui_sub, sub, 300):
            self._ui_text(self.ui_sub, line, (240, 240, 240), (ox, yy))
            yy += 19
        self._hud_marker_y = yy + 4

        # ---- эффекты, наложенные на игрока (справа, под целью раунда)
        if not self.player_is_killer:
            self._draw_effects(W - 14 - 244, self._hud_marker_y + 8)

        # ---- список выживших (слева снизу)
        self._draw_survivor_list(H - 116)

        # ---- панель здоровья и стамины (слева снизу)
        self._draw_vitals(10, H - 104)

        self._draw_item_inventory()
        self._draw_abilities()

        if (
            self.near_generator is not None
            and not self.game_over
            and not self.paused
            and not self.spectating
            and self.skillcheck_generator is None
        ):
            stage = round(self.near_generator.progress * settings.GENERATOR_STAGE_COUNT)
            text = f"Press E: generator stage {stage + 1}/4 ({stage * 25}%)"
            rect = self._ui_text(self.ui_name, text, white, (W // 2, H - 150), "center")
            pygame.draw.rect(self.canvas, settings.COLOR_GEN_OFF, rect.inflate(22, 10), 1, border_radius=4)
        if self.skillcheck_generator is None and self.skillcheck_status_timer > 0.0:
            self._ui_text(
                self.ui_name,
                self.skillcheck_status,
                white,
                (W // 2, H - 185),
                "center",
            )

    @staticmethod
    def _roman(n: int) -> str:
        return ("", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")[max(0, min(10, int(n)))]

    def _active_effects(self) -> list:
        """Эффекты на игроке: (название, секунд осталось)."""
        p = self._viewed_survivor()
        bot = next((bot for bot in self.bots if bot.player is p), None)
        corrupt_timer = self.corrupt_timer if bot is None else bot.corrupt_timer
        corrupt_slow_timer = self.corrupt_slow_timer if bot is None else bot.corrupt_slow_timer
        fx = []
        if corrupt_timer > 0.0:
            fx.append(("Corrupted", corrupt_timer))
        slow = max(corrupt_slow_timer, p.slow_timer)
        if slow > 0.0:
            fx.append(("Slowness II", slow))
        if p.slow1_timer > 0.0:
            fx.append(("Slowness I", p.slow1_timer))
        if p.burning_timer > 0.0:
            fx.append(("Burning I", p.burning_timer))
        bleed = next((effect.timer for effect in self.bleeds if effect.target is p), 0.0)
        if bleed > 0.0:
            fx.append(("Bleeding", bleed))
        speed = max(self.cola_timer, p.boost_timer)
        speed = max(speed, p.noob_cola_speed_timer)
        if speed > 0.0:
            fx.append(("Speed I", speed))
        if p.speed2_timer > 0.0:
            fx.append(("Speed II", p.speed2_timer))
        if p.elliot_rush_timer > 0.0:
            fx.append(("Rush Hour", p.elliot_rush_timer))
        if p.elliot_exhausted_timer > 0.0:
            fx.append(("Exhausted II", p.elliot_exhausted_timer))
        fx.extend(
            ("Pizza Regeneration", healing.timer)
            for healing in self.elliot_pizza_healing
            if healing.target is p
        )
        if p.noob_cola_drink_timer > 0.0:
            fx.append(("Drinking Bloxy Cola", p.noob_cola_drink_timer))
        if p.noob_slateskin_drink_timer > 0.0:
            fx.append(("Drinking Slateskin", p.noob_slateskin_drink_timer))
        if p.noob_slateskin_timer > 0.0:
            fx.append(("Slateskin III", p.noob_slateskin_timer))
        if p.noob_slateskin_overheal_drain and p.overheal > 0.0:
            fx.append((
                "Slateskin Overheal draining",
                p.overheal / settings.NOOB_SLATESKIN_OVERHEAL_DRAIN,
            ))
        if p.noob_ghostburger_eat_timer > 0.0:
            fx.append(("Eating Ghostburger", p.noob_ghostburger_eat_timer))
        if p.noob_ghostburger_timer > 0.0:
            fx.extend((
                ("Undetectable I", p.noob_ghostburger_timer),
                ("Invisibility IV", p.noob_ghostburger_timer),
                ("Regeneration", p.noob_ghostburger_timer),
            ))
        if p.clone_timer > 0.0:
            fx.append(("Clone", p.clone_timer))
        if p.clone_stealth_timer > 0.0:
            fx.extend((
                ("Invisibility IV", p.clone_stealth_timer),
                ("Undetectable I", p.clone_stealth_timer),
            ))
        if p.helpless_timer > 0.0:
            fx.append(("Helpless", p.helpless_timer))
        if p.poisoned_timer > 0.0:
            fx.append((f"Poisoned {self._roman(p.poisoned_level)}", p.poisoned_timer))
        if p.glitched_timer > 0.0:
            fx.append((f"Glitched {self._roman(p.glitched_level)}", p.glitched_timer))
        if p.entangled_timer > 0.0:
            fx.append(("Entangled", p.entangled_timer))
        if p.blindness_timer > 0.0:
            fx.append(("Blindness", p.blindness_timer))
        if p.shedletsky_slash_windup_timer > 0.0:
            fx.append(("Winding up Slash", p.shedletsky_slash_windup_timer))
        if p.shedletsky_slash_active_timer > 0.0:
            fx.append(("Slash", p.shedletsky_slash_active_timer))
        if p.shedletsky_resistance_timer > 0.0:
            fx.append(("Resistance II", p.shedletsky_resistance_timer))
        if p.shedletsky_chicken_regen_timer > 0.0 and p.shedletsky_chicken_regen_remaining > 0.0:
            fx.append(("Chicken Regeneration", p.shedletsky_chicken_regen_timer))
        if p.shedletsky_slow_timer > 0.0:
            fx.append(("Slowness IV", p.shedletsky_slow_timer))
        if p.coolgui_channel_timer > 0.0:
            fx.append(("C00lgui", p.coolgui_channel_timer))
        if p.crouch_timer > 0.0:
            if p.character_id == "two_time":
                fx.extend((
                    ("Undetectable I", p.crouch_timer),
                    ("Invisibility III", p.crouch_timer),
                ))
            else:
                fx.append(("Crouched", p.crouch_timer))
        if p.character_id == "two_time" and p.dagger_resistance_timer > 0.0:
            fx.append(("Resistance I", p.dagger_resistance_timer))
        if p.character_id == "two_time" and p.dagger_windup_timer > 0.0:
            fx.append(("Dagger Windup", p.dagger_windup_timer))
        if p.character_id == "two_time" and p.ritual_channel_active:
            fx.append(("Carving Ritual", p.ritual_channel_timer))
        if p.character_id == "chance" and p.chance_vulnerable_timer > 0.0:
            fx.append((
                f"Vulnerable x{p.chance_vulnerable_stacks}",
                p.chance_vulnerable_timer,
            ))
        if p.character_id == "chance" and p.chance_weakness_tier > 0:
            fx.append((f"Weakness {p.chance_weakness_tier}", 0.0))
        if p.chance_shot_pending:
            fx.append(("One Shot windup", p.chance_shot_windup_timer))
        if p.chance_hat_fix_timer > 0.0:
            fx.append(("Hat Fix", p.chance_hat_fix_timer))
        if p.character_id == "chance" and p.chance_gun_broken:
            fx.append(("Flintlock broken", 0.0))
        if p.invuln_timer > 0.0:
            fx.append(("Invulnerable", p.invuln_timer))
        if p.second_life_timer > 0.0:
            fx.append(("Second Life", p.second_life_timer))
        if p.vulnerable_timer > 0.0:
            fx.append(("Vulnerable V", p.vulnerable_timer))
        return fx

    def _draw_effect_frame(self, x: int, y: int, w: int, h: int, name: str, seconds: float) -> None:
        """Тёмная плашка с рваной двойной рамкой: название по центру, время справа."""
        key = ("effect", w, h)
        s = self._ui_cache.get(key)
        if s is None:
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(s, (8, 9, 8, 232), (0, 0, w, h))
            edge = (214, 214, 210)
            g = 7                                                    # просветы по углам внешней рамки
            for a, b in (((g, 1), (w - g, 1)), ((g, h - 2), (w - g, h - 2)),
                         ((1, g), (1, h - g)), ((w - 2, g), (w - 2, h - g))):
                pygame.draw.line(s, edge, a, b, 2)
            pygame.draw.rect(s, (120, 122, 120), (5, 5, w - 10, h - 10), 1)   # внутренняя тонкая рамка
            for cx, cy in ((3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4)):
                pygame.draw.circle(s, edge, (cx, cy), 1)
            self._ui_cache[key] = s
        self.canvas.blit(s, (x, y))
        sec = max(0, int(math.ceil(seconds)))
        self._ui_text(self.ui_eff, name, (240, 240, 240), (x + w // 2 - 24, y + h // 2), "center")
        self._ui_text(self.ui_eff, f"{sec // 60:02d}:{sec % 60:02d}", (240, 240, 240), (x + w - 14, y + h // 2), "midright")

    def _draw_effects(self, x: int, y: int) -> None:
        for name, seconds in self._active_effects()[:7]:
            self._draw_effect_frame(x, y, 244, 34, name, seconds)
            y += 40

    def _draw_vitals(self, x: int, y: int) -> None:
        if self.player_is_killer:
            enemy = self.enemy
            self.canvas.blit(self._brush_panel(375, 95), (x, y))
            d = 66
            self.canvas.blit(self._portrait(enemy.character_id, d), (x + 22, y + 14))
            ring = self._ring_surface(d // 2 + 3, (236, 90, 90), 3)
            self.canvas.blit(ring, ring.get_rect(center=(x + 22 + d // 2, y + 14 + d // 2)))
            self._ui_text(
                self.ui_user,
                "YOU ARE THE KILLER",
                (255, 112, 112),
                (x + 105, y + 13),
            )
            self._ui_text(
                self.ui_name,
                enemy.character["name"],
                (245, 245, 245),
                (x + 105, y + 34),
            )
            stamina_max = max(1.0, enemy.stamina_cap)
            self._ui_text(
                self.ui_num,
                "STAMINA",
                (220, 220, 220),
                (x + 105, y + 67),
                "midleft",
                shadow=False,
            )
            self._ui_bar(
                x + 172,
                y + 64,
                105,
                8,
                enemy.stamina / stamina_max,
                (224, 132, 132),
                (170, 55, 62),
            )
            self._ui_text(
                self.ui_num,
                f"{int(enemy.stamina)}/{int(stamina_max)}",
                (232, 232, 232),
                (x + 288, y + 67),
                "midleft",
                shadow=False,
            )
            return

        p = self._viewed_survivor()
        max_hp = float(getattr(p, "max_hp_override", settings.PLAYER_MAX_HP))
        self.canvas.blit(self._brush_panel(375, 95), (x, y))
        d = 66
        self.canvas.blit(self._portrait(p.character_id, d), (x + 22, y + 14))
        ring = self._ring_surface(d // 2 + 3, (238, 238, 238), 3)
        self.canvas.blit(ring, ring.get_rect(center=(x + 22 + d // 2, y + 14 + d // 2)))
        self._draw_heart(x + 117, y + 29, 34, (214, 74, 82))
        self._ui_bar(x + 144, y + 26, 135, 7, p.hp / max_hp, (236, 118, 122), (206, 70, 78))
        if p.shield > 0.0:
            pygame.draw.rect(self.canvas, (122, 196, 255), (x + 144, y + 21, int(135 * min(1.0, p.shield / settings.SHIELD_MAX)), 3))
        if p.overheal > 0.0:
            overheal_max = (
                settings.NOOB_SLATESKIN_OVERHEAL
                if p.character_id == "noob"
                else settings.GUEST_OVERHEAL_MAX
            )
            pygame.draw.rect(self.canvas, (255, 214, 90), (x + 144, y + 21, int(135 * min(1.0, p.overheal / overheal_max)), 3))
        self._ui_text(self.ui_num, f"{int(math.ceil(p.hp))}/{int(max_hp)}", (226, 104, 110), (x + 288, y + 29), "midleft", shadow=False)
        self._draw_runner(x + 117, y + 66, 30, (225, 225, 225))
        tired = p.exhausted
        self._ui_bar(x + 144, y + 63, 135, 7, p.stamina / settings.PLAYER_MAX_STAMINA,
                     (170, 170, 170) if tired else (255, 255, 255), (150, 150, 150) if tired else (226, 226, 226))
        self._ui_text(self.ui_num, f"{int(p.stamina)}/{int(settings.PLAYER_MAX_STAMINA)}", (232, 232, 232),
                      (x + 288, y + 66), "midleft", shadow=False)

    def _draw_survivor_list(self, bottom: int) -> None:
        p = self._viewed_survivor()
        if self.player_is_killer:
            entries = [(
                self.enemy.character_id,
                self.enemy.character["name"],
                "You — KILLER",
                None,
                True,
            )]
        elif self.spectating:
            player_pct = 0
            entries = [(
                self.player.character_id,
                self.player.character["name"],
                "You",
                player_pct,
                False,
            )]
        else:
            entries = [(p.character_id, p.character["name"], "You", None, True)]
        for i, bot in enumerate(self.bots):
            bp = bot.player
            mx = float(getattr(bp, "max_hp_override", settings.PLAYER_MAX_HP))
            pct = 0 if bot.dead else max(0, min(100, int(round(100 * bp.hp / mx))))
            watched = self.spectating and bot is self.spectated_bot
            user = f"Bot{i + 1} — WATCHING" if watched else f"Bot{i + 1}"
            entries.append((bot.character_id, bp.character["name"], user, pct, watched))
        rows = 4
        row_h = 46
        d = 38
        for idx, (cid, name, user, pct, you) in enumerate(entries):
            col, row = divmod(idx, rows)
            x = 14 + col * 210
            y = bottom - (rows - row) * row_h
            self.canvas.blit(self._portrait(cid, d), (x, y))
            if pct is not None and pct <= 0:
                dim = pygame.Surface((d, d), pygame.SRCALPHA)
                pygame.draw.circle(dim, (0, 0, 0, 150), (d // 2, d // 2), d // 2)
                self.canvas.blit(dim, (x, y))
            self._ui_text(self.ui_name, name, (255, 246, 190) if you else (245, 245, 245), (x + d + 8, y - 1))
            self._ui_text(self.ui_user, user, (255, 214, 90) if you else (170, 200, 255), (x + d + 8, y + 19))
            if pct is not None:
                color = (92, 230, 100) if pct > 0 else (230, 80, 80)
                outline = self.ui_pct.render(f"{pct}%", True, (0, 0, 0))
                label = self.ui_pct.render(f"{pct}%", True, color)
                pos = (x - 2, y + d - 15)
                for ddx, ddy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    self.canvas.blit(outline, (pos[0] + ddx, pos[1] + ddy))
                self.canvas.blit(label, pos)

    @staticmethod
    def _draw_item_icon(surface: pygame.Surface, kind: str, center: tuple[int, int], radius: int) -> None:
        cx, cy = center
        pygame.draw.circle(surface, (20, 21, 25), center, radius)
        pygame.draw.circle(surface, (238, 238, 232), center, radius - 2, max(1, radius // 9))
        if kind == "medkit":
            case = pygame.Rect(cx - radius // 2, cy - radius // 3, radius, radius * 2 // 3)
            pygame.draw.rect(surface, (244, 242, 228), case, border_radius=max(2, radius // 6))
            pygame.draw.rect(surface, (24, 27, 31), case, 1, border_radius=max(2, radius // 6))
            pygame.draw.rect(surface, (194, 48, 54),
                             (cx - radius // 9, cy - radius // 4, radius // 4, radius // 2))
            pygame.draw.rect(surface, (194, 48, 54),
                             (cx - radius // 4, cy - radius // 12, radius // 2, radius // 4))
        else:
            can = pygame.Rect(cx - radius // 3, cy - radius // 2, radius * 2 // 3, radius)
            pygame.draw.rect(surface, (214, 132, 28), can, border_radius=max(2, radius // 5))
            pygame.draw.ellipse(surface, (205, 210, 210),
                                (can.left, can.top - 2, can.width, max(4, radius // 4)))
            pygame.draw.polygon(surface, (255, 242, 205), (
                (cx + radius // 7, cy - radius // 3),
                (cx - radius // 8, cy + radius // 12),
                (cx + radius // 10, cy + radius // 12),
                (cx - radius // 7, cy + radius // 3),
                (cx + radius // 4, cy - radius // 8),
                (cx + radius // 20, cy - radius // 8),
            ))

    @staticmethod
    def _draw_item_model(surface: pygame.Surface, kind: str, center: tuple[int, int], size: int = 34) -> None:
        cx, cy = center
        pygame.draw.ellipse(surface, (15, 20, 23), (cx - size // 2, cy + size // 4, size, size // 5))
        if kind == "pizza":
            pygame.draw.circle(surface, (161, 67, 34), center, size // 2 - 2)
            pygame.draw.circle(surface, (242, 197, 89), center, size // 2 - 5)
            pygame.draw.polygon(surface, (235, 172, 65), (
                (cx - size // 3, cy - size // 3),
                (cx + size // 3, cy - size // 3),
                (cx, cy + size // 3),
            ))
            for dx, dy in ((-5, -4), (5, -3), (0, 3)):
                pygame.draw.circle(surface, (181, 56, 44), (cx + dx, cy + dy), 2)
        elif kind == "medkit":
            pygame.draw.rect(surface, (53, 65, 77), (cx - 15, cy - 7, 31, 19), border_radius=5)
            pygame.draw.rect(surface, (94, 132, 155), (cx - 13, cy - 8, 27, 17), border_radius=4)
            pygame.draw.rect(surface, (229, 232, 224), (cx - 11, cy - 7, 23, 13), border_radius=3)
            pygame.draw.rect(surface, (101, 42, 48), (cx - 6, cy - 13, 12, 6), border_radius=3)
            pygame.draw.rect(surface, (194, 48, 54), (cx - 2, cy - 4, 5, 9))
            pygame.draw.rect(surface, (194, 48, 54), (cx - 5, cy - 1, 11, 4))
            pygame.draw.line(surface, (255, 255, 244), (cx - 8, cy - 5), (cx + 7, cy - 5), 1)
        else:
            can = pygame.Rect(cx - 8, cy - 14, 16, 28)
            pygame.draw.rect(surface, (137, 71, 20), can.move(2, 2), border_radius=4)
            pygame.draw.rect(surface, (208, 112, 22), can, border_radius=4)
            pygame.draw.ellipse(surface, (218, 222, 220), (can.left, can.top - 2, can.width, 6))
            pygame.draw.ellipse(surface, (96, 104, 106), (can.left + 2, can.top, can.width - 4, 3))
            pygame.draw.ellipse(surface, (178, 181, 178), (can.left, can.bottom - 3, can.width, 6))
            pygame.draw.rect(surface, (246, 202, 68), (cx - 6, cy - 5, 12, 12), border_radius=2)
            pygame.draw.polygon(surface, (255, 250, 220), (
                (cx + 2, cy - 4), (cx - 2, cy + 2), (cx, cy + 2), (cx - 2, cy + 6),
                (cx + 4, cy - 1), (cx + 1, cy - 1),
            ))

    def _draw_elliot_pizzas(self, cam_x: int, cam_y: int) -> None:
        viewer = self._viewed_survivor()
        for pizza in self.elliot_pizzas:
            center = (pizza.rect.centerx - cam_x, pizza.rect.centery - cam_y)
            distance = math.hypot(
                viewer.rect.centerx - pizza.rect.centerx,
                viewer.rect.centery - pizza.rect.centery,
            )
            highlighted = (
                not self.player_is_killer
                and pizza.highlight_timer > 0.0
                and distance <= settings.ELLIOT_PIZZA_HIGHLIGHT_RANGE
            )
            if highlighted:
                pygame.draw.circle(
                    self.view_surface,
                    (112, 250, 139),
                    center,
                    settings.ELLIOT_PIZZA_SIZE // 2 + 9,
                    2,
                )
            self._draw_item_model(
                self.view_surface,
                "pizza",
                center,
                settings.ELLIOT_PIZZA_SIZE,
            )
            if highlighted:
                timer_label = self.ui_eff.render(
                    f"{math.ceil(pizza.timer)}s",
                    True,
                    (226, 255, 228),
                )
                self.view_surface.blit(
                    timer_label,
                    timer_label.get_rect(midbottom=(center[0], center[1] - 14)),
                )

    def _draw_item_use_action(self, cam_x: int, cam_y: int) -> None:
        kind = self.item_use_kind
        if kind is None or self.player.invisible:
            return
        player = self.player
        facing = -1 if player.aim_dx < -0.01 else 1
        bob = int(math.sin(self.anim_time * 7.0) * 2.0)
        center = (
            player.rect.centerx - cam_x + facing * 13,
            player.rect.centery - cam_y + 7 + bob,
        )
        self._draw_item_model(self.view_surface, kind, center, 30)

        if kind != "medkit":
            return
        ratio = max(0.0, min(
            1.0,
            1.0 - self.item_use_timer / max(0.01, self.item_use_duration),
        ))
        bar_w, bar_h = 78, 8
        bar_x = max(4, min(settings.VIEW_WIDTH - bar_w - 4, player.rect.centerx - cam_x - bar_w // 2))
        bar_y = max(6, player.rect.top - cam_y - 20)
        label = self.ui_user.render("HEALING", True, (245, 245, 240))
        self.view_surface.blit(label, label.get_rect(midbottom=(bar_x + bar_w // 2, bar_y - 2)))
        bar = pygame.Rect(bar_x, bar_y, bar_w, bar_h)
        pygame.draw.rect(self.view_surface, (12, 14, 17), bar, border_radius=4)
        fill = bar.inflate(-2, -2)
        fill.width = int(fill.width * ratio)
        if fill.width > 0:
            pygame.draw.rect(self.view_surface, (83, 211, 132), fill, border_radius=3)
        pygame.draw.rect(self.view_surface, (235, 239, 230), bar, 1, border_radius=4)

    def _draw_item_inventory(self) -> None:
        if self.spectating:
            return
        x, y = 400, settings.SCREEN_HEIGHT - 96
        panel = pygame.Rect(x, y, 270, 66)
        pygame.draw.rect(self.canvas, (8, 10, 14), panel, border_radius=8)
        pygame.draw.rect(self.canvas, (105, 108, 116), panel, 1, border_radius=8)
        for index, (kind, key, label, color) in enumerate((
            ("medkit", "4", "MEDKIT", settings.COLOR_MEDKIT),
            ("cola", "5", "COLA", settings.COLOR_COLA),
        )):
            slot = pygame.Rect(x + 7 + index * 131, y + 7, 126, 52)
            pygame.draw.rect(self.canvas, (25, 28, 35), slot, border_radius=6)
            pygame.draw.rect(self.canvas, color, slot, 1, border_radius=6)
            count = self.item_inventory.get(kind, 0)
            self._draw_item_icon(self.canvas, kind, (slot.left + 20, slot.centery), 16)
            title = f"{key} {label} x{count}"
            self._ui_text(self.ui_user, title, (240, 240, 242), (slot.left + 40, slot.top + 6),
                          "topleft", shadow=False)
            if self.item_use_kind == kind:
                ratio = 1.0 - self.item_use_timer / max(0.01, self.item_use_duration)
                self._ui_text(self.ui_user, f"USING {self.item_use_timer:.1f}s",
                              (255, 220, 150), (slot.centerx, slot.top + 24), "midtop", shadow=False)
                pygame.draw.rect(self.canvas, (55, 58, 66), (slot.left + 10, slot.bottom - 10, slot.width - 20, 4))
                pygame.draw.rect(self.canvas, color,
                                 (slot.left + 10, slot.bottom - 10, int((slot.width - 20) * ratio), 4))
        if self.item_feedback_timer > 0.0 and self.item_feedback:
            color = (255, 190, 130) if self.item_feedback.startswith("Interrupted") else (230, 232, 238)
            self._ui_text(self.ui_user, self.item_feedback, color,
                          (panel.centerx, panel.top - 3), "midbottom", shadow=True)

    def _draw_abilities(self) -> None:
        if self.player_is_killer:
            self._draw_killer_abilities()
            return
        if self.spectating:
            return
        p = self.player
        W, H = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        if p.character_id == "noob":
            items = (
                ("Q", p.character["ability1"], p.ability1_cd, settings.NOOB_COLA_COOLDOWN),
                ("F", p.character["ability2"], p.ability2_cd, settings.NOOB_SLATESKIN_COOLDOWN),
                ("R", p.character["ability3"], p.ability3_cd, settings.NOOB_GHOSTBURGER_COOLDOWN),
            )
        elif p.character_id == "007n7":
            items = (
                ("Q", p.character["ability1"], p.ability1_cd, settings.N7_CLONE_COOLDOWN),
                ("F", p.character["ability2"], p.ability2_cd, settings.N7_C00LGUI_COOLDOWN),
                ("R", f"Inject: {p.clone_mode.title()}", p.ability3_cd, 1.0),
            )
        elif p.character_id == "shedletsky":
            items = (
                ("Q", p.character["ability1"], p.ability1_cd, settings.SHEDLETSKY_SLASH_COOLDOWN),
                ("F", p.character["ability2"], p.ability2_cd, settings.SHEDLETSKY_CHICKEN_COOLDOWN),
            )
        elif p.character_id == "chance":
            items = (
                ("Q", "Coin Flip", p.ability1_cd, settings.CHANCE_COIN_FLIP_COOLDOWN),
                ("F", "One Shot", p.ability2_cd, settings.CHANCE_ONE_SHOT_COOLDOWN),
                ("R", "Reroll", p.ability3_cd, settings.CHANCE_REROLL_COOLDOWN),
                ("V", "Hat Fix", p.ability4_cd, settings.CHANCE_HAT_FIX_COOLDOWN),
            )
        elif p.character_id == "two_time":
            items = (
                ("Q/LMB", "Dagger", p.ability1_cd, settings.TWO_TIME_DAGGER_COOLDOWN),
                ("F", p.character["ability2"], p.ability2_cd, settings.TWO_TIME_CROUCH_COOLDOWN),
                ("Hold R", p.character["ability3"], 0.0, 1.0),
                ("V", p.character["ability4"], p.ability4_cd, settings.TWO_TIME_RITUAL_COOLDOWN),
            )
        elif p.character_id == "builderman":
            items = (
                ("Q", "Sentry", p.ability1_cd, settings.BUILDER_ABILITY_COOLDOWN),
                ("F", "Dispenser", p.ability2_cd, settings.BUILDER_ABILITY_COOLDOWN),
            )
        elif p.character_id == "elliot":
            items = (
                ("Q", "Pizza Throw", p.ability1_cd, settings.ELLIOT_PIZZA_COOLDOWN),
                ("F", "Rush Hour", p.ability2_cd, settings.ELLIOT_RUSH_HOUR_COOLDOWN),
            )
        else:
            items = (
                ("Q", p.character["ability1"], p.ability1_cd, 18.0),
                ("F", p.character["ability2"], p.ability2_cd, 24.0),
            )
            if p.character_id == "guest":
                items += (("Space", "Punch", p.punch_cd, settings.PUNCH_COOLDOWN),)
        r = 31
        cy = H - 60
        cx = W - 14 - r
        for key, name, cd, mx in reversed(items):
            used = p.character_id == "two_time" and name == "Ritual" and p.two_time_ritual_used
            blocked = p.character_id == "chance" and (
                key == "F" and p.chance_gun_broken
                or key == "V" and p.chance_charges < settings.CHANCE_HAT_FIX_CHARGES
            )
            ready = cd <= 0.0 and not used and not blocked
            hot = name == "Punch" and p.parry_timer > 0.0
            rush_ready = (
                p.character_id == "elliot"
                and name == "Rush Hour"
                and p.ability2_cd <= 0.0
                and p.elliot_rush_charges > 0
                and math.hypot(
                    self.enemy.rect.centerx - p.rect.centerx,
                    self.enemy.rect.centery - p.rect.centery,
                ) <= settings.ELLIOT_RUSH_HOUR_RANGE
            )
            pygame.draw.circle(self.canvas, (8, 9, 12), (cx, cy), r)
            self._draw_icon(name, cx, cy - 2, int(r * 0.55), (238, 238, 242) if ready else (96, 98, 108))
            if not ready:                                           # затемнение-«часы» перезарядки
                frac = 1.0 if used else min(1.0, cd / max(0.01, mx))
                pts = [(r, r)]
                steps = max(2, int(48 * frac))
                for i in range(steps + 1):
                    a = -math.pi / 2 + (i / steps) * frac * 2 * math.pi
                    pts.append((r + math.cos(a) * (r - 1), r + math.sin(a) * (r - 1)))
                over = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.polygon(over, (0, 0, 0, 150), pts)
                self.canvas.blit(over, (cx - r, cy - r))
            ring_col = (
                (255, 75, 75) if rush_ready
                else (255, 214, 90) if hot
                else (238, 238, 238) if ready
                else (112, 114, 122)
            )
            ring = self._ring_surface(r, ring_col, 3)
            self.canvas.blit(ring, ring.get_rect(center=(cx, cy)))
            self._ui_text(self.ui_key, key, (240, 240, 240) if ready else (150, 152, 160), (cx, cy - r - 4), "midbottom")
            self._ui_text(self.ui_btn, name, (245, 245, 245) if ready else (170, 172, 180), (cx, cy + r - 6), "midtop")
            if used:
                self._ui_text(self.ui_name, "USED", (235, 235, 235), (cx, cy - 2), "center")
            elif not ready:
                if p.character_id == "chance" and key == "F" and p.chance_gun_broken:
                    num = "FIX"
                elif p.character_id == "chance" and key == "V" and cd <= 0.0:
                    num = f"{p.chance_charges}/3"
                else:
                    num = f"{cd:.0f}" if cd >= 10 else f"{cd:.1f}"
                self._ui_text(self.ui_name, num, (235, 235, 235), (cx, cy - 2), "center")
            elif hot:
                self._ui_text(self.ui_user, "PARRY!", (255, 214, 90), (cx, cy - 2), "center")
            cx -= 2 * r + 20
        if p.character_id == "chance":
            self._ui_text(
                self.ui_eff,
                f"CHARGES {p.chance_charges}/3  |  WEAKNESS {p.chance_weakness_tier}",
                (246, 222, 164),
                (W - 340, H - 153),
                "topleft",
                shadow=True,
            )
            if p.chance_feedback_timer > 0.0 and p.chance_feedback:
                self._ui_text(
                    self.ui_eff,
                    p.chance_feedback,
                    (245, 220, 170),
                    (W - 340, H - 131),
                    "topleft",
                    shadow=True,
                )
        if p.character_id == "elliot":
            rush_range = math.hypot(
                self.enemy.rect.centerx - p.rect.centerx,
                self.enemy.rect.centery - p.rect.centery,
            )
            rush_state = (
                "KILLER NEARBY"
                if rush_range <= settings.ELLIOT_RUSH_HOUR_RANGE
                else "KILLER FAR"
            )
            passive_heal = min(self.repaired, 5) * 2
            self._ui_text(
                self.ui_eff,
                f"RUSH CHARGES {p.elliot_rush_charges}/3  |  ORDER UP +{passive_heal} HEAL  |  {rush_state}",
                (255, 112, 112) if rush_state == "KILLER NEARBY" else (246, 222, 164),
                (W - 470, H - 153),
                "topleft",
                shadow=True,
            )
        if p.character_id == "two_time":
            bar_x, bar_y, bar_w = W - 336, H - 153, 310
            self._ui_text(
                self.ui_eff,
                f"OBLATION {p.two_time_oblation:.0f}%",
                (234, 224, 248),
                (bar_x, bar_y - 20),
                "topleft",
                shadow=True,
            )
            self._ui_bar(
                bar_x,
                bar_y,
                bar_w,
                9,
                p.two_time_oblation / 100.0,
                (224, 202, 255),
                (128, 68, 174),
            )
            if p.ritual_feedback_timer > 0.0 and p.ritual_feedback:
                self._ui_text(
                    self.ui_eff,
                    p.ritual_feedback,
                    (245, 220, 170),
                    (bar_x, bar_y - 38),
                    "topleft",
                    shadow=True,
                )

    def _killer_ability_items(self) -> tuple[tuple[str, str, float, float], ...]:
        enemy = self.enemy
        items = [
            (
                "M1",
                "Basic Attack",
                max(
                    self.killer_m1_cooldown,
                    enemy.slasher_slash_cd if enemy.character_id == "slasher" else 0.0,
                ),
                settings.KILLER_M1_COOLDOWN,
            ),
        ]
        if enemy.character_id == "slasher":
            enraged = enemy.raging_pace_timer > 0.0
            items.extend((
                (
                    "Q", "Gashing Wound", enemy.slasher_gashing_cd,
                    settings.SLASHER_GASHING_ENRAGED_COOLDOWN
                    if enraged else settings.SLASHER_GASHING_COOLDOWN,
                ),
                (
                    "F", "Behead", enemy.slasher_behead_cd,
                    settings.SLASHER_BEHEAD_ENRAGED_COOLDOWN
                    if enraged else settings.SLASHER_BEHEAD_COOLDOWN,
                ),
                ("R", "Raging Pace", enemy.raging_pace_cd, settings.SLASHER_RAGE_COOLDOWN),
            ))
        elif enemy.character_id == "c00lkidd":
            items.extend((
                ("Q", "Corrupt Nature", enemy.c00lkidd_corrupt_cd, settings.C00LKIDD_CORRUPT_COOLDOWN),
                ("F", "TAG", enemy.c00lkidd_tag_cd, settings.C00LKIDD_TAG_COOLDOWN),
                ("R", "Walkspeed Override", enemy.c00lkidd_override_cd, settings.C00LKIDD_OVERRIDE_COOLDOWN),
                ("V", "Pizza Delivery", enemy.c00lkidd_pizza_cd, settings.C00LKIDD_PIZZA_COOLDOWN),
            ))
        elif enemy.character_id == "johndoe":
            items.extend((
                ("Q", "Digital Footprint", self.trap_cd, settings.KILLER_TRAP_COOLDOWN),
                ("F", "Corrupt Energy", self.spike_cd, settings.KILLER_SPIKE_COOLDOWN),
                ("R", "404 Error", self.error_cd, settings.KILLER_ERROR_COOLDOWN),
            ))
        elif enemy.character_id == "1x1":
            items.extend((
                ("Q", "Slash", enemy.onebyone_slash_cd, settings.ONEBYONE_SLASH_COOLDOWN),
                ("F", "Mass Infection", enemy.onebyone_mass_cd, settings.ONEBYONE_MASS_COOLDOWN),
                ("R", "Entanglement", enemy.onebyone_entanglement_cd, settings.ONEBYONE_ENTANGLEMENT_COOLDOWN),
            ))
            can_rejuvenate = bool(
                enemy.onebyone_rejuvenate_charges > 0
                and self.onebyone_corpses
            )
            if can_rejuvenate and enemy.onebyone_rejuvenate_cd <= 0.0:
                items.append((
                    "V", "Rejuvenate", 0.0, settings.ONEBYONE_REJUVENATE_COOLDOWN,
                ))
            elif enemy.onebyone_eye_cd <= 0.0:
                items.append(("V", "Unstable Eye", 0.0, settings.ONEBYONE_EYE_COOLDOWN))
            elif can_rejuvenate:
                cd, cooldown = min(
                    (
                        (enemy.onebyone_rejuvenate_cd, settings.ONEBYONE_REJUVENATE_COOLDOWN),
                        (enemy.onebyone_eye_cd, settings.ONEBYONE_EYE_COOLDOWN),
                    ),
                    key=lambda option: option[0],
                )
                items.append(("V", "Eye / Rejuvenate", cd, cooldown))
            else:
                items.append((
                    "V", "Unstable Eye", enemy.onebyone_eye_cd,
                    settings.ONEBYONE_EYE_COOLDOWN,
                ))
        return tuple(items)

    def _draw_killer_abilities(self) -> None:
        items = self._killer_ability_items()
        r = 31
        cy = settings.SCREEN_HEIGHT - 60
        cx = settings.SCREEN_WIDTH - 14 - r
        for key, name, cooldown, max_cooldown in reversed(items):
            ready = cooldown <= 0.0
            pygame.draw.circle(self.canvas, (8, 9, 12), (cx, cy), r)
            self._draw_icon(
                name,
                cx,
                cy - 2,
                int(r * 0.55),
                (238, 238, 242) if ready else (96, 98, 108),
            )
            if not ready:
                frac = min(1.0, cooldown / max(0.01, max_cooldown))
                points = [(r, r)]
                steps = max(2, int(48 * frac))
                for index in range(steps + 1):
                    angle = -math.pi / 2 + (index / steps) * frac * 2 * math.pi
                    points.append((
                        r + math.cos(angle) * (r - 1),
                        r + math.sin(angle) * (r - 1),
                    ))
                overlay = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                pygame.draw.polygon(overlay, (0, 0, 0, 150), points)
                self.canvas.blit(overlay, (cx - r, cy - r))
            ring = self._ring_surface(r, (238, 238, 238) if ready else (112, 114, 122), 3)
            self.canvas.blit(ring, ring.get_rect(center=(cx, cy)))
            self._ui_text(
                self.ui_key,
                key,
                (240, 240, 240) if ready else (150, 152, 160),
                (cx, cy - r - 4),
                "midbottom",
            )
            self._ui_text(
                self.ui_btn,
                name,
                (245, 245, 245) if ready else (170, 172, 180),
                (cx, cy + r - 6),
                "midtop",
            )
            if not ready:
                value = f"{cooldown:.0f}" if cooldown >= 10 else f"{cooldown:.1f}"
                self._ui_text(self.ui_name, value, (235, 235, 235), (cx, cy - 2), "center")
            cx -= 2 * r + 20

    def _draw_dex_marker(self, cam_x: int, cam_y: int) -> None:
        if self.player.character_id != "007n7" or self.player.hp <= 0.0:
            return
        point = self.player.coolgui_destination or self._dex_spawn_point(self.player)
        dx = point[0] - cam_x
        dy = point[1] - cam_y
        margin = 18
        x = max(margin, min(settings.VIEW_WIDTH - margin, dx))
        y = max(margin, min(settings.VIEW_HEIGHT - margin, dy))
        color = (180, 225, 255)
        pygame.draw.circle(self.view_surface, (18, 30, 48), (x, y), 13)
        pygame.draw.circle(self.view_surface, color, (x, y), 10, 2)
        pygame.draw.line(self.view_surface, color, (x - 6, y), (x + 6, y), 2)
        pygame.draw.line(self.view_surface, color, (x, y - 6), (x, y + 6), 2)
        label = self.ui_name.render("DEX", True, color)
        self.view_surface.blit(label, label.get_rect(midtop=(x, y + 12)))

    def _draw_two_time_ritual(self, cam_x: int, cam_y: int) -> None:
        player = self.player
        if player.character_id != "two_time":
            return
        if player.ritual_channel_active:
            center = (
                player.rect.centerx - cam_x,
                player.rect.centery - cam_y,
            )
            pygame.draw.circle(self.view_surface, (154, 96, 220), center, 26, 3)
            progress = 1.0 - player.ritual_channel_timer / settings.TWO_TIME_RITUAL_WINDUP
            pygame.draw.arc(
                self.view_surface,
                (234, 210, 255),
                (center[0] - 31, center[1] - 31, 62, 62),
                -math.pi / 2,
                -math.pi / 2 + math.tau * max(0.0, min(1.0, progress)),
                4,
            )
        ritual = player.two_time_ritual_position
        if ritual is None:
            return
        distance = math.hypot(
            player.rect.centerx - ritual[0],
            player.rect.centery - ritual[1],
        )
        if distance > settings.TWO_TIME_RITUAL_RANGE and player.ritual_reveal_timer <= 0.0:
            return
        x, y = ritual[0] - cam_x, ritual[1] - cam_y
        offscreen = not (0 <= x < settings.VIEW_WIDTH and 0 <= y < settings.VIEW_HEIGHT)
        if offscreen and player.ritual_reveal_timer > 0.0:
            dx = x - settings.VIEW_WIDTH / 2
            dy = y - settings.VIEW_HEIGHT / 2
            length = math.hypot(dx, dy) or 1.0
            marker_x = int(max(18, min(settings.VIEW_WIDTH - 18, settings.VIEW_WIDTH / 2 + dx / length * 270)))
            marker_y = int(max(18, min(settings.VIEW_HEIGHT - 18, settings.VIEW_HEIGHT / 2 + dy / length * 190)))
            angle = math.atan2(dy, dx)
            tip = (marker_x + int(math.cos(angle) * 11), marker_y + int(math.sin(angle) * 11))
            base = (marker_x - int(math.cos(angle) * 8), marker_y - int(math.sin(angle) * 8))
            side = (int(-math.sin(angle) * 7), int(math.cos(angle) * 7))
            pygame.draw.polygon(
                self.view_surface,
                (226, 190, 255),
                (tip, (base[0] + side[0], base[1] + side[1]), (base[0] - side[0], base[1] - side[1])),
            )
            x, y = marker_x, marker_y
        oblation = player.two_time_oblation / 100.0
        pulse = int(2 * (1.0 + math.sin(self.anim_time * (4.0 + oblation * 5.0))))
        radius = 17 + int(oblation * 7) + pulse
        color = (
            154 + int(oblation * 80),
            96 + int(oblation * 120),
            204 + int(oblation * 51),
        )
        pygame.draw.circle(self.view_surface, (60, 34, 82), (x, y), radius + 3)
        pygame.draw.circle(self.view_surface, color, (x, y), radius, 3)
        pygame.draw.circle(self.view_surface, (234, 216, 255), (x, y), 7, 2)
        pygame.draw.line(self.view_surface, (234, 216, 255), (x - 5, y), (x + 5, y), 2)
        pygame.draw.line(self.view_surface, (234, 216, 255), (x, y - 5), (x, y + 5), 2)
        if player.ritual_reveal_timer > 0.0:
            label = self.ui_name.render("RITUAL", True, (242, 222, 255))
            self.view_surface.blit(label, label.get_rect(midbottom=(x, y - 22)))

    def _draw_lms_killer_marker(self, cam_x: int, cam_y: int) -> None:
        if (
            not self.lms_active
            or self.spectating
            or self.lms_reveal_timer <= 0.0
            or self.lms_killer_reveal_pos is None
        ):
            return
        x = self.lms_killer_reveal_pos[0] - cam_x
        y = self.lms_killer_reveal_pos[1] - cam_y
        margin = 30
        x = max(margin, min(settings.VIEW_WIDTH - margin, x))
        y = max(margin, min(settings.VIEW_HEIGHT - margin, y))
        color = (255, 105, 90)
        pygame.draw.circle(self.view_surface, (36, 14, 16), (x, y), 16)
        pygame.draw.circle(self.view_surface, color, (x, y), 12, 3)
        label = self.ui_name.render("KILLER", True, color)
        self.view_surface.blit(label, label.get_rect(midtop=(x, y + 16)))

    def _draw_skillcheck(self) -> None:
        if self.skillcheck_generator is None:
            return
        panel, left, right = self._skillcheck_layout()
        pygame.draw.rect(self.canvas, (10, 12, 17), panel, border_radius=12)
        pygame.draw.rect(self.canvas, (196, 198, 205), panel, 2, border_radius=12)
        self._ui_text(self.ui_title, "GENERATOR SKILL CHECK", (245, 245, 245),
                      (panel.centerx, panel.top + 20), "midtop")
        self._ui_text(self.ui_sub, "Connect each wire to the matching color",
                      (190, 195, 205), (panel.centerx, panel.top + 70), "midtop")
        colors = {
            "red": (232, 73, 82),
            "blue": (70, 135, 235),
            "yellow": (242, 195, 62),
            "green": (73, 194, 112),
        }
        for color in self.skillcheck_connections:
            pygame.draw.line(self.canvas, colors[color], left[color], right[color], 5)
        for color, point in left.items():
            radius = 15 if self.skillcheck_selected == color else 12
            pygame.draw.circle(self.canvas, colors[color], point, radius)
            pygame.draw.circle(self.canvas, (245, 245, 245), point, radius, 2)
        for color, point in right.items():
            pygame.draw.circle(self.canvas, colors[color], point, 12)
            pygame.draw.circle(self.canvas, (245, 245, 245), point, 12, 2)
        self._ui_text(self.ui_name, self.skillcheck_status, (240, 240, 240),
                      (panel.centerx, panel.bottom - 42), "center")

    def _build_generator_sprite(self, done: bool) -> pygame.Surface:
        """Портативный генератор как в Forsaken: стальная рама, красная подушка сверху,
        цветные провода, колесо справа. Рисуется в 4x и сжимается — получается гладко."""
        k = 4
        w, h = 56 * k, 41 * k
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        rnd = random.Random(3)

        def P(v: float) -> int:
            return int(v * k)

        steel, steel_hi, steel_dk = (88, 122, 158), (150, 186, 214), (46, 66, 92)

        def tube(a, b, width=2.2):
            pygame.draw.line(s, steel_dk, (P(a[0]), P(a[1])), (P(b[0]), P(b[1])), P(width + 0.6))
            pygame.draw.line(s, steel, (P(a[0]), P(a[1])), (P(b[0]), P(b[1])), P(width))
            pygame.draw.line(s, steel_hi, (P(a[0]), P(a[1]) - 2), (P(b[0]), P(b[1]) - 2), max(1, P(0.6)))

        # рамка-ручки по бокам
        tube((3.0, 29.0), (3.0, 11.0))
        tube((3.0, 11.0), (6.0, 8.0))
        tube((6.0, 8.0), (11.0, 8.0))
        tube((52.0, 29.0), (52.0, 11.0))
        tube((52.0, 11.0), (49.0, 8.0))
        tube((49.0, 8.0), (44.0, 8.0))

        # тёмный нижний корпус
        pygame.draw.rect(s, (20, 26, 40), (P(7), P(23), P(41), P(13)), border_radius=P(1.5))
        # боковые панели с цветными проводами
        for x0 in (9.0, 40.0):
            pygame.draw.rect(s, (56, 66, 88), (P(x0), P(26), P(6.5), P(9)), border_radius=P(0.8))
            pygame.draw.rect(s, (30, 36, 52), (P(x0), P(26), P(6.5), P(9)), P(0.3), border_radius=P(0.8))
        for (cx, cy, col, flip) in ((12.2, 29.5, (110, 200, 90), 1), (12.2, 31.5, (150, 80, 190), 1),
                                    (12.2, 33.4, (210, 70, 80), 1), (43.0, 29.5, (110, 200, 90), -1),
                                    (43.0, 31.5, (150, 80, 190), -1), (43.0, 33.4, (210, 70, 80), -1)):
            rect = (P(cx - 2.8), P(cy - 1.5), P(5.6), P(3.0))
            pygame.draw.arc(s, col, rect, math.pi if flip > 0 else 0.0, 2 * math.pi if flip > 0 else math.pi, P(0.45))
        # центральный блок разноцветных проводов
        pygame.draw.rect(s, (14, 18, 30), (P(17), P(26), P(21), P(10)))
        palette = ((200, 60, 70), (60, 90, 200), (230, 150, 50), (130, 70, 160), (60, 170, 200), (80, 60, 120),
                   (200, 90, 60), (50, 70, 150))
        x = 17.3
        while x < 37.5:
            col = rnd.choice(palette)
            wd = rnd.uniform(0.6, 1.1)
            pygame.draw.rect(s, col, (P(x), P(26.4), P(wd), P(9.2)))
            x += wd + 0.12
        pygame.draw.rect(s, (8, 10, 18), (P(17), P(26), P(21), P(10)), P(0.4))

        # верхняя синяя панель с вентиляцией и выключателем
        pygame.draw.rect(s, (66, 92, 126), (P(6), P(14), P(43), P(11)), border_radius=P(1.2))
        pygame.draw.rect(s, (130, 160, 190), (P(6), P(14), P(43), P(11)), P(0.4), border_radius=P(1.2))
        pygame.draw.rect(s, (22, 34, 58), (P(14), P(16.5), P(33), P(6.0)))
        pygame.draw.rect(s, (90, 120, 150), (P(14), P(16.5), P(33), P(6.0)), P(0.35))
        glow = (90, 230, 130) if done else (200, 40, 52)
        pygame.draw.rect(s, (230, 235, 240), (P(8.0), P(16.0), P(3.2), P(5.2)), border_radius=P(0.4))
        pygame.draw.rect(s, glow, (P(8.5), P(16.6), P(2.2), P(4.0)), border_radius=P(0.3))
        if done:                                                    # заведённый генератор слабо светится
            pygame.draw.rect(s, (60, 170, 110), (P(15), P(18.6), P(31), P(1.6)))

        # красная ворсистая подушка сверху
        pygame.draw.rect(s, (122, 54, 70), (P(11), P(7), P(33), P(8)), border_radius=P(1.8))
        for _ in range(170):
            x0 = rnd.uniform(11.8, 43.2)
            y0 = rnd.uniform(7.6, 14.4)
            shade = rnd.choice(((150, 72, 92), (96, 38, 56), (170, 90, 108)))
            pygame.draw.line(s, shade, (P(x0), P(y0)), (P(x0 + rnd.uniform(-0.4, 0.4)), P(y0 + 1.2)), max(1, P(0.18)))
        pygame.draw.rect(s, (80, 30, 46), (P(11), P(7), P(33), P(8)), P(0.35), border_radius=P(1.8))

        # нижняя труба рамы спереди
        tube((3.0, 29.0), (3.0, 36.5))
        tube((3.0, 36.5), (46.0, 36.5))
        tube((8.0, 36.5), (8.0, 40.0), 1.6)                         # опора слева
        # колесо справа
        pygame.draw.circle(s, (10, 10, 14), (P(46.5), P(32.0)), P(8.0))
        pygame.draw.circle(s, (34, 36, 44), (P(46.5), P(32.0)), P(6.4))
        pygame.draw.circle(s, (112, 128, 146), (P(46.5), P(32.0)), P(3.2))
        pygame.draw.circle(s, (170, 188, 206), (P(45.8), P(31.2)), P(1.2))
        return pygame.transform.smoothscale(s, (56, 41))

    def _draw_generator(self, gen: "GeneratorNode", cam_x: int, cam_y: int) -> None:
        body = gen.rect.move(-cam_x, -cam_y)
        sprite = self._gen_sprites.get(gen.done)
        if sprite is None:
            sprite = self._gen_sprites[gen.done] = self._build_generator_sprite(gen.done)
        pygame.draw.ellipse(self.view_surface, settings.COLOR_SHADOW, (body.centerx - 25, body.bottom - 6, 50, 11))
        self.view_surface.blit(sprite, (body.centerx - sprite.get_width() // 2, body.bottom - sprite.get_height() + 3))

    def _draw_overlay(self, lines: list[tuple[str, bool]]) -> None:
        overlay = self.overlay_surface
        overlay.fill((0, 0, 0, 180))
        self.canvas.blit(overlay, (0, 0))

        cx = settings.SCREEN_WIDTH // 2
        y = settings.SCREEN_HEIGHT // 2 - 22 * len(lines)
        for text, big in lines:
            surf = (self.big_font if big else self.font).render(text, True, settings.COLOR_HUD_TEXT)
            self.canvas.blit(surf, surf.get_rect(center=(cx, y)))
            y += 50 if big else 34

    # ---------------- Загрузочный экран и лобби ----------------
    LOADING_TIME = 6.0
    LOBBY_TIME = 15.0
    LOBBY_FLOOR = ((40, 110), (920, 110), (920, 604), (40, 604))
    LOBBY_PROPS = (  # вид, x, y, ширина, высота: всё непроходимое
        ("fireplace", 40, 250, 66, 150), ("shelf", 150, 110, 200, 40), ("armchair", 190, 215, 66, 66),
        ("armchair", 190, 380, 66, 66), ("table", 300, 285, 70, 100), ("sofa", 410, 260, 60, 150),
        ("record", 620, 150, 90, 46), ("stairs", 740, 110, 180, 210), ("sofa", 780, 420, 60, 120),
        ("plant", 60, 540, 46, 46), ("plant", 870, 550, 40, 40),
    )
    LOBBY_WALLS = tuple(p[1:] for p in LOBBY_PROPS)

    def _open_lobby(self) -> None:
        self.menu_open = True
        self.game_over = False
        self.paused = False
        self.mode = "CLASSIC"
        self.lobby_timer = self.LOBBY_TIME
        self.inventory_open = False
        self.lobby_pos = pygame.Vector2(560, 480)
        self.music.stop()
        self.ambient_music.stop()

    def _start_match(self) -> None:
        self.menu_open = False
        self.map_index = (self.map_choice if self.map_choice >= 0
                          else random.randrange(len(settings.MAP_ROSTER)))
        self.reset()

    def _update_lobby(self, dt: float) -> None:
        if self.loading_timer > 0:
            self.loading_timer -= dt
            return
        if self.inventory_open:
            return
        self.lobby_timer -= dt
        if self.lobby_timer <= 0:
            self._start_match()
            return
        keys = pygame.key.get_pressed()
        move = pygame.Vector2(
            (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT]),
            (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP]),
        )
        if not move.length_squared():
            return
        move.scale_to_length(210 * dt)
        for axis in (0, 1):
            pos = pygame.Vector2(self.lobby_pos)
            pos[axis] += move[axis]
            feet = pygame.Rect(0, 0, 24, 24)
            feet.center = (round(pos.x), round(pos.y))
            if feet.collidelist(self.LOBBY_WALLS) < 0 and self._on_lobby_floor(pos):
                self.lobby_pos = pos

    def _on_lobby_floor(self, p) -> bool:
        inside = False
        points = self.LOBBY_FLOOR
        for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]):
            if (y1 > p.y) != (y2 > p.y) and p.x < x1 + (p.y - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
        return inside

    @staticmethod
    def _inventory_button() -> pygame.Rect:
        return pygame.Rect(16, 280, 96, 80)

    @staticmethod
    def _inventory_slot(row: int, index: int) -> pygame.Rect:
        return pygame.Rect(150 + (index % 4) * 168, (150 if row == 0 else 390) + (index // 4) * 68, 156, 58)

    def _handle_menu_click(self, point: tuple[int, int]) -> None:
        if self.loading_timer > 0:
            return
        if self._inventory_button().collidepoint(point):
            self.inventory_open = not self.inventory_open
            return
        if not self.inventory_open:
            return
        if pygame.Rect(790, 76, 40, 36).collidepoint(point):
            self.inventory_open = False
        for step, x in ((-1, 250), (1, 690)):
            if pygame.Rect(x, 500, 40, 40).collidepoint(point):
                total = len(settings.MAP_ROSTER) + 1
                self.map_choice = (self.map_choice + 1 + step) % total - 1
        for row, (roster, name) in enumerate((
            (settings.SURVIVOR_ROSTER, "survivor_index"), (settings.KILLER_ROSTER, "killer_index"),
        )):
            for i in range(len(roster)):
                if self._inventory_slot(row, i).collidepoint(point):
                    setattr(self, name, i)

    def _build_lobby_surface(self) -> pygame.Surface:
        s = pygame.Surface((960, 640))
        rnd = random.Random(12)

        def box(color, rect, radius=8, width=0):
            pygame.draw.rect(s, color, rect, width, border_radius=radius)

        for y in range(0, 640, 22):  # доски пола
            x = -rnd.randrange(150)
            while x < 960:
                length, tone = rnd.randint(100, 190), rnd.randint(-8, 8)
                box((100 + tone, 72 + tone, 50 + tone), (x, y, length - 2, 20), 2)
                x += length
        for y in range(0, 110, 22):  # бревенчатые стены
            box((82, 55, 36), (0, y, 960, 21), 10)
            box((112, 78, 50), (6, y + 3, 948, 4), 2)
        for x in (0, 920, ):
            box((66, 44, 30), (x, 0, 40, 640), 4)
        box((66, 44, 30), (0, 604, 960, 36), 4)
        box((48, 30, 20), (470, 26, 90, 92), 6)  # дверь
        box((150, 110, 70), (478, 34, 74, 80), 4, 3)
        pygame.draw.circle(s, (232, 200, 110), (542, 76), 6)
        box((196, 186, 164), (150, 190, 350, 290), 14)  # ковры
        box((138, 62, 52), (164, 204, 322, 262), 10, 5)
        pygame.draw.circle(s, (86, 106, 120), (810, 480), 100)

        for kind, x, y, w, h in self.LOBBY_PROPS:
            r = pygame.Rect(x, y, w, h)
            box((38, 27, 22), r.move(7, 9), 12)  # тень
            if kind == "fireplace":
                box((74, 72, 76), r, 6)
                for _ in range(45):
                    pygame.draw.circle(s, rnd.choice(((104, 100, 102), (88, 86, 90), (120, 114, 110))),
                                       (rnd.randint(x + 8, x + w - 20), rnd.randint(y + 8, y + h - 8)), 9)
                box((28, 18, 14), (x + 38, y + 40, 28, 70))
                for dy, rad in ((58, 11), (76, 14), (94, 9)):
                    pygame.draw.circle(s, (240, 120, 30), (x + 52, y + dy), rad)
                    pygame.draw.circle(s, (255, 214, 90), (x + 52, y + dy), rad // 2)
            elif kind == "shelf":
                box((70, 44, 28), r, 3)
                for bx in range(x + 8, x + w - 10, 9):
                    box(rnd.choice(((158, 62, 52), (62, 92, 124), (128, 116, 62), (84, 112, 76))),
                        (bx, y + rnd.randint(5, 10), 7, 27), 1)
            elif kind in ("armchair", "sofa"):
                box((48, 48, 54), r, 14)
                seat = r.inflate(-20, -16)
                box((206, 201, 192) if kind == "armchair" else (122, 112, 102), seat)
                if kind == "sofa":
                    pygame.draw.line(s, (60, 54, 50), (seat.left, seat.centery), (seat.right, seat.centery), 3)
            elif kind in ("table", "record"):
                box((70, 46, 30), r, 8)
                box((128, 88, 56), r.inflate(-10, -10), 5)
                if kind == "table":
                    box((232, 226, 208), (x + 22, y + 34, 26, 34), 2)
                else:
                    pygame.draw.circle(s, (24, 22, 26), r.center, 17)
                    pygame.draw.circle(s, (190, 60, 60), r.center, 5)
            elif kind == "stairs":
                for i in range(10):
                    step = (x, y + i * h // 10, w, h // 10)
                    box((142 - i * 8, 102 - i * 6, 68 - i * 4), step, 0)
                    box((50, 32, 22), step, 0, 2)
                box((46, 30, 20), (x, y, 10, h), 2)
            else:  # растение
                pygame.draw.circle(s, (120, 70, 46), r.center, w // 2)
                for dx, dy in ((-8, -4), (9, -8), (2, 9), (0, 0)):
                    pygame.draw.circle(s, (58, 108, 62), (r.centerx + dx, r.centery + dy), w // 3)

        dark = pygame.Surface((960, 640))  # полумрак и свет ламп
        dark.fill((96, 90, 100))
        for x, y, radius in ((130, 325, 210), (330, 330, 230), (515, 130, 130), (665, 175, 150), (600, 480, 220), (850, 300, 150)):
            glow = pygame.Surface((radius * 2, radius * 2))
            for n in range(12):
                glow.fill((0, 0, 0))
                pygame.draw.circle(glow, (13, 11, 8), (radius, radius), radius - n * radius // 13)
                dark.blit(glow, (x - radius, y - radius), special_flags=pygame.BLEND_RGB_ADD)
        s.blit(dark, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        return s

    def _build_loading_surface(self) -> pygame.Surface:
        surface = pygame.Surface((960, 640))
        path = settings.IMAGES_DIR / "loading.png"
        if not path.is_file():
            raise FileNotFoundError(f"Loading image is missing: {path}")
        art = pygame.image.load(str(path)).convert()
        # рисунок 16:9 вписывается по ширине, сверху и снизу остаётся чёрный фон
        height = round(960 * art.get_height() / art.get_width())
        surface.blit(pygame.transform.smoothscale(art, (960, height)), (0, (640 - height) // 2))
        return surface

    def _draw_loading(self) -> None:
        if self._loading_image is None:
            self._loading_image = self._build_loading_surface()
            self._percent_font = pygame.font.SysFont("georgia,timesnewroman", 56)
        self.canvas.blit(self._loading_image, (0, 0))
        percent = int(100 * (1 - max(0.0, self.loading_timer) / self.LOADING_TIME))
        self._ui_text(self._percent_font, f"{percent}%", (255, 255, 255), (24, 620), "bottomleft")

    def _draw_menu(self) -> None:
        if self.loading_timer > 0:
            self._draw_loading()
            self._present_canvas()
            return
        self.canvas.blit(self._lobby_surface, (0, 0))
        avatar = Player(0, 0, settings.SURVIVOR_ROSTER[self.survivor_index]["id"])
        avatar.rect.center = (round(self.lobby_pos.x), round(self.lobby_pos.y))
        avatar.pos_x, avatar.pos_y = avatar.rect.x, avatar.rect.y
        avatar.draw(self.canvas)

        pygame.draw.rect(self.canvas, (10, 9, 10), (390, 0, 180, 58), border_radius=14)
        self._ui_text(self.small_font, "Round starts in", (235, 230, 220), (480, 8), "midtop")
        left = max(0, math.ceil(self.lobby_timer))
        self._ui_text(self.big_font, f"0:{left:02d}", (255, 255, 255), (480, 27), "midtop")

        button = self._inventory_button()
        pygame.draw.rect(self.canvas, (16, 14, 14), button, border_radius=8)
        pygame.draw.rect(self.canvas, (220, 215, 200), button, 2, border_radius=8)
        pygame.draw.rect(self.canvas, (220, 215, 200), (46, 298, 36, 32), 3, border_radius=8)
        pygame.draw.arc(self.canvas, (220, 215, 200), (54, 288, 20, 22), 0, math.pi, 3)
        self._ui_text(self.small_font, "Inventory", (240, 236, 225), (64, 340), "midtop")

        if self.inventory_open:
            panel = pygame.Rect(130, 70, 710, 500)
            pygame.draw.rect(self.canvas, (18, 15, 15), panel, border_radius=12)
            pygame.draw.rect(self.canvas, (220, 215, 200), panel, 2, border_radius=12)
            self._ui_text(self.font, "X", (255, 255, 255), (810, 94), "center")
            for row, (title, roster, chosen) in enumerate((
                ("SURVIVOR", settings.SURVIVOR_ROSTER, self.survivor_index),
                ("KILLER", settings.KILLER_ROSTER, self.killer_index),
            )):
                self._ui_text(self.font, title, (240, 236, 225), (150, 120 if row == 0 else 360))
                for i, item in enumerate(roster):
                    slot = self._inventory_slot(row, i)
                    pygame.draw.rect(self.canvas, (38, 33, 31), slot, border_radius=8)
                    pygame.draw.rect(self.canvas, item["accent"] if i == chosen else (80, 72, 66),
                                     slot, 4 if i == chosen else 1, border_radius=8)
                    image = self._render_image(item["id"], 50) if row == 0 else None
                    if image is None:
                        self._ui_text(self.font, item["name"], (245, 242, 235), slot.center, "center")
                    else:
                        self.canvas.blit(image, (slot.x + 4, slot.y + 4))
                        self._ui_text(self.small_font, item["name"], (245, 242, 235),
                                      (slot.x + 104, slot.centery), "center")
        if self.inventory_open:
            title = settings.MAP_ROSTER[self.map_choice]["name"] if self.map_choice >= 0 else "Random"
            self._ui_text(self.font, "MAP", (240, 236, 225), (150, 511))
            self._ui_text(self.font, title, (255, 255, 255), (490, 520), "center")
            for symbol, x in (("<", 270), (">", 710)):
                self._ui_text(self.big_font, symbol, (255, 255, 255), (x, 520), "center")
        self._present_canvas()

    def _draw_attack_hitboxes(self, cam_x: int, cam_y: int) -> None:
        overlay = self.hitbox_surface
        overlay.fill((0, 0, 0, 0))
        fill = (255, 28, 43, 62)
        edge = (255, 74, 86, 220)

        def screen_point(point: tuple[float, float]) -> tuple[int, int]:
            return round(point[0] - cam_x), round(point[1] - cam_y)

        def rect_hitbox(rect: pygame.Rect) -> None:
            local = rect.move(-cam_x, -cam_y)
            pygame.draw.rect(overlay, fill, local, border_radius=4)
            pygame.draw.rect(overlay, edge, local, 2, border_radius=4)

        def oriented_box_hitbox(
            center: tuple[float, float],
            direction: tuple[float, float],
            length: float,
            width: float,
            start: float = 6.0,
        ) -> None:
            magnitude = math.hypot(*direction)
            if magnitude <= 0.0:
                return
            dx, dy = direction[0] / magnitude, direction[1] / magnitude
            px, py = -dy * width / 2.0, dx * width / 2.0
            first = (center[0] + dx * start, center[1] + dy * start)
            last = (center[0] + dx * (start + length), center[1] + dy * (start + length))
            points = [
                screen_point((first[0] - px, first[1] - py)),
                screen_point((last[0] - px, last[1] - py)),
                screen_point((last[0] + px, last[1] + py)),
                screen_point((first[0] + px, first[1] + py)),
            ]
            pygame.draw.polygon(overlay, fill, points)
            pygame.draw.polygon(overlay, edge, points, 2)

        def square_hitbox(
            center: tuple[float, float],
            size: float,
            direction: tuple[float, float] | None = None,
        ) -> None:
            if direction is not None:
                oriented_box_hitbox(center, direction, size, size, start=0.0)
                return
            px, py = screen_point(center)
            rect = pygame.Rect(0, 0, max(1, round(size)), max(1, round(size)))
            rect.center = (px, py)
            pygame.draw.rect(overlay, fill, rect, border_radius=4)
            pygame.draw.rect(overlay, edge, rect, 2, border_radius=4)

        def sector_hitbox(
            center: tuple[float, float],
            direction: tuple[float, float],
            radius: float,
            min_dot: float,
        ) -> None:
            width = max(32.0, radius * (1.0 - min_dot))
            oriented_box_hitbox(center, direction, radius, width)

        def strip_hitbox(
            center: tuple[float, float],
            direction: tuple[float, float],
            length: float,
            half_width: float,
        ) -> None:
            oriented_box_hitbox(center, direction, length, half_width * 2.0)

        enemy = self.enemy
        enemy_center = enemy.rect.center
        if self.player_is_killer and self.killer_m1_timer > 0.0:
            oriented_box_hitbox(
                enemy_center,
                self.killer_m1_direction,
                settings.KILLER_M1_RANGE,
                settings.KILLER_M1_WIDTH,
            )
        if enemy.character_id == "slasher" and enemy.slasher_attack_timer > 0.0:
            if enemy.slasher_attack_kind == "gashing":
                oriented_box_hitbox(
                    enemy_center,
                    (enemy.dir_x, enemy.dir_y),
                    settings.SLASHER_GASHING_RANGE,
                    58.0,
                )
            elif enemy.slasher_attack_kind == "behead":
                oriented_box_hitbox(
                    enemy_center,
                    (enemy.dir_x, enemy.dir_y),
                    settings.SLASHER_BEHEAD_RANGE,
                    72.0,
                )
            else:
                oriented_box_hitbox(
                    enemy_center,
                    (enemy.dir_x, enemy.dir_y),
                    settings.KILLER_M1_RANGE,
                    settings.KILLER_M1_WIDTH,
                )

        if enemy.character_id == "1x1":
            windup = enemy.onebyone_windup_kind
            if windup == "slash":
                sector_hitbox(enemy_center, enemy.onebyone_aim_direction, settings.ONEBYONE_SLASH_RANGE, 0.35)
            elif windup == "mass":
                square_hitbox(
                    enemy_center,
                    settings.ONEBYONE_MASS_CLOSE_RANGE * 2.0,
                    enemy.onebyone_aim_direction,
                )
            elif windup == "entanglement":
                strip_hitbox(enemy_center, enemy.onebyone_aim_direction, settings.ONEBYONE_ENTANGLEMENT_RANGE, 10.0)
            if enemy.onebyone_attack_timer > 0.0:
                if enemy.onebyone_attack_kind == "slash":
                    sector_hitbox(enemy_center, enemy.onebyone_aim_direction, settings.ONEBYONE_SLASH_RANGE, 0.35)
                elif enemy.onebyone_attack_kind == "mass":
                    square_hitbox(
                        enemy_center,
                        settings.ONEBYONE_MASS_CLOSE_RANGE * 2.0,
                        enemy.onebyone_aim_direction,
                    )
                elif enemy.onebyone_attack_kind == "eye":
                    for survivor in self._living_survivors():
                        rect_hitbox(survivor.rect)

        if enemy.character_id == "c00lkidd":
            if enemy.c00lkidd_tag_windup > 0.0 or enemy.c00lkidd_tag_active > 0.0:
                strip_hitbox(enemy_center, enemy.c00lkidd_tag_direction, settings.C00LKIDD_TAG_RANGE, 22.0)
            if enemy.c00lkidd_override_charge > 0.0 or enemy.c00lkidd_override_windup > 0.0:
                strip_hitbox(
                    enemy_center,
                    enemy.c00lkidd_dash_direction,
                    settings.C00LKIDD_OVERRIDE_SPEED * settings.C00LKIDD_OVERRIDE_DURATION,
                    enemy.rect.width / 2.0,
                )
            elif enemy.c00lkidd_dash_timer > 0.0:
                oriented_box_hitbox(
                    enemy_center,
                    enemy.c00lkidd_dash_direction,
                    settings.KILLER_SIZE * 1.5,
                    settings.KILLER_SIZE,
                )

        for spike in self.spikes:
            rect_hitbox(spike)
        for trap in self.traps:
            square_hitbox((trap.x, trap.y), (trap.radius + 14.0) * 2.0)
        for projectile in self.onebyone_projectiles:
            square_hitbox((projectile.x, projectile.y), projectile.radius * 2.0)
        for projectile in self.c00lkidd_projectiles:
            rect_hitbox(pygame.Rect(round(projectile.x - 8), round(projectile.y - 8), 16, 16))

        for minion in self.onebyone_minions:
            if minion.target is not None and minion.attack_timer > 0.0:
                square_hitbox(minion.rect.center, 32.0, minion.direction)
        for minion in self.pizza_delivery_bots:
            if minion.target is not None and math.hypot(
                minion.target.rect.centerx - minion.rect.centerx,
                minion.target.rect.centery - minion.rect.centery,
            ) <= settings.C00LKIDD_PIZZA_RANGE:
                square_hitbox(
                    minion.rect.center,
                    settings.C00LKIDD_PIZZA_RANGE * 2.0,
                    minion.direction,
                )

        for survivor in self._living_survivors():
            center = survivor.rect.center
            if survivor.charging:
                oriented_box_hitbox(
                    center,
                    (survivor.charge_dx, survivor.charge_dy),
                    settings.PUNCH_RANGE,
                    settings.PLAYER_SIZE + 12.0,
                )
            if survivor.punch_attack_timer > 0.0:
                sector_hitbox(center, (survivor.aim_dx, survivor.aim_dy), settings.PUNCH_RANGE, 0.2)
            if survivor.dagger_attack_timer > 0.0 or survivor.dagger_windup_active:
                sector_hitbox(center, survivor.dagger_direction, settings.TWO_TIME_DAGGER_RANGE, 0.2)
            if survivor.shedletsky_slash_windup_timer > 0.0 or survivor.shedletsky_slash_active_timer > 0.0:
                sector_hitbox(
                    center,
                    survivor.shedletsky_slash_direction,
                    settings.SHEDLETSKY_SLASH_RANGE,
                    settings.SHEDLETSKY_SLASH_ARC_COS,
                )
            if survivor.chance_shot_pending or survivor.chance_shot_visual_timer > 0.0:
                oriented_box_hitbox(
                    center,
                    (survivor.aim_dx, survivor.aim_dy),
                    settings.CHANCE_ONE_SHOT_RANGE,
                    44.0,
                )
            if survivor.chance_explosion_timer > 0.0:
                size = settings.CHANCE_EXPLOSION_SIZE
                rect_hitbox(pygame.Rect(center[0] - size // 2, center[1] - size // 2, size, size))

        self.view_surface.blit(overlay, (0, 0))

    def draw(self) -> None:
        if self.menu_open:
            self._draw_menu()
            return
        cam_x = int(round(self.cam_x))
        cam_y = int(round(self.cam_y))

        self.view_surface.blit(
            self.world_surface,
            (0, 0),
            area=pygame.Rect(cam_x, cam_y, settings.VIEW_WIDTH, settings.VIEW_HEIGHT),
        )

        pulse = 0.85 + 0.15 * math.sin(self.anim_time * 6.0)

        for node in self.trail:
            pygame.draw.circle(self.view_surface, settings.COLOR_CORRUPT_TRAIL, (int(node.x) - cam_x, int(node.y) - cam_y), 9)

        for trap in self.traps:
            sx, sy = int(trap.x) - cam_x, int(trap.y) - cam_y
            pygame.draw.circle(self.view_surface, settings.COLOR_CORRUPT_TRAP, (sx, sy), int(trap.radius * pulse), 3)
            pygame.draw.circle(self.view_surface, (95, 15, 50), (sx, sy), 10)

        for spike in self.spikes:
            sr = spike.move(-cam_x, -cam_y)
            pygame.draw.rect(self.view_surface, settings.COLOR_CORRUPT_SPIKE, sr, border_radius=3)
            pygame.draw.rect(self.view_surface, (255, 130, 155), sr, 2, border_radius=3)

        for item in self.items:
            self._draw_item_model(
                self.view_surface,
                item.kind,
                (item.rect.centerx - cam_x, item.rect.centery - cam_y),
            )
        self._draw_elliot_pizzas(cam_x, cam_y)

        self._draw_builder_structures(cam_x, cam_y)

        for gen in self.generators:
            body = gen.rect.move(-cam_x, -cam_y)
            if gen is self.near_generator and not gen.done:
                pygame.draw.circle(self.view_surface, settings.COLOR_GEN_OFF, body.center, settings.GENERATOR_RANGE, 2)
            self._draw_generator(gen, cam_x, cam_y)
            if 0.0 < gen.progress < 1.0:
                bar = pygame.Rect(body.left, body.top - 9, body.width, 5)
                pygame.draw.rect(self.view_surface, (30, 34, 40), bar)
                pygame.draw.rect(
                    self.view_surface,
                    settings.COLOR_GEN_DONE,
                    (bar.x, bar.y, int(bar.width * gen.progress), bar.height),
                )

        for corpse in self.onebyone_corpses:
            pygame.draw.circle(
                self.view_surface,
                (72, 90, 72),
                (corpse[0] - cam_x, corpse[1] - cam_y),
                7,
                2,
            )
        for minion in self.onebyone_minions:
            if minion.appearance is not None:
                minion.appearance.set_center(*minion.rect.center)
                minion.appearance.aim_dx, minion.appearance.aim_dy = minion.direction
                minion.appearance.draw(self.view_surface, cam_x, cam_y)
            else:
                body = minion.rect.move(-cam_x, -cam_y)
                pygame.draw.rect(self.view_surface, (70, 190, 92), body, border_radius=4)
                pygame.draw.rect(self.view_surface, (24, 76, 42), body, 2, border_radius=4)
        for minion in self.pizza_delivery_bots:
            draw_pizza_minion(minion, self.view_surface, cam_x, cam_y)
        for projectile in self.onebyone_projectiles:
            color = (104, 232, 116) if projectile.kind == "mass" else (196, 74, 226)
            center = (round(projectile.x - cam_x), round(projectile.y - cam_y))
            pygame.draw.circle(self.view_surface, color, center, round(projectile.radius))
            pygame.draw.circle(self.view_surface, (242, 242, 250), center, round(projectile.radius), 2)
        for projectile in self.c00lkidd_projectiles:
            center = (round(projectile.x - cam_x), round(projectile.y - cam_y))
            angle = self.anim_time * 7.0
            corners = [
                (
                    round(center[0] + math.cos(angle + corner) * 11),
                    round(center[1] + math.sin(angle + corner) * 11),
                )
                for corner in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)
            ]
            pygame.draw.polygon(self.view_surface, (150, 154, 160), corners)
            pygame.draw.polygon(self.view_surface, (220, 224, 232), corners, 2)

        depth_entities = [self.enemy]
        if self.player.hp > 0.0:
            depth_entities.append(self.player)
        depth_entities.extend(bot.player for bot in self.bots if not bot.dead)
        depth_entities.extend(
            clone.player for clone in self.clones
            if clone.timer > 0.0 and clone.player.hp > 0.0
        )
        depth_entities.sort(key=lambda entity: entity.rect.bottom)
        self.player.corrupted = self.corrupt_timer > 0.0
        for bot in self.bots:
            bot.player.corrupted = bot.corrupt_timer > 0.0
        for clone in self.clones:
            clone.player.corrupted = clone.player.corrupt_timer > 0.0
        for entity in depth_entities:
            entity.draw(self.view_surface, cam_x, cam_y)
            if entity.character_id == "two_time" and entity.crouched and any(
                other is not entity
                and math.hypot(
                    other.rect.centerx - entity.rect.centerx,
                    other.rect.centery - entity.rect.centery,
                ) <= settings.TWO_TIME_AURA_RADIUS
                for other in self._living_survivors()
            ):
                pygame.draw.circle(
                    self.view_surface,
                    (208, 170, 255),
                    (entity.rect.centerx - cam_x, entity.rect.centery - cam_y),
                    24,
                    2,
                )
            if entity.character_id == "two_time" and entity.dagger_attack_timer > 0.0:
                px = entity.rect.centerx - cam_x
                py = entity.rect.centery - cam_y
                dx, dy = entity.dagger_direction
                start = (int(px + dx * 10 - dy * 6), int(py + dy * 10 + dx * 6))
                end = (int(px + dx * 36 - dy * 6), int(py + dy * 36 + dx * 6))
                pygame.draw.line(self.view_surface, (36, 34, 45), start, end, 6)
                pygame.draw.line(self.view_surface, (226, 230, 242), start, end, 2)
            if (
                entity in self._living_survivors()
                and entity.glitched_timer > 0.0
                and int(self.anim_time * 12.0) % 2 == 0
            ):
                pygame.draw.circle(
                    self.view_surface,
                    (84, 242, 126),
                    (entity.rect.centerx - cam_x, entity.rect.centery - cam_y),
                    22,
                    2,
                )
            if entity is self.enemy and self.enemy.character_id == "slasher":
                ex, ey = entity.rect.centerx - cam_x, entity.rect.centery - cam_y
                if self.enemy.raging_pace_timer > 0.0:
                    pygame.draw.circle(self.view_surface, (142, 38, 42), (ex, ey), 29, 2)
                if self.enemy.slasher_attack_timer > 0.0:
                    dx, dy = self.enemy.dir_x, self.enemy.dir_y
                    if dx == 0.0 and dy == 0.0:
                        dx = 1.0
                    px, py = -dy, dx
                    reach = 40 if self.enemy.slasher_attack_kind == "gashing" else 30
                    width = 25 if self.enemy.slasher_attack_kind == "gashing" else 17
                    start = (int(ex + dx * 14 - px * width), int(ey + dy * 14 - py * width))
                    end = (int(ex + dx * reach + px * width), int(ey + dy * reach + py * width))
                    pygame.draw.line(self.view_surface, (58, 28, 30), start, end, 8)
                    pygame.draw.line(self.view_surface, (235, 196, 176), start, end, 3)
            if entity is self.enemy and self.enemy.character_id == "1x1":
                ex, ey = entity.rect.centerx - cam_x, entity.rect.centery - cam_y
                if self.enemy.onebyone_attack_timer > 0.0:
                    radius = 30 if self.enemy.onebyone_attack_kind == "slash" else 19
                    color = (92, 238, 128) if self.enemy.onebyone_attack_kind != "entanglement" else (192, 78, 224)
                    pygame.draw.circle(self.view_surface, color, (ex, ey), radius, 3)
                if self.enemy.onebyone_windup_kind is not None:
                    pygame.draw.circle(self.view_surface, (238, 226, 96), (ex, ey), 27, 2)
                if self.enemy.onebyone_blindness_timer > 0.0:
                    pygame.draw.line(self.view_surface, (22, 24, 28), (ex - 7, ey - 2), (ex + 7, ey - 2), 5)
                    pygame.draw.line(self.view_surface, (226, 226, 232), (ex - 7, ey - 2), (ex + 7, ey - 2), 2)
            if entity is self.enemy and self.enemy.character_id == "c00lkidd":
                ex, ey = entity.rect.centerx - cam_x, entity.rect.centery - cam_y
                if self.enemy.c00lkidd_tag_windup > 0.0 or self.enemy.c00lkidd_tag_active > 0.0:
                    dx, dy = self.enemy.c00lkidd_tag_direction
                    pygame.draw.line(
                        self.view_surface,
                        (100, 18, 18),
                        (int(ex + dx * 8), int(ey + dy * 8)),
                        (int(ex + dx * (settings.C00LKIDD_TAG_RANGE + 12)), int(ey + dy * (settings.C00LKIDD_TAG_RANGE + 12))),
                        5,
                    )
                    pygame.draw.line(
                        self.view_surface,
                        (250, 96, 72),
                        (int(ex + dx * 8), int(ey + dy * 8)),
                        (int(ex + dx * (settings.C00LKIDD_TAG_RANGE + 12)), int(ey + dy * (settings.C00LKIDD_TAG_RANGE + 12))),
                        2,
                    )
                if self.enemy.c00lkidd_dash_timer > 0.0:
                    pygame.draw.circle(self.view_surface, (255, 104, 45), (ex, ey), 29, 3)
            if entity is self.player:
                self._draw_item_use_action(cam_x, cam_y)
        viewed_survivor = self._viewed_survivor()
        if viewed_survivor is not None and viewed_survivor.blindness_timer > 0.0:
            blind = pygame.Surface(self.view_surface.get_size(), pygame.SRCALPHA)
            blind.fill((0, 0, 0, 228))
            pygame.draw.circle(
                blind,
                (0, 0, 0, 145),
                (viewed_survivor.rect.centerx - cam_x, viewed_survivor.rect.centery - cam_y),
                42,
            )
            self.view_surface.blit(blind, (0, 0))
        self._draw_attack_hitboxes(cam_x, cam_y)
        for survivor in self._living_survivors():
            if (
                survivor.character_id != "shedletsky"
                or survivor.shedletsky_slash_active_timer <= 0.0
            ):
                continue
            dx, dy = survivor.shedletsky_slash_direction
            px, py = survivor.rect.centerx - cam_x, survivor.rect.centery - cam_y
            start = (int(px + dx * 16.0 - dy * 24.0), int(py + dy * 16.0 + dx * 24.0))
            end = (int(px + dx * 40.0 + dy * 24.0), int(py + dy * 40.0 - dx * 24.0))
            pygame.draw.line(self.view_surface, (45, 37, 28), start, end, 8)
            pygame.draw.line(self.view_surface, (248, 242, 218), start, end, 4)
        self._draw_dex_marker(cam_x, cam_y)
        self._draw_lms_killer_marker(cam_x, cam_y)
        self._draw_two_time_ritual(cam_x, cam_y)
        self._draw_gh_roof_and_light(cam_x, cam_y)

        pygame.transform.smoothscale(
            self.view_surface,
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT),
            self.canvas,
        )

        self._draw_hud()
        if not self.paused and not self.game_over:
            self._draw_skillcheck()

        if self.game_over:
            lines = [
                (self.status_text, True),
                (f"Score: {int(self.score)}   Generators: {self.repaired}/{len(self.generators)}", False),
                ("NEW RECORD!" if self.new_record else f"Best: {self.best_score}", False),
                ("Press R to restart", False),
            ]
            self._draw_overlay(lines)
        elif self.paused:
            self._draw_overlay([("PAUSED", True), ("Press P or Esc to continue", False)])

        self._present_canvas()

    def run(self) -> None:
        while self.running:
            dt = min(0.1, self.clock.tick(settings.FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
