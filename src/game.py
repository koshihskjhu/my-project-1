import random
import pygame
import settings
from enemy import Enemy
from player import Player


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(settings.GAME_TITLE)

        self.view_surface = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT))
        self.fog_surface = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT), pygame.SRCALPHA)
        self.explored_mask = pygame.Surface((settings.WORLD_WIDTH, settings.WORLD_HEIGHT), pygame.SRCALPHA)
        self.vision_cutout = pygame.Surface((settings.VIEW_WIDTH, settings.VIEW_HEIGHT), pygame.SRCALPHA)
        self.canvas = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT))

        self.fullscreen = settings.FULLSCREEN
        self.screen = self._create_window(settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)

        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 26)
        self.big_font = pygame.font.SysFont(None, 44)
        self.running = True

        ww, wh = settings.WORLD_WIDTH, settings.WORLD_HEIGHT
        b = 36

        self.border_walls = [
            pygame.Rect(0, 0, ww, b),
            pygame.Rect(0, wh - b, ww, b),
            pygame.Rect(0, 0, b, wh),
            pygame.Rect(ww - b, 0, b, wh),
        ]

        self.paths = [
            pygame.Rect(220, 596, 1480, 88),
            pygame.Rect(922, 140, 88, 1000),
            pygame.Rect(340, 260, 88, 760),
            pygame.Rect(1420, 220, 88, 840),
            pygame.Rect(340, 260, 1168, 76),
            pygame.Rect(340, 944, 1168, 76),
        ]

        self.center_block = pygame.Rect(904, 578, 124, 124)

        self.left_tower_parts = [
            pygame.Rect(236, 440, 84, 44),
            pygame.Rect(408, 440, 84, 44),
            pygame.Rect(236, 684, 84, 44),
            pygame.Rect(408, 684, 84, 44),
            pygame.Rect(236, 484, 44, 68),
            pygame.Rect(236, 616, 44, 68),
            pygame.Rect(448, 484, 44, 68),
            pygame.Rect(448, 616, 44, 68),
        ]

        self.purple_zone = pygame.Rect(1160, 120, 210, 340)
        self.right_upper_block = pygame.Rect(1540, 120, 310, 290)
        self.right_lower_block = pygame.Rect(1360, 790, 490, 420)
        self.bridge_rect = pygame.Rect(1570, 410, 112, 380)

        self.cover_walls = [
            pygame.Rect(120, 130, 220, 26),
            pygame.Rect(120, 130, 26, 190),
            pygame.Rect(220, 210, 26, 110),
            pygame.Rect(560, 150, 26, 150),
            pygame.Rect(560, 274, 130, 26),
            pygame.Rect(480, 350, 140, 56),
            pygame.Rect(740, 420, 96, 24),
            pygame.Rect(740, 420, 24, 84),
            pygame.Rect(920, 350, 140, 58),
            pygame.Rect(540, 780, 24, 110),
            pygame.Rect(540, 866, 108, 24),
            pygame.Rect(380, 1040, 24, 90),
            pygame.Rect(380, 1106, 280, 24),
            pygame.Rect(680, 1060, 170, 76),
            pygame.Rect(900, 1050, 28, 170),
            pygame.Rect(1040, 890, 140, 64),
        ]

        self.brown_props = [
            pygame.Rect(710, 110, 160, 66),
            pygame.Rect(928, 736, 76, 36),
            pygame.Rect(1360, 120, 160, 340),
            pygame.Rect(72, 1080, 220, 120),
        ]

        self.floor_dots = [
            ((276, 192), (72, 224, 240)),
            ((492, 236), (224, 214, 92)),
            ((388, 324), (178, 214, 174)),
            ((704, 356), (178, 214, 174)),
            ((828, 304), (224, 214, 92)),
            ((592, 516), (178, 214, 174)),
            ((776, 572), (224, 214, 92)),
            ((844, 772), (178, 214, 174)),
            ((972, 844), (224, 214, 92)),
            ((288, 964), (224, 214, 92)),
            ((264, 1052), (72, 224, 240)),
            ((488, 1084), (178, 214, 174)),
            ((832, 1132), (72, 224, 240)),
            ((1152, 1112), (224, 214, 92)),
        ]

        self.bushes = [
            pygame.Rect(630, 520, 48, 48),
            pygame.Rect(770, 710, 46, 46),
            pygame.Rect(1080, 740, 48, 48),
            pygame.Rect(220, 880, 52, 52),
            pygame.Rect(1220, 210, 50, 50),
            pygame.Rect(1220, 350, 50, 50),
            pygame.Rect(1260, 145, 44, 44),
            pygame.Rect(1220, 1080, 54, 54),
        ]

        self.trees = [
            (130, 510, 28),
            (660, 420, 26),
            (1130, 540, 30),
            (520, 1190, 28),
            (1260, 680, 26),
        ]

        self.walls = (
            self.border_walls
            + [self.center_block]
            + self.left_tower_parts
            + [self.right_upper_block, self.right_lower_block]
            + self.cover_walls
            + self.brown_props
        )

        self.cam_x = 0.0
        self.cam_y = 0.0
        self.reset()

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

    def _spawn_relics(self) -> list[pygame.Rect]:
        relics: list[pygame.Rect] = []
        attempts = 0
        while len(relics) < settings.RELIC_COUNT and attempts < 2000:
            attempts += 1
            rect = pygame.Rect(
                random.randint(80, settings.WORLD_WIDTH - 100),
                random.randint(80, settings.WORLD_HEIGHT - 100),
                22,
                22,
            )
            if rect.colliderect(self.player.rect) or rect.colliderect(self.enemy.rect):
                continue
            if any(rect.colliderect(w) for w in self.walls):
                continue
            if any(rect.colliderect(r) for r in relics):
                continue
            relics.append(rect)
        return relics

    def reset(self) -> None:
        self.player = Player(360, 290)
        self.enemy = Enemy(1440, 620)
        self.relics = self._spawn_relics()
        self.collected = 0
        self.wave = 1
        self.score = 0.0
        self.time_left = settings.ROUND_TIME_LIMIT
        self.game_over = False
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
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self._toggle_fullscreen()
                elif event.key == pygame.K_r and self.game_over:
                    self.reset()

    def update(self, dt: float) -> None:
        if self.game_over:
            return

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys, self.walls)
        self.enemy.update(dt, self.player.rect, self.walls)
        self._update_camera(dt)
        self._update_fog()

        self.score += dt
        self.time_left = max(0.0, self.time_left - dt)

        for relic in self.relics[:]:
            if self.player.rect.colliderect(relic):
                self.relics.remove(relic)
                self.collected += 1
                self.score += 15.0

        if not self.relics:
            self.wave += 1
            self.enemy.speed += settings.KILLER_SPEED_STEP
            self.relics = self._spawn_relics()

        if self.player.rect.colliderect(self.enemy.rect):
            self.player.take_damage(settings.PLAYER_HIT_DAMAGE)
            if self.player.hp <= 0:
                self.game_over = True
                self.status_text = "CAUGHT BY THE KILLER — Press R to Restart"

        if self.time_left <= 0 and not self.game_over:
            self.game_over = True
            self.status_text = "TIME UP — Press R to Restart"

    def draw_map(self) -> None:
        cam_x = int(round(self.cam_x))
        cam_y = int(round(self.cam_y))
        view = pygame.Rect(cam_x, cam_y, settings.VIEW_WIDTH, settings.VIEW_HEIGHT)

        self.view_surface.fill(settings.COLOR_GRASS)

        for gy in range(0, settings.WORLD_HEIGHT, 128):
            for gx in range(0, settings.WORLD_WIDTH, 128):
                tile = pygame.Rect(gx, gy, 128, 128)
                if tile.colliderect(view) and ((gx // 128 + gy // 128) % 2 == 0):
                    pygame.draw.rect(self.view_surface, settings.COLOR_GRASS_ALT, tile.move(-cam_x, -cam_y))

        for path in self.paths:
            if path.inflate(12, 12).colliderect(view):
                pygame.draw.rect(self.view_surface, settings.COLOR_DIRT_EDGE, path.inflate(6, 6).move(-cam_x, -cam_y))
                pygame.draw.rect(self.view_surface, settings.COLOR_DIRT_PATH, path.move(-cam_x, -cam_y))

        if self.purple_zone.colliderect(view):
            pygame.draw.rect(self.view_surface, settings.COLOR_PURPLE_ZONE, self.purple_zone.move(-cam_x, -cam_y))
            pygame.draw.rect(self.view_surface, (72, 60, 82), self.purple_zone.move(-cam_x, -cam_y), 3)

        for pos, col in self.floor_dots:
            sx, sy = pos[0] - cam_x, pos[1] - cam_y
            if -20 <= sx <= settings.VIEW_WIDTH + 20 and -20 <= sy <= settings.VIEW_HEIGHT + 20:
                pygame.draw.circle(self.view_surface, col, (sx, sy), 7)

        for item in self.brown_props:
            if item.inflate(16, 16).colliderect(view):
                pygame.draw.rect(self.view_surface, (44, 28, 18), item.move(8 - cam_x, 10 - cam_y))
                pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_ROOF, item.move(-cam_x, -cam_y))
                pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_TRIM, item.move(-cam_x, -cam_y), 3)

        for part in self.left_tower_parts:
            if part.inflate(16, 16).colliderect(view):
                pygame.draw.rect(self.view_surface, (34, 38, 44), part.move(6 - cam_x, 8 - cam_y))
                pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_DARK, part.move(-cam_x, -cam_y))
                pygame.draw.rect(self.view_surface, (96, 104, 118), part.move(-cam_x, -cam_y), 2)

        if self.right_upper_block.inflate(16, 16).colliderect(view):
            pygame.draw.rect(self.view_surface, (44, 28, 18), self.right_upper_block.move(8 - cam_x, 10 - cam_y))
            pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_ROOF, self.right_upper_block.move(-cam_x, -cam_y))
            pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_TRIM, self.right_upper_block.move(-cam_x, -cam_y), 3)

        if self.right_lower_block.inflate(16, 16).colliderect(view):
            pygame.draw.rect(self.view_surface, (44, 28, 18), self.right_lower_block.move(8 - cam_x, 10 - cam_y))
            pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_ROOF, self.right_lower_block.move(-cam_x, -cam_y))
            pygame.draw.rect(self.view_surface, settings.COLOR_BUILDING_TRIM, self.right_lower_block.move(-cam_x, -cam_y), 3)

        if self.bridge_rect.colliderect(view):
            b_draw = self.bridge_rect.move(-cam_x, -cam_y)
            pygame.draw.rect(self.view_surface, (86, 22, 22), b_draw.move(6, 8))
            pygame.draw.rect(self.view_surface, settings.COLOR_BRIDGE, b_draw)
            for y in range(self.bridge_rect.top + 12, self.bridge_rect.bottom - 8, 28):
                pygame.draw.rect(
                    self.view_surface,
                    (215, 215, 215),
                    pygame.Rect(b_draw.left + 10, y - cam_y, b_draw.width - 20, 14),
                )

        for wall in self.cover_walls:
            if wall.inflate(12, 12).colliderect(view):
                pygame.draw.rect(self.view_surface, settings.COLOR_WALL_SHADOW, wall.move(4 - cam_x, 6 - cam_y))
                pygame.draw.rect(self.view_surface, settings.COLOR_WALL_LIGHT, wall.move(-cam_x, -cam_y))
                pygame.draw.rect(self.view_surface, (112, 108, 100), wall.move(-cam_x, -cam_y), 2)

        if self.center_block.inflate(16, 16).colliderect(view):
            c_draw = self.center_block.move(-cam_x, -cam_y)
            pygame.draw.rect(self.view_surface, (82, 64, 18), self.center_block.move(8 - cam_x, 12 - cam_y))
            pygame.draw.rect(self.view_surface, settings.COLOR_CENTER_YELLOW, c_draw)
            pygame.draw.rect(self.view_surface, (142, 114, 24), c_draw, 4)

        for bush in self.bushes:
            if bush.inflate(16, 16).colliderect(view):
                r = bush.width // 2
                pygame.draw.circle(self.view_surface, (18, 38, 22), (bush.centerx + 4 - cam_x, bush.centery + 6 - cam_y), r)
                pygame.draw.circle(self.view_surface, settings.COLOR_BUSH, (bush.centerx - cam_x, bush.centery - cam_y), r)

        for tx, ty, tr in self.trees:
            if -tr * 2 <= tx - cam_x <= settings.VIEW_WIDTH + tr * 2 and -tr * 2 <= ty - cam_y <= settings.VIEW_HEIGHT + tr * 2:
                sx, sy = tx - cam_x, ty - cam_y
                pygame.draw.circle(self.view_surface, (16, 32, 20), (sx + 5, sy + 7), tr)
                pygame.draw.circle(self.view_surface, settings.COLOR_TREE_CANOPY, (sx, sy), tr)
                pygame.draw.circle(self.view_surface, settings.COLOR_TREE_TRUNK, (sx, sy), max(6, tr // 3))

        for border in self.border_walls:
            if border.colliderect(view):
                pygame.draw.rect(self.view_surface, settings.COLOR_BORDER, border.move(-cam_x, -cam_y))

    def draw(self) -> None:
        cam_x = int(round(self.cam_x))
        cam_y = int(round(self.cam_y))

        self.draw_map()

        for relic in self.relics:
            pygame.draw.rect(self.view_surface, settings.COLOR_RELIC, relic.move(-cam_x, -cam_y), border_radius=5)

        self.player.draw(self.view_surface, cam_x, cam_y)
        self.enemy.draw(self.view_surface, cam_x, cam_y)

        self.view_surface.blit(self.fog_surface, (0, 0))

        pygame.transform.smoothscale(
            self.view_surface,
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT),
            self.canvas,
        )

        hud_bar = pygame.Rect(0, 0, settings.SCREEN_WIDTH, 40)
        pygame.draw.rect(self.canvas, settings.COLOR_HUD_BG, hud_bar)

        hud = self.font.render(
            f"HP: {self.player.hp}   Stamina: {int(self.player.stamina)}   "
            f"Relics: {self.collected}   Wave: {self.wave}   "
            f"Time: {int(self.time_left)}s   Score: {int(self.score)}   [F11 Fullscreen]",
            True,
            settings.COLOR_HUD_TEXT,
        )
        self.canvas.blit(hud, (14, 10))

        if self.game_over:
            overlay = pygame.Surface((settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 175))
            self.canvas.blit(overlay, (0, 0))
            msg = self.big_font.render(self.status_text, True, settings.COLOR_HUD_TEXT)
            self.canvas.blit(msg, msg.get_rect(center=(settings.SCREEN_WIDTH // 2, settings.SCREEN_HEIGHT // 2)))

        self._present_canvas()

    def run(self) -> None:
        while self.running:
            dt = min(0.1, self.clock.tick(settings.FPS) / 1000.0)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()