import json
import math
import random
from dataclasses import dataclass

import pygame
import settings
from enemy import Enemy
from player import Player


REF_X0, REF_Y0, REF_W = 65, 25, 900
K = settings.WORLD_WIDTH / REF_W
MIN_THICK = 18
CLIMB_KINDS = {"mountain", "slab", "gray", "pillar", "crate"}  # на них можно забраться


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
class CorruptTrap:
    x: float
    y: float
    radius: float


@dataclass
class PickupItem:
    kind: str
    rect: pygame.Rect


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


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(settings.GAME_TITLE)

        self.view_surface = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT))
        self.fog_surface = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT), pygame.SRCALPHA)
        self.explored_mask = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT), pygame.SRCALPHA)
        self.vision_cutout = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT), pygame.SRCALPHA)
        self.canvas = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))
        self.vignette_surface = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
        self.overlay_surface = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)

        self.fullscreen = settings.FULLSCREEN
        self.screen = self._create_window(settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)

        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 26)
        self.small_font = pygame.font.SysFont(None, 20)
        self.big_font = pygame.font.SysFont(None, 44)
        self.running = True
        self.no_walls: list[pygame.Rect] = []  # на высоте стен нет
        self.difficulty = "NORMAL"
        self.survivor_index = 0
        self.killer_index = 0
        self.map_index = 0
        self.bot_count = 3
        self.mode = "CLASSIC"
        self.menu_open = True
        self.score_combo = 1.0
        self.combo_timer = 0.0

        self._build_glass_houses_map()
        self.best_score = self._load_highscore()
        self.paused = False
        self.cam_x = 0.0
        self.cam_y = 0.0
        self.reset()

    def _build_glass_houses_map(self) -> None:
        ww, wh, b = settings.WORLD_WIDTH, settings.WORLD_HEIGHT, settings.BORDER_SIZE
        self.border_walls = [
            pygame.Rect(0, 0, ww, b),
            pygame.Rect(0, wh - b, ww, b),
            pygame.Rect(0, 0, b, wh),
            pygame.Rect(ww - b, 0, b, wh),
        ]

        self.solids: list[tuple[pygame.Rect, str]] = []

        def add(kind: str, *rects: tuple[float, float, float, float]) -> None:
            for r in rects:
                self.solids.append((R(*r, thin=(kind == "thin")), kind))

        add(
            "thin",
            (128, 50, 10, 38), (128, 78, 58, 10),
            (186, 108, 10, 30),
            (120, 158, 42, 10), (178, 158, 66, 12), (236, 92, 10, 80),
            (322, 100, 10, 46),
            (322, 170, 10, 72), (322, 232, 40, 10),
            (498, 112, 46, 22),
            (408, 318, 48, 10), (408, 318, 10, 34),
            (275, 510, 36, 10), (302, 510, 10, 68),
            (237, 634, 28, 12), (255, 640, 12, 48), (258, 676, 136, 14),
            (62, 695, 10, 57), (62, 742, 52, 10),
            (132, 742, 40, 10), (160, 705, 10, 47),
            (430, 798, 10, 72),
        )

        add(
            "slab",
            (255, 240, 35, 52), (290, 268, 28, 24),
            (505, 228, 28, 60), (478, 256, 30, 32),
            (555, 600, 33, 58), (520, 614, 36, 44),
            (350, 742, 56, 76), (322, 768, 30, 50),
            (62, 618, 40, 36),
        )

        self.glass_house = R(135, 335, 115, 118)
        add(
            "gray",
            (135, 335, 40, 28), (210, 335, 40, 28),
            (135, 425, 40, 28), (210, 425, 40, 28),
            (135, 363, 28, 62), (222, 363, 28, 62),
        )

        self.pillar = R(432, 412, 60, 70)
        add("pillar", (432, 412, 60, 70))

        add("mountain", (355, 30, 72, 66))
        add("mountain", (25, 812, 60, 92), (82, 838, 50, 40), (105, 864, 122, 32))

        self.small_mountain = R(690, 40, 255, 300)
        add("mountain", (690, 40, 255, 300))
        add("mountain", (640, 338, 140, 40), (602, 352, 92, 32), (628, 378, 150, 30))
        add("thin", (682, 45, 10, 258))
        self.pink_zone = R(608, 65, 85, 255)

        self.big_mountain = R(700, 565, 255, 340)
        self.big_mountain_floor = R(740, 605, 175, 260)
        add(
            "mountain",
            (700, 565, 105, 40), (847, 565, 108, 40),
            (700, 605, 40, 95), (700, 790, 40, 115),
            (915, 605, 40, 300),
            (740, 865, 175, 40),
        )
        add("gray", (770, 680, 25, 100), (835, 770, 65, 14))

        self.bridge = R(805, 350, 42, 322)
        add("crate", (562, 392, 34, 34), (568, 424, 30, 26), (725, 455, 38, 32), (690, 510, 24, 24))
        add("mountain", (600, 480, 50, 44), (60, 450, 50, 48))  # дополнительные возвышенности

        self.trees: list[tuple[int, int, int, tuple[int, int, int]]] = []
        pale = [(461, 160), (371, 176), (233, 214), (153, 266), (292, 350), (570, 351), (222, 515),
                (384, 519), (471, 549), (147, 612), (352, 614), (605, 732), (626, 757), (240, 785), (491, 788)]
        dark = [(321, 420), (211, 688), (514, 748)]
        yellow = [(146, 196), (409, 222), (361, 342), (535, 321), (488, 618), (591, 822)]
        for pos in pale:
            self.trees.append((*P(*pos), round(11 * K), settings.COLOR_TREE_PALE))
        for pos in dark:
            self.trees.append((*P(*pos), round(15 * K), settings.COLOR_TREE_DARK))
        for pos in yellow:
            self.trees.append((*P(*pos), round(10 * K), settings.COLOR_TREE_YELLOW))
        for tx, ty, _, _ in self.trees:
            self.solids.append((pygame.Rect(tx - 9, ty - 9, 18, 18), "trunk"))

        self.bushes = [P(*p) for p in [(630, 130), (718, 132), (768, 205), (676, 265), (812, 250), (868, 520), (895, 430)]]

        self._widen_gaps()
        self.base_walls = self.border_walls + [r for r, _ in self.solids]

        self.generator_spots = [
            P(172, 140), P(308, 133), P(104, 723), P(418, 763), P(410, 832), P(893, 732), P(650, 210),
        ]
        self.survivor_spawns = [P(190, 300), P(560, 200), P(380, 700), P(150, 520), P(620, 560)]
        self.killer_spawns = [P(780, 480), P(260, 860)]
        self.item_spots = [
            P(175, 195), P(275, 395), P(465, 250), P(575, 635),
            P(365, 780), P(635, 200), P(775, 495), P(825, 735),
            P(120, 735), P(455, 450),
        ]

        self._compute_reachable()
        self.generator_spots = [self._snap(p) for p in self.generator_spots]
        self.survivor_spawns = [self._snap(p) for p in self.survivor_spawns]
        self.killer_spawns = [self._snap(p) for p in self.killer_spawns]
        self.item_spots = [self._snap(p) for p in self.item_spots]
        self.climbables = [r for r, k in self.solids if k in CLIMB_KINDS]

        self.world_surface = self._render_world_surface()

    def _render_world_surface(self) -> pygame.Surface:
        surf = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT))
        surf.fill(settings.COLOR_GRASS)
        for gy in range(0, settings.WORLD_HEIGHT, 128):
            for gx in range(0, settings.WORLD_WIDTH, 128):
                if (gx // 128 + gy // 128) % 2 == 0:
                    pygame.draw.rect(surf, settings.COLOR_GRASS_ALT, pygame.Rect(gx, gy, 128, 128))

        pygame.draw.rect(surf, settings.COLOR_PINK_ZONE, self.pink_zone)
        pygame.draw.rect(surf, settings.COLOR_GRAY_FLOOR, self.big_mountain_floor)
        pygame.draw.rect(surf, settings.COLOR_HOLE, self.glass_house.inflate(-56, -56))

        palette = {
            "thin": (settings.COLOR_SHADOW, settings.COLOR_THIN_WALL, settings.COLOR_THIN_WALL_TRIM, (3, 5), 2),
            "slab": (settings.COLOR_SHADOW, settings.COLOR_SLAB, settings.COLOR_SLAB_TRIM, (5, 7), 2),
            "gray": (settings.COLOR_SHADOW, settings.COLOR_GRAY, settings.COLOR_GRAY_TRIM, (6, 8), 2),
            "mountain": (settings.COLOR_MOUNTAIN_SHADOW, settings.COLOR_MOUNTAIN, settings.COLOR_MOUNTAIN_TRIM, (8, 10), 3),
            "pillar": (settings.COLOR_MOUNTAIN_SHADOW, settings.COLOR_PILLAR, settings.COLOR_MOUNTAIN_TRIM, (8, 12), 3),
            "crate": (settings.COLOR_SHADOW, settings.COLOR_CRATE, (150, 120, 30), (4, 5), 2),
        }
        for rect, kind in self.solids:
            if kind == "trunk":
                continue
            shadow, fill, trim, offset, trim_w = palette[kind]
            pygame.draw.rect(surf, shadow, rect.move(*offset))
            pygame.draw.rect(surf, fill, rect)
            pygame.draw.rect(surf, trim, rect, trim_w)
            if kind in CLIMB_KINDS:
                top_y = rect.top
                pygame.draw.polygon(
                    surf,
                    tuple(min(255, c + 18) for c in fill),
                    (
                        (rect.left, top_y),
                        (rect.left + 11, top_y - 7),
                        (rect.right + 11, top_y - 7),
                        (rect.right, top_y),
                    ),
                )
            if kind in CLIMB_KINDS and rect.height > 30:  # обрыв и «верхняя площадка» возвышенности
                face = tuple(int(c * 0.70) for c in fill)
                pygame.draw.rect(surf, face, (rect.left, rect.bottom - 14, rect.width, 14))
                pygame.draw.rect(surf, trim, rect.inflate(-22, -26).move(0, -6), 1)

        roof = R(835, 30, 105, 100)
        pygame.draw.rect(surf, settings.COLOR_GRAY, roof)
        pygame.draw.rect(surf, settings.COLOR_GRAY_TRIM, roof, 3)
        tower = R(885, 145, 40, 55)
        pygame.draw.rect(surf, (190, 70, 70), tower)
        pygame.draw.rect(surf, (230, 230, 235), tower, 3)

        cell = self.pillar.inflate(-18, -24)
        cell.midtop = (self.pillar.centerx, self.pillar.top + 6)
        pygame.draw.rect(surf, settings.COLOR_CELL, cell)
        pygame.draw.rect(surf, (150, 120, 30), cell, 3)

        pygame.draw.rect(surf, (96, 30, 30), self.bridge.move(6, 8))
        pygame.draw.rect(surf, settings.COLOR_BRIDGE, self.bridge)
        for y in range(self.bridge.top + 10, self.bridge.bottom - 6, 26):
            pygame.draw.rect(
                surf,
                settings.COLOR_BRIDGE_STRIPE,
                pygame.Rect(self.bridge.left + 8, y, self.bridge.width - 16, 13),
            )

        for bx, by in self.bushes:
            pygame.draw.circle(surf, (24, 52, 38), (bx + 4, by + 5), 20)
            pygame.draw.circle(surf, settings.COLOR_BUSH, (bx, by), 20)

        for tx, ty, tr, color in self.trees:
            pygame.draw.circle(surf, settings.COLOR_SHADOW, (tx + 6, ty + 9), tr)
            pygame.draw.circle(surf, color, (tx, ty), tr)
            pygame.draw.circle(surf, (255, 255, 255), (tx - tr // 3, ty - tr // 3), max(3, tr // 5))

        for border in self.border_walls:
            pygame.draw.rect(surf, settings.COLOR_BORDER, border)
        pygame.draw.rect(
            surf,
            settings.COLOR_BORDER_TRIM,
            pygame.Rect(
                settings.BORDER_SIZE - 4,
                settings.BORDER_SIZE - 4,
                settings.WORLD_WIDTH - 2 * settings.BORDER_SIZE + 8,
                settings.WORLD_HEIGHT - 2 * settings.BORDER_SIZE + 8,
            ),
            4,
        )
        return surf.convert()

    # ---------- карта: проходимость ----------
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

    # ---------- высота: подъём и падение ----------
    def _block_at(self, x: float, y: float) -> pygame.Rect | None:
        for r in self.climbables:
            if r.collidepoint(int(x), int(y)):
                return r
        return None

    def _adjacent_block(self, rect: pygame.Rect) -> pygame.Rect | None:
        reach = rect.inflate(2 * settings.CLIMB_REACH, 2 * settings.CLIMB_REACH)
        best, best_d = None, 1e18
        for r in self.climbables:
            if reach.colliderect(r):
                d = (r.centerx - rect.centerx) ** 2 + (r.centery - rect.centery) ** 2
                if d < best_d:
                    best, best_d = r, d
        return best

    def _finish_climb(self, ent) -> None:
        blk = ent.climb_block
        ent.climb_block = None
        if blk is None:
            return
        pad = ent.rect.width + 8
        inner = blk.inflate(-pad, -pad)
        cx, cy = ent.rect.center
        if inner.width <= 0 or inner.height <= 0:
            cx, cy = blk.center
        else:
            cx = min(max(cx, inner.left), inner.right)
            cy = min(max(cy, inner.top), inner.bottom)
        ent.set_center(cx, cy)
        ent.level = 1

    def _exit_dir(self, cx: float, cy: float) -> tuple[float, float]:
        """Куда сходить с возвышенности: наружу от ближайшего края."""
        blk = self._block_at(cx, cy)
        if blk is not None:
            dl, dr, dt_, db = cx - blk.left, blk.right - cx, cy - blk.top, blk.bottom - cy
            m = min(dl, dr, dt_, db)
            if m == dl:
                return -1.0, 0.0
            if m == dr:
                return 1.0, 0.0
            if m == dt_:
                return 0.0, -1.0
            return 0.0, 1.0
        best, best_d = (0.0, 1.0), 1e18
        for r in self.climbables:
            qx, qy = min(max(cx, r.left), r.right), min(max(cy, r.top), r.bottom)
            d = math.hypot(cx - qx, cy - qy)
            if 0.0 < d < best_d:
                best_d, best = d, ((cx - qx) / d, (cy - qy) / d)
        return best

    def _fall(self, ent) -> None:
        """Спуск/падение с высоты. Выжившего замедляет на 1.5 с, убийцу — нет."""
        cx, cy = ent.rect.center
        ox, oy = self._exit_dir(cx, cy)
        half = ent.rect.width // 2
        x, y = float(cx), float(cy)
        for _ in range(120):
            x = max(half + 1.0, min(x, settings.WORLD_WIDTH - half - 1.0))
            y = max(half + 1.0, min(y, settings.WORLD_HEIGHT - half - 1.0))
            r = pygame.Rect(int(x) - half, int(y) - half, ent.rect.width, ent.rect.height)
            if r.collidelist(self.base_walls) == -1:
                break
            x += ox * 4.0
            y += oy * 4.0
        else:
            x, y = self._free_point((int(cx), int(cy)), ent.rect.width)
        ent.level = 0
        ent.set_center(x, y)
        ent.on_fall()

    def _update_height(self, ent, dt: float) -> None:
        if ent.climb_timer > 0.0:
            ent.climb_timer -= dt
            if ent.climb_timer <= 0.0:
                ent.climb_timer = 0.0
                self._finish_climb(ent)
            return
        if ent.level == 1 and self._block_at(*ent.rect.center) is None:
            self._fall(ent)  # сошёл с края — падает

    def _player_climb_or_drop(self) -> None:
        p = self.player
        if p.climb_timer > 0.0 or p.charging:
            return
        if p.level == 1:
            self._fall(p)  # прыжок вниз
            return
        blk = self._adjacent_block(p.rect)
        if blk is not None:
            p.block_timer = 0.0
            p.climb_block = blk
            p.climb_timer = settings.CLIMB_TIME

    def _update_killer_climb(self) -> None:
        e, p = self.enemy, self.player
        if e.level != 0 or e.climb_timer > 0.0 or e.stun_timer > 0.0:
            return
        if p.level == 1 and self.chase_memory > 0.0 and self._block_at(*p.rect.center) is not None:
            blk = self._adjacent_block(e.rect)
            if blk is not None:
                e.climb_block = blk
                e.climb_timer = settings.CLIMB_TIME

    def _chase_target(self) -> pygame.Rect:
        """Цель погони. Если игрок на возвышенности, убийца идёт к ближайшему краю, чтобы залезть."""
        targets = [self.player]
        targets.extend(bot.player for bot in self.bots if not bot.dead)
        p = min(targets, key=lambda target: math.hypot(
            target.rect.centerx - self.enemy.rect.centerx,
            target.rect.centery - self.enemy.rect.centery,
        ))
        e = self.enemy
        if p.level == 1 and e.level == 0:
            blk = self._block_at(*p.rect.center)
            if blk is not None:
                qx = min(max(e.rect.centerx, blk.left), blk.right)
                qy = min(max(e.rect.centery, blk.top), blk.bottom)
                dx, dy = e.rect.centerx - qx, e.rect.centery - qy
                d = math.hypot(dx, dy) or 1.0
                goal = pygame.Rect(0, 0, 6, 6)
                goal.center = (int(qx + dx / d * 30), int(qy + dy / d * 30))
                return goal
        return p.rect

    def _free_point(self, pt: tuple[int, int], size: int) -> tuple[int, int]:
        half = size // 2
        if not any(pygame.Rect(pt[0] - half, pt[1] - half, size, size).colliderect(w) for w in self.base_walls):
            return pt
        for step in range(16, 160, 16):
            for ox, oy in ((step, 0), (-step, 0), (0, step), (0, -step), (step, step), (-step, -step), (step, -step), (-step, step)):
                cand = (pt[0] + ox, pt[1] + oy)
                r = pygame.Rect(cand[0] - half, cand[1] - half, size, size)
                if 60 <= r.left and r.right <= settings.WORLD_WIDTH - 60 and 60 <= r.top and r.bottom <= settings.WORLD_HEIGHT - 60:
                    if not any(r.colliderect(w) for w in self.base_walls):
                        return cand
        return pt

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
        if won:
            self.score += self.time_left
        final = int(self.score)
        if final > self.best_score:
            self.best_score = final
            self.new_record = True
            self._save_highscore()

    def _update_camera(self, dt: float) -> None:
        target_x = self.player.rect.centerx - settings.VIEW_WIDTH / 2.0
        target_y = self.player.rect.centery - settings.VIEW_HEIGHT / 2.0

        max_x = max(0.0, float(settings.WORLD_WIDTH - settings.VIEW_WIDTH))
        max_y = max(0.0, float(settings.WORLD_HEIGHT - settings.VIEW_HEIGHT))

        target_x = max(0.0, min(target_x, max_x))
        target_y = max(0.0, min(target_y, max_y))

        smooth = min(1.0, dt * 10.0)
        self.cam_x += (target_x - self.cam_x) * smooth
        self.cam_y += (target_y - self.cam_y) * smooth

    def _reset_fog(self) -> None:
        self.explored_mask.fill((0, 0, 0, settings.UNEXPLORED_ALPHA))

    def _update_fog(self) -> None:
        px, py = self.player.rect.center
        radius = settings.VISION_RADIUS
        cam_x = int(round(self.cam_x))
        cam_y = int(round(self.cam_y))

        pygame.draw.circle(self.explored_mask, (0, 0, 0, settings.EXPLORED_ALPHA), (px, py), radius)

        self.fog_surface.fill((0, 0, 0, 0))
        self.fog_surface.blit(
            self.explored_mask,
            (0, 0),
            area=pygame.Rect(cam_x, cam_y, settings.VIEW_WIDTH, settings.VIEW_HEIGHT),
        )

        screen_px = px - cam_x
        screen_py = py - cam_y
        self.vision_cutout.fill((0, 0, 0, 0))
        pygame.draw.circle(self.vision_cutout, (255, 255, 255, 255), (screen_px, screen_py), radius)
        self.fog_surface.blit(self.vision_cutout, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)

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
        selected_map = settings.MAP_ROSTER[self.map_index]
        settings.COLOR_GRASS = selected_map["grass"]
        settings.COLOR_GRASS_ALT = selected_map["alt"]
        self.world_surface = self._render_world_surface()
        spawn = self._free_point(random.choice(self.survivor_spawns), settings.PLAYER_SIZE)
        half = settings.PLAYER_SIZE // 2
        survivor = settings.SURVIVOR_ROSTER[self.survivor_index]
        self.player = Player(spawn[0] - half, spawn[1] - half, survivor["id"])
        profile = settings.DIFFICULTIES
        profile_data = profile[self.difficulty]
        character_hp = float(survivor["hp"])
        if survivor["id"] == "guest":
            character_hp = float(profile_data["player_hp"])
        self.player.hp = character_hp
        self.player.max_hp_override = character_hp

        self.bots: list[BotSurvivor] = []
        bot_roster = [item for item in settings.SURVIVOR_ROSTER if item["id"] != survivor["id"]]
        for index in range(self.bot_count):
            if index >= len(self.survivor_spawns):
                break
            pt = self._free_point(random.choice(self.survivor_spawns), settings.PLAYER_SIZE)
            bot_character = bot_roster[index % len(bot_roster)]
            bot_player = Player(pt[0] - half, pt[1] - half, bot_character["id"])
            bot_player.max_hp_override = bot_character["hp"]
            bot_player.hp = bot_character["hp"]
            self.bots.append(BotSurvivor(bot_player, bot_character["id"], bot_character["hp"]))
        self.trap_max = int(profile_data["trap_max"])

        far = max(self.killer_spawns, key=lambda p: (p[0] - spawn[0]) ** 2 + (p[1] - spawn[1]) ** 2)
        far = self._free_point(far, settings.KILLER_SIZE)
        khalf = settings.KILLER_SIZE // 2
        killer = settings.KILLER_ROSTER[self.killer_index]
        self.enemy = Enemy(
            far[0] - khalf,
            far[1] - khalf,
            speed=float(profile_data["killer_speed"]),
            character_id=killer["id"],
        )
        self.base_killer_speed = self.enemy.speed

        chosen_spots = random.sample(self.generator_spots, settings.GENERATOR_COUNT)
        self.generators: list[GeneratorNode] = []
        gsize = settings.GENERATOR_SIZE
        if self.mode == "LMS":
            chosen_spots = []
        for raw_pt in chosen_spots:
            pt = self._free_point(raw_pt, gsize)
            r = pygame.Rect(0, 0, gsize, gsize)
            r.center = pt
            self.generators.append(GeneratorNode(rect=r))

        self.items: list[PickupItem] = []
        item_pool = [self._free_point(p, 24) for p in self.item_spots]
        for idx, pt in enumerate(random.sample(item_pool, min(settings.ITEM_SPAWN_COUNT, len(item_pool)))):
            ir = pygame.Rect(0, 0, 22, 22)
            ir.center = pt
            if idx % 3 == 0:
                kind = "medkit"
            elif idx % 3 == 1:
                kind = "cola"
            else:
                kind = "shield"
            self.items.append(PickupItem(kind=kind, rect=ir))

        self.near_generator: GeneratorNode | None = None
        self.repairing: GeneratorNode | None = None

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
        self.time_left = 90.0 if self.mode == "LMS" else float(profile_data["round_time"])
        self.game_over = False
        self.won = False
        self.new_record = False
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
        self._reset_fog()
        self._update_fog()

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.screen = pygame.display.set_mode(
                    (max(640, event.w), max(480, event.h)),
                    pygame.RESIZABLE,
                )
            elif event.type == pygame.WINDOWFOCUSLOST:
                if not self.game_over:
                    self.paused = True
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                elif self.menu_open:
                    if event.key == pygame.K_RETURN:
                        self.menu_open = False
                        self.reset()
                    elif event.key == pygame.K_LEFT:
                        self.survivor_index = (self.survivor_index - 1) % len(settings.SURVIVOR_ROSTER)
                    elif event.key == pygame.K_RIGHT:
                        self.survivor_index = (self.survivor_index + 1) % len(settings.SURVIVOR_ROSTER)
                    elif event.key == pygame.K_UP:
                        self.killer_index = (self.killer_index - 1) % len(settings.KILLER_ROSTER)
                    elif event.key == pygame.K_DOWN:
                        self.killer_index = (self.killer_index + 1) % len(settings.KILLER_ROSTER)
                    elif event.key == pygame.K_l:
                        self.mode = "LMS" if self.mode == "CLASSIC" else "CLASSIC"
                    elif event.key == pygame.K_b:
                        self.bot_count = 0 if self.bot_count >= 4 else self.bot_count + 1
                    elif event.key == pygame.K_LEFTBRACKET:
                        self.map_index = (self.map_index - 1) % len(settings.MAP_ROSTER)
                    elif event.key == pygame.K_RIGHTBRACKET:
                        self.map_index = (self.map_index + 1) % len(settings.MAP_ROSTER)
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
                    elif event.key == pygame.K_g:
                        self.survivor_index = (self.survivor_index + 1) % len(settings.SURVIVOR_ROSTER)
                        self.reset()
                    elif event.key == pygame.K_h:
                        self.killer_index = (self.killer_index + 1) % len(settings.KILLER_ROSTER)
                        self.reset()
                    elif event.key == pygame.K_q:
                        self.player.use_ability1()
                    elif event.key == pygame.K_f:
                        self.player.use_ability2()
                    elif event.key == pygame.K_SPACE:
                        self._try_punch()
                    elif event.key == pygame.K_c:
                        self._player_climb_or_drop()

    def _knock_killer(self, distance: float) -> None:
        e, p = self.enemy.rect, self.player.rect
        walls = self.base_walls if self.enemy.level == 0 else self.no_walls
        self.enemy.knockback(e.centerx - p.centerx, e.centery - p.centery, distance, walls)

    def _try_punch(self) -> None:
        p, e = self.player, self.enemy
        if not p.can_punch():
            return
        parry = p.use_punch()
        dx, dy = e.rect.centerx - p.rect.centerx, e.rect.centery - p.rect.centery
        dist = math.hypot(dx, dy)
        in_front = dist == 0.0 or (dx * p.aim_dx + dy * p.aim_dy) / dist > 0.2
        if dist > settings.PUNCH_RANGE or not in_front or p.level != e.level:
            return  # промах — откат потрачен
        if parry:  # Parry Punch: 35 урона, отброс 13 стадов, оглушение
            self._knock_killer(settings.PARRY_KB)
            e.stun_timer = settings.PARRY_STUN_TIME
            self.score += settings.PARRY_DAMAGE * settings.HIT_SCORE_PER_DAMAGE
        else:  # обычный удар: 25 урона, Helpless + Slowness II, без оглушения
            self._knock_killer(settings.PUNCH_KB)
            e.helpless_timer = settings.PUNCH_HELPLESS_TIME
            e.slow_timer = settings.PUNCH_HELPLESS_TIME
            self.score += settings.PUNCH_DAMAGE * settings.HIT_SCORE_PER_DAMAGE

    def _resolve_killer_contact(self) -> None:
        p, e = self.player, self.enemy
        if p.level == e.level and p.rect.colliderect(e.rect):
            self._resolve_one_survivor_contact(p)
        for bot in self.bots:
            bp = bot.player
            if not bot.dead and bp.level == e.level and bp.rect.colliderect(e.rect) and bot.invuln_timer <= 0.0:
                bp.take_damage(settings.PLAYER_HIT_DAMAGE)
                bot.invuln_timer = settings.PLAYER_INVULN_TIME
                if bp.hp <= 0.0:
                    bot.dead = True

    def _resolve_one_survivor_contact(self, p: Player) -> None:
        e = self.enemy
        if p.charging:  # Charge: 5 урона и отброс на 6–11 стадов
            frac = min(1.0, p.charge_elapsed / settings.CHARGE_DURATION)
            dist = settings.CHARGE_KB_MIN + (settings.CHARGE_KB_MAX - settings.CHARGE_KB_MIN) * frac
            self._knock_killer(dist)
            p.end_charge()
            self.score += settings.CHARGE_DAMAGE * settings.HIT_SCORE_PER_DAMAGE
            return
        if e.stun_timer > 0.0 or p.invuln_timer > 0.0:
            return
        if p.blocking:  # успешный блок M1: урон отменён, убийца замедлен
            p.on_block_success()
            e.slow_timer = max(e.slow_timer, settings.BLOCK_KILLER_SLOW_TIME)
            return
        p.take_damage(settings.PLAYER_HIT_DAMAGE)

    def _spawn_spike_wall(self) -> None:
        ex, ey = self.enemy.rect.center
        px, py = self.player.rect.center
        dx, dy = px - ex, py - ey
        self.spikes.clear()
        half = settings.KILLER_SPIKE_COUNT // 2
        if abs(dx) >= abs(dy):
            dir_x = 1 if dx >= 0 else -1
            base_x = int(ex + dir_x * 64)
            for i in range(-half, half + 1):
                r = pygame.Rect(base_x - 14, int(ey + i * 32 - 14), 28, 28)
                if not any(r.colliderect(w) for w in self.base_walls) and not r.colliderect(self.player.rect):
                    self.spikes.append(r)
        else:
            dir_y = 1 if dy >= 0 else -1
            base_y = int(ey + dir_y * 64)
            for i in range(-half, half + 1):
                r = pygame.Rect(int(ex + i * 32 - 14), base_y - 14, 28, 28)
                if not any(r.colliderect(w) for w in self.base_walls) and not r.colliderect(self.player.rect):
                    self.spikes.append(r)
        self.spike_timer = settings.KILLER_SPIKE_DURATION
        self.spike_cd = settings.KILLER_SPIKE_COOLDOWN

    def _update_items(self, dt: float) -> None:
        if self.cola_timer > 0.0:
            self.cola_timer = max(0.0, self.cola_timer - dt)

        for item in self.items[:]:
            if self.player.level == 0 and self.player.rect.colliderect(item.rect):
                self.items.remove(item)
                self.score += 15.0
                if item.kind == "medkit":
                    max_hp = getattr(self.player, "max_hp_override", settings.PLAYER_MAX_HP)
                    self.player.hp = min(float(max_hp), self.player.hp + settings.MEDKIT_HEAL)
                elif item.kind == "cola":
                    self.cola_timer = settings.COLA_BOOST_TIME
                    self.player.stamina = min(float(settings.PLAYER_MAX_STAMINA), self.player.stamina + settings.COLA_STAMINA_GAIN)
                    self.player.exhausted = False
                else:
                    self.player.shield = min(settings.SHIELD_MAX, self.player.shield + settings.SHIELD_PICKUP)

    def _apply_killer_speed(self) -> None:
        # Скорость убийцы = базовая; Speed I даётся только за попадание игрока в ловушку или под шипы
        self.enemy.spike_boosted = self.boost_timer > 0.0
        speed_mult = settings.SPEED_I_MULT if self.boost_timer > 0.0 else 1.0
        if self.enemy.ability2_timer > 0.0:
            speed_mult *= 1.35
        self.enemy.speed = self.base_killer_speed * speed_mult

    def _pick_patrol_generator(self) -> GeneratorNode | None:
        pending = [g for g in self.generators if not g.done and g is not self.patrol_gen]
        if not pending:
            pending = [g for g in self.generators if not g.done]
        return random.choice(pending) if pending else None

    def _update_killer_target(self, dt: float, dist_to_player: float) -> None:
        """Убийца больше не знает позицию игрока всегда: он патрулирует генераторы,
        замечает игрока вблизи, слышит ремонт и раз в 20 с использует 404 Error."""
        # 404 Error: на короткое время раскрывает позицию выжившего
        if self.error_timer > 0.0:
            self.error_timer = max(0.0, self.error_timer - dt)
        else:
            self.error_cd -= dt
            if self.error_cd <= 0.0 and self.enemy.helpless_timer <= 0.0:
                self.error_timer = settings.KILLER_ERROR_DURATION
                self.error_cd = settings.KILLER_ERROR_COOLDOWN
                self.chase_memory = settings.KILLER_MEMORY_TIME

        sees = dist_to_player <= settings.KILLER_SIGHT_RADIUS and self.enemy._has_clear_line(
            self.player.rect, self.base_walls
        )
        hears = self.repairing is not None and dist_to_player <= settings.KILLER_HEARING_RADIUS
        if sees or hears or self.error_timer > 0.0:
            self.chase_memory = settings.KILLER_MEMORY_TIME
        else:
            self.chase_memory = max(0.0, self.chase_memory - dt)

        if self.chase_memory > 0.0:
            self.enemy.chasing = True
            self.killer_target = self._chase_target()
            return

        gen = self.patrol_gen
        if gen is None or gen.done:
            self.patrol_gen = gen = self._pick_patrol_generator()
        if gen is None:
            self.enemy.chasing = True
            self.killer_target = self._chase_target()
            return
        if math.hypot(self.enemy.rect.centerx - gen.rect.centerx, self.enemy.rect.centery - gen.rect.centery) < 70.0:
            self.patrol_gen = gen = self._pick_patrol_generator() or gen
        self.enemy.chasing = False
        self.killer_target = gen.rect

    def _update_john_doe(self, dt: float) -> None:
        ex, ey = float(self.enemy.rect.centerx), float(self.enemy.rect.centery)
        targets = [self.player.rect]
        targets.extend(bot.player.rect for bot in self.bots if not bot.dead)
        target_rect = min(
            targets,
            key=lambda rect: math.hypot(rect.centerx - ex, rect.centery - ey),
        )
        px, py = float(target_rect.centerx), float(target_rect.centery)
        dist_to_player = ((px - ex) ** 2 + (py - ey) ** 2) ** 0.5

        if self.enemy.character_id != "johndoe":
            self.terror_level = max(0.0, min(1.0, 1.0 - dist_to_player / settings.TERROR_RADIUS))
            self.in_chase = dist_to_player <= settings.CHASE_RADIUS
            if dist_to_player < 220.0:
                self.enemy.use_ability1()
            if dist_to_player < 300.0:
                self.enemy.use_ability2()
            if self.enemy.ability1_timer > 0.0:
                if self.enemy.character_id in ("1x1", "noli", "nosferatu"):
                    self.player.slow_timer = max(self.player.slow_timer, 1.5)
            if self.enemy.ability2_timer > 0.0:
                if self.enemy.character_id in ("slasher", "c00lkidd", "guest666", "azure"):
                    self.enemy.speed = max(self.enemy.speed, self.base_killer_speed * 1.35)
            self.boost_timer = max(0.0, self.boost_timer - dt)
            self._apply_killer_speed()
            self._update_killer_target(dt, dist_to_player)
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
        self.trap_cd -= dt
        if (
            self.trap_cd <= 0.0
            and len(self.traps) < self.trap_max
            and self.enemy.helpless_timer <= 0.0
            and self.enemy.level == 0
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
            self.spike_cd -= dt
            if self.spike_cd <= 0.0 and dist_to_player < 260.0 and self.enemy.helpless_timer <= 0.0 and self.enemy.level == 0:
                self._spawn_spike_wall()

        for trap in self.traps[:]:
            if self.player.level == 0 and ((px - trap.x) ** 2 + (py - trap.y) ** 2) ** 0.5 <= trap.radius + 14.0:
                self.traps.remove(trap)
                self.corrupt_timer = max(self.corrupt_timer, 4.0)
                self.corrupt_slow_timer = max(self.corrupt_slow_timer, settings.CORRUPT_TRAP_SLOW_TIME)
                # Ловушка выдаёт позицию выжившего и ускоряет убийцу
                self.boost_timer = max(self.boost_timer, settings.KILLER_TRAP_SPEED_TIME)
                self.chase_memory = settings.KILLER_MEMORY_TIME + 1.0

        for node in self.trail:
            if self.player.level == 0 and ((px - node.x) ** 2 + (py - node.y) ** 2) ** 0.5 <= 22.0:
                self.corrupt_timer = max(self.corrupt_timer, 2.0)

        # Corrupt Energy: шипы наносят урон при касании
        self.spike_hit_cd = max(0.0, self.spike_hit_cd - dt)
        if self.spikes and self.spike_hit_cd <= 0.0 and self.player.level == 0:
            touch = self.player.rect.inflate(6, 6)
            if touch.collidelist(self.spikes) != -1:
                self.player.take_special_damage(settings.KILLER_SPIKE_DAMAGE)
                self.spike_hit_cd = settings.KILLER_SPIKE_HIT_COOLDOWN
                self.boost_timer = max(self.boost_timer, settings.KILLER_SPIKE_HIT_SPEED_TIME)

        self.boost_timer = max(0.0, self.boost_timer - dt)
        self._apply_killer_speed()
        self._update_killer_target(dt, dist_to_player)

        if self.corrupt_slow_timer > 0.0:
            self.corrupt_slow_timer = max(0.0, self.corrupt_slow_timer - dt)

        if self.corrupt_timer > 0.0:
            self.corrupt_timer = max(0.0, self.corrupt_timer - dt)
            self.player.lose_hp(settings.CORRUPT_DOT_DPS * dt)

    def _update_repair(self, dt: float, keys) -> None:
        self.near_generator = None
        self.repairing = None
        best_dist = float("inf")
        if self.player.level != 0:
            return  # на высоте генератор не починить

        for gen in self.generators:
            if gen.done:
                continue
            dx = self.player.rect.centerx - gen.rect.centerx
            dy = self.player.rect.centery - gen.rect.centery
            d = (dx * dx + dy * dy) ** 0.5
            if d <= settings.GENERATOR_RANGE and d < best_dist:
                best_dist = d
                self.near_generator = gen

        if self.near_generator is None or not keys[pygame.K_e] or self.player.invuln_timer > 0.0:
            return

        gen = self.near_generator
        self.repairing = gen
        gen.progress = min(1.0, gen.progress + dt / settings.GENERATOR_REPAIR_TIME)
        if gen.done:
            self.repaired += 1
            self.score_combo = min(5.0, self.score_combo + 0.5)
            self.combo_timer = 6.0
            self.score += settings.GENERATOR_SCORE * self.score_combo
            self.base_killer_speed = min(settings.KILLER_SPEED_MAX, self.base_killer_speed + settings.KILLER_SPEED_STEP)

    def _update_bots(self, dt: float) -> None:
        for bot in self.bots:
            p = bot.player
            if bot.dead:
                continue
            bot.invuln_timer = max(0.0, bot.invuln_timer - dt)
            if p.hp <= 0.0:
                bot.dead = True
                continue

            # Боты убегают от убийцы или идут ремонтировать ближайший незавершённый генератор.
            ex, ey = self.enemy.rect.center
            px, py = p.rect.center
            distance = math.hypot(px - ex, py - ey)
            if distance < 190.0:
                tx, ty = px + (px - ex), py + (py - ey)
                p.sprinting = True
            else:
                p.sprinting = False
                pending = [g for g in self.generators if not g.done]
                if pending:
                    target = min(pending, key=lambda g: math.hypot(
                        p.rect.centerx - g.rect.centerx,
                        p.rect.centery - g.rect.centery,
                    ))
                    tx, ty = target.rect.center
                    if math.hypot(px - tx, py - ty) <= settings.GENERATOR_RANGE:
                        target.progress = min(1.0, target.progress + dt / settings.GENERATOR_REPAIR_TIME)
                        if target.done:
                            self.repaired += 1
                else:
                    tx, ty = px, py

            dx, dy = tx - px, ty - py
            length = math.hypot(dx, dy)
            if length > 4.0:
                dx, dy = dx / length, dy / length
                p.aim_dx, p.aim_dy = dx, dy
                speed = settings.PLAYER_SPRINT_SPEED if p.sprinting else settings.PLAYER_SPEED
                p._move_axis(dx * speed * 60.0 * dt, "x", self.base_walls)
                p._move_axis(dy * speed * 60.0 * dt, "y", self.base_walls)

            if p.rect.colliderect(self.enemy.rect) and bot.invuln_timer <= 0.0:
                p.take_damage(settings.PLAYER_HIT_DAMAGE)
                bot.invuln_timer = settings.PLAYER_INVULN_TIME

    def update(self, dt: float) -> None:
        if self.game_over or self.paused:
            return

        self.anim_time += dt
        if self.combo_timer > 0.0:
            self.combo_timer = max(0.0, self.combo_timer - dt)
            if self.combo_timer == 0.0:
                self.score_combo = 1.0
        active_walls = (self.base_walls + self.spikes) if self.player.level == 0 else self.no_walls
        keys = pygame.key.get_pressed()

        speed_mult = 1.0
        if self.corrupt_slow_timer > 0.0:
            speed_mult *= settings.CORRUPT_TRAP_SLOW
        if self.cola_timer > 0.0:
            speed_mult *= settings.COLA_SPEED_MULT

        self.player.update(dt, keys, active_walls, speed_mult=speed_mult)
        self._update_height(self.player, dt)
        self._update_bots(dt)
        self._update_items(dt)
        self._update_john_doe(dt)
        self._update_killer_climb()
        # Шипы — препятствие для выжившего; убийце они не мешают (как в игре)
        self.enemy.target_sprinting = self.player.sprinting or self.player.charging
        e_walls = self.base_walls if self.enemy.level == 0 else self.no_walls
        self.enemy.update(dt, self.killer_target, e_walls)
        self._update_height(self.enemy, dt)
        self._update_camera(dt)
        self._update_fog()

        self.score += dt
        self.time_left = max(0.0, self.time_left - dt)

        self._update_repair(dt, keys)

        if self.mode == "CLASSIC" and len(self.generators) > 0 and self.repaired >= len(self.generators):
            self._finish_round("SURVIVOR ESCAPED — ALL GENERATORS FIXED", won=True)
            return

        self._resolve_killer_contact()

        if self.player.hp <= 0.0:
            if self.mode == "LMS":
                living_bots = sum(1 for bot in self.bots if not bot.dead)
                if living_bots == 0:
                    self._finish_round(f"SLAIN BY {self.enemy.character['name']}")
                    return
                self.player.hp = float(getattr(self.player, "max_hp_override", 100.0))
                spawn = self._free_point(random.choice(self.survivor_spawns), settings.PLAYER_SIZE)
                self.player.set_center(*spawn)
                self.status_text = "A SURVIVOR WAS ELIMINATED"
            else:
                self._finish_round(f"SLAIN BY {self.enemy.character['name']}")
                return

        if self.time_left <= 0.0 and not self.game_over:
            if self.mode == "LMS":
                self._finish_round("LAST MAN STANDING — SURVIVORS WON", won=True)
            else:
                self._finish_round("TIME EXPIRED")

    def _draw_bar(self, x: int, y: int, w: int, h: int, ratio: float, color: tuple[int, int, int]) -> None:
        pygame.draw.rect(self.canvas, (36, 40, 48), (x, y, w, h), border_radius=2)
        fill_w = int(w * max(0.0, min(1.0, ratio)))
        if fill_w > 0:
            pygame.draw.rect(self.canvas, color, (x, y, fill_w, h), border_radius=2)
        pygame.draw.rect(self.canvas, (112, 118, 132), (x, y, w, h), 1, border_radius=2)

    def _draw_objective_marker(self) -> None:
        pending = [g for g in self.generators if not g.done]
        if not pending:
            return
        target = min(
            pending,
            key=lambda g: (g.rect.centerx - self.player.rect.centerx) ** 2
            + (g.rect.centery - self.player.rect.centery) ** 2,
        )
        dx = target.rect.centerx - self.player.rect.centerx
        dy = target.rect.centery - self.player.rect.centery
        distance = int(math.hypot(dx, dy))
        text = self.small_font.render(f"NEAREST GEN  {distance}m", True, settings.COLOR_GEN_OFF)
        rect = text.get_rect(topright=(settings.SCREEN_WIDTH - 12, settings.HUD_HEIGHT + 8))
        pygame.draw.rect(self.canvas, settings.COLOR_HUD_BG, rect.inflate(14, 8), border_radius=5)
        self.canvas.blit(text, rect)

    def _draw_hud(self) -> None:
        pygame.draw.rect(self.canvas, settings.COLOR_HUD_BG, (0, 0, settings.SCREEN_WIDTH, settings.HUD_HEIGHT))

        max_hp = getattr(self.player, "max_hp_override", settings.PLAYER_MAX_HP)
        self._draw_bar(14, 9, 152, 11, self.player.hp / max_hp, settings.COLOR_HP)
        if self.player.shield > 0.0:
            pygame.draw.rect(
                self.canvas,
                (122, 196, 255),
                (14, 5, int(152 * min(1.0, self.player.shield / settings.SHIELD_MAX)), 3),
            )
        if self.player.overheal > 0.0:
            ow = int(152 * min(1.0, self.player.overheal / settings.GUEST_OVERHEAL_MAX))
            pygame.draw.rect(self.canvas, (255, 214, 90), (14, 5, ow, 3))
        stamina_color = settings.COLOR_STAMINA_EXHAUSTED if self.player.exhausted else settings.COLOR_STAMINA
        self._draw_bar(14, 24, 152, 11, self.player.stamina / settings.PLAYER_MAX_STAMINA, stamina_color)

        time_color = settings.COLOR_WARNING if self.time_left <= 20 else settings.COLOR_HUD_TEXT
        parts = [
            (f"HP {int(self.player.hp)}", settings.COLOR_HUD_TEXT),
            (f"{self.player.character['name']} / {self.player.character['role']}", settings.COLOR_HUD_TEXT),
            (f"KILLER {self.enemy.character['name']}", settings.COLOR_WARNING),
            (f"{self.difficulty}", settings.COLOR_HUD_MUTED),
            (f"GEN {self.repaired}/{len(self.generators)}", settings.COLOR_HUD_TEXT),
            (f"{int(self.time_left)}s", time_color),
            (f"SCORE {int(self.score)}", settings.COLOR_HUD_TEXT),
            (f"BEST {self.best_score}", settings.COLOR_HUD_MUTED),
        ]
        if self.error_timer > 0.0:
            parts.append((f"404 ERROR {self.error_timer:.1f}s", settings.COLOR_WARNING))
        elif self.in_chase:
            parts.append(("CHASE", settings.COLOR_WARNING))
        elif self.terror_level > 0.15:
            parts.append(("TERROR", settings.COLOR_TERROR_PULSE))
        if self.player.level == 1:
            parts.append(("HIGH", settings.COLOR_HUD_MUTED))
        if self.player.parry_timer > 0.0:
            parts.append((f"PARRY {self.player.parry_timer:.1f}s", (255, 214, 90)))
        elif self.player.blocking:
            parts.append(("BLOCK", settings.COLOR_COLA))
        if self.enemy.stun_timer > 0.0:
            parts.append(("STUNNED", (255, 230, 90)))
        if self.cola_timer > 0.0:
            parts.append((f"COLA {self.cola_timer:.1f}s", settings.COLOR_COLA))
        if self.corrupt_slow_timer > 0.0:
            parts.append((f"SLOW {self.corrupt_slow_timer:.1f}s", settings.COLOR_SLOW_BAR))
        if self.corrupt_timer > 0.0:
            parts.append((f"CORRUPTED {self.corrupt_timer:.1f}s", settings.COLOR_CORRUPT_BAR))
        if self.score_combo > 1.0:
            parts.append((f"COMBO x{self.score_combo:.1f}", (255, 214, 90)))

        x = 184
        for text, color in parts:
            surf = self.font.render(text, True, color)
            self.canvas.blit(surf, (x, 12))
            x += surf.get_width() + 16

        hint = self.small_font.render(
            f"WASD Move  Shift Sprint  E Repair  Q {self.player.character['ability1']}  F {self.player.character['ability2']}  Space Punch  C Climb  G/H Change  1/2/3 Difficulty",
            True,
            settings.COLOR_HUD_MUTED,
        )
        self.canvas.blit(hint, (10, settings.SCREEN_HEIGHT - 22))

        self._draw_abilities()
        self._draw_climb_prompt()
        self._draw_objective_marker()

        if self.near_generator is not None and not self.game_over and not self.paused:
            pct = int(self.near_generator.progress * 100)
            text = f"Repairing... {pct}%" if self.repairing else f"Hold E to repair ({pct}%)"
            prompt = self.font.render(text, True, settings.COLOR_HUD_TEXT)
            rect = prompt.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 60))
            pygame.draw.rect(self.canvas, settings.COLOR_HUD_BG, rect.inflate(22, 10), border_radius=6)
            pygame.draw.rect(self.canvas, settings.COLOR_GEN_OFF, rect.inflate(22, 10), 1, border_radius=6)
            self.canvas.blit(prompt, rect)

    def _draw_climb_prompt(self) -> None:
        if self.game_over or self.paused:
            return
        p = self.player
        if p.climb_timer > 0.0:
            text = "Climbing..."
        elif p.level == 1:
            text = "C: Jump down (fall = slowed)"
        elif self._adjacent_block(p.rect) is not None:
            text = "C: Climb up"
        else:
            return
        surf = self.small_font.render(text, True, settings.COLOR_HUD_TEXT)
        rect = surf.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT - 96))
        pygame.draw.rect(self.canvas, settings.COLOR_HUD_BG, rect.inflate(18, 8), border_radius=5)
        self.canvas.blit(surf, rect)

    def _draw_abilities(self) -> None:
        p = self.player
        items = (
            ("Q", p.character["ability1"].upper(), p.ability1_cd, 18.0),
            ("F", p.character["ability2"].upper(), p.ability2_cd, 24.0),
            ("SPACE", "PUNCH", p.punch_cd, settings.PUNCH_COOLDOWN),
        )
        x, y = 10, settings.SCREEN_HEIGHT - 70
        for key, name, cd, mx in items:
            box = pygame.Rect(x, y, 104, 40)
            pygame.draw.rect(self.canvas, settings.COLOR_HUD_BG, box, border_radius=5)
            if cd > 0.0:
                pygame.draw.rect(self.canvas, (44, 48, 58), (x, y, int(box.w * min(1.0, cd / mx)), box.h), border_radius=5)
            ready = cd <= 0.0
            hot = name == "PUNCH" and p.parry_timer > 0.0
            border = (255, 214, 90) if hot else (settings.COLOR_STAMINA if ready else (90, 96, 110))
            pygame.draw.rect(self.canvas, border, box, 2, border_radius=5)
            label = self.small_font.render(f"{key} {name}", True, settings.COLOR_HUD_TEXT if ready else settings.COLOR_HUD_MUTED)
            self.canvas.blit(label, (x + 8, y + 6))
            if not ready:
                t = self.small_font.render(f"{cd:.1f}s", True, settings.COLOR_HUD_MUTED)
                self.canvas.blit(t, (x + 8, y + 22))
            elif hot:
                t = self.small_font.render("PARRY!", True, (255, 214, 90))
                self.canvas.blit(t, (x + 8, y + 22))
            x += 112

    def _draw_terror_vignette(self) -> None:
        if self.terror_level <= 0.02 or self.game_over or self.paused:
            return
        freq = 9.0 if self.in_chase else 4.5
        beat = 0.5 + 0.5 * math.sin(self.anim_time * freq)
        alpha = int(min(115, self.terror_level * (45 + 55 * beat)))
        pulse_surf = self.vignette_surface
        pulse_surf.fill((0, 0, 0, 0))
        pygame.draw.rect(
            pulse_surf,
            (*settings.COLOR_TERROR_PULSE, alpha),
            pygame.Rect(0, settings.HUD_HEIGHT, settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT - settings.HUD_HEIGHT),
            18,
        )
        self.canvas.blit(pulse_surf, (0, 0))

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

    def _draw_menu(self) -> None:
        self.canvas.fill((16, 22, 30))
        title = self.big_font.render("FORSAKEN 2D", True, (244, 246, 250))
        self.canvas.blit(title, title.get_rect(center=(settings.SCREEN_WIDTH // 2, 64)))
        survivor = settings.SURVIVOR_ROSTER[self.survivor_index]
        killer = settings.KILLER_ROSTER[self.killer_index]
        map_data = settings.MAP_ROSTER[self.map_index]

        sections = [
            ("SURVIVOR", f"{survivor['name']} — {survivor['role']}", survivor["body"]),
            ("KILLER", f"{killer['name']} — {killer['role']}", killer["body"]),
            ("MODE", self.mode, settings.COLOR_GEN_OFF),
            ("BOTS", str(self.bot_count), settings.COLOR_STAMINA),
            ("MAP", map_data["name"], map_data["grass"]),
        ]
        y = 130
        for label, value, color in sections:
            pygame.draw.rect(self.canvas, (28, 36, 48), (180, y - 18, 600, 58), border_radius=10)
            pygame.draw.rect(self.canvas, color, (194, y - 4, 18, 18), border_radius=4)
            head = self.font.render(label, True, settings.COLOR_HUD_MUTED)
            val = self.font.render(value, True, settings.COLOR_HUD_TEXT)
            self.canvas.blit(head, (228, y - 10))
            self.canvas.blit(val, (340, y - 10))
            y += 82

        # Большие 2.5D-превью в меню показывают объём, тени и силуэты выбранных классов.
        pygame.draw.rect(self.canvas, (26, 34, 44), (30, 190, 140, 250), border_radius=14)
        pygame.draw.rect(self.canvas, (26, 34, 44), (790, 190, 140, 250), border_radius=14)
        preview_survivor = Player(0, 0, survivor["id"])
        preview_survivor.rect.center = (100, 330)
        preview_survivor.pos_x = 82.0
        preview_survivor.pos_y = 312.0
        preview_survivor.draw(self.canvas)

        preview_killer = Enemy(0, 0, character_id=killer["id"])
        preview_killer.rect.center = (860, 330)
        preview_killer.pos_x = 842.0
        preview_killer.pos_y = 312.0
        preview_killer.draw(self.canvas)

        survivor_label = self.small_font.render("SURVIVOR", True, settings.COLOR_HUD_MUTED)
        killer_label = self.small_font.render("KILLER", True, settings.COLOR_HUD_MUTED)
        self.canvas.blit(survivor_label, survivor_label.get_rect(center=(100, 435)))
        self.canvas.blit(killer_label, killer_label.get_rect(center=(860, 435)))

        hint = self.small_font.render(
            "Left/Right: Survivor   Up/Down: Killer   [/]: Map   L: LMS/Classic   B: Bots   Enter: Start",
            True,
            settings.COLOR_HUD_MUTED,
        )
        self.canvas.blit(hint, hint.get_rect(center=(settings.SCREEN_WIDTH // 2, 590)))
        self._present_canvas()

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
            ir = item.rect.move(-cam_x, -cam_y)
            color = (
                settings.COLOR_MEDKIT
                if item.kind == "medkit"
                else settings.COLOR_COLA
                if item.kind == "cola"
                else (122, 196, 255)
            )
            pygame.draw.rect(self.view_surface, (25, 28, 34), ir.move(3, 4), border_radius=4)
            pygame.draw.rect(self.view_surface, color, ir, border_radius=4)
            pygame.draw.rect(self.view_surface, (245, 245, 250), ir, 2, border_radius=4)

        for gen in self.generators:
            body = gen.rect.move(-cam_x, -cam_y)
            if gen is self.near_generator and not gen.done:
                pygame.draw.circle(self.view_surface, settings.COLOR_GEN_OFF, body.center, settings.GENERATOR_RANGE, 2)
            pygame.draw.rect(self.view_surface, settings.COLOR_SHADOW, body.move(4, 5), border_radius=4)
            pygame.draw.rect(self.view_surface, settings.COLOR_GEN_BODY, body, border_radius=4)
            pygame.draw.rect(self.view_surface, (200, 205, 215), body, 2, border_radius=4)
            light = settings.COLOR_GEN_DONE if gen.done else settings.COLOR_GEN_OFF
            pygame.draw.rect(self.view_surface, light, body.inflate(-20, -20), border_radius=3)
            if 0.0 < gen.progress < 1.0:
                bar = pygame.Rect(body.left, body.top - 9, body.width, 5)
                pygame.draw.rect(self.view_surface, (30, 34, 40), bar)
                pygame.draw.rect(
                    self.view_surface,
                    settings.COLOR_GEN_DONE,
                    (bar.x, bar.y, int(bar.width * gen.progress), bar.height),
                )

        depth_entities = [self.player, self.enemy]
        depth_entities.extend(bot.player for bot in self.bots if not bot.dead)
        depth_entities.sort(
            key=lambda entity: (
                entity.level,
                entity.rect.bottom,
            ),
        )
        for entity in depth_entities:
            entity.draw(self.view_surface, cam_x, cam_y)

        self.view_surface.blit(self.fog_surface, (0, 0))

        pygame.transform.smoothscale(
            self.view_surface,
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT),
            self.canvas,
        )

        self._draw_terror_vignette()
        self._draw_hud()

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
