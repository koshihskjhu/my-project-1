import heapq
import random
import pygame
import settings
from characters import draw_killer


class Enemy:
    def __init__(self, x: int, y: int, speed: float | None = None, character_id: str = "johndoe"):
        size = settings.KILLER_SIZE
        self.character_id = character_id
        self.character = next(
            (item for item in settings.KILLER_ROSTER if item["id"] == character_id),
            settings.KILLER_ROSTER[0],
        )
        self.rect = pygame.Rect(x, y, size, size)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.speed = float(speed if speed is not None else settings.KILLER_SPEED)
        self._path: list[tuple[int, int]] = []
        self._repath_timer = 0.0
        self._stuck_timer = 0.0
        self._force_path_timer = 0.0
        self.dir_x = 0.0
        self.dir_y = 1.0
        self.spike_boosted = False
        self._blocked_cache: dict[tuple[int, int], bool] = {}
        self.stun_timer = 0.0
        self.slow_timer = 0.0
        self.helpless_timer = 0.0  # Helpless: нельзя использовать способности

        # Stamina (the killer manages it independently).
        self.stamina = float(settings.KILLER_MAX_STAMINA)
        self.sprinting = False
        self.chasing = False  # True, когда цель — игрок
        self.target_sprinting = False  # цель сейчас бежит: только тогда убийца отвечает бегом
        self._random_sprint_timer = 0.0
        self._random_sprint_cooldown = random.uniform(
            settings.KILLER_RANDOM_SPRINT_INTERVAL_MIN,
            settings.KILLER_RANDOM_SPRINT_INTERVAL_MAX,
        )
        self._walls_sig: tuple[tuple[int, int, int, int], ...] | None = None
        self.ability1_cd = 0.0
        self.ability2_cd = 0.0
        self.ability1_timer = 0.0
        self.ability2_timer = 0.0
        self.slasher_slash_cd = 0.0
        self.slasher_behead_cd = 0.0
        self.slasher_gashing_cd = 0.0
        self.raging_pace_timer = 0.0
        self.raging_pace_cd = 0.0
        self.raging_stamina_cap_timer = 0.0
        self.stamina_cap = float(settings.KILLER_MAX_STAMINA)
        self.slasher_reveal_timer = 0.0
        self.slasher_attack_kind = ""
        self.slasher_attack_timer = 0.0
        self.onebyone_slash_cd = 0.0
        self.onebyone_mass_cd = 0.0
        self.onebyone_entanglement_cd = 0.0
        self.onebyone_eye_cd = 0.0
        self.onebyone_rejuvenate_cd = 0.0
        self.onebyone_windup_kind: str | None = None
        self.onebyone_windup_timer = 0.0
        self.onebyone_aim_direction = (1.0, 0.0)
        self.onebyone_attack_kind = ""
        self.onebyone_attack_timer = 0.0
        self.onebyone_reveal_timer = 0.0
        self.onebyone_speed_timer = 0.0
        self.onebyone_blindness_timer = 0.0
        self.onebyone_rejuvenate_charges = 0
        self.c00lkidd_tag_cd = 0.0
        self.c00lkidd_tag_windup = 0.0
        self.c00lkidd_tag_active = 0.0
        self.c00lkidd_tag_direction = (1.0, 0.0)
        self.c00lkidd_corrupt_cd = 0.0
        self.c00lkidd_override_cd = 0.0
        self.c00lkidd_override_charge = 0.0
        self.c00lkidd_override_windup = 0.0
        self.c00lkidd_dash_timer = 0.0
        self.c00lkidd_dash_direction = (1.0, 0.0)
        self.c00lkidd_pizza_cd = 0.0

    def _grid_size(self) -> tuple[int, int]:
        cell = settings.NAV_CELL_SIZE
        return settings.WORLD_WIDTH // cell, settings.WORLD_HEIGHT // cell

    def _is_cell_blocked(self, gx: int, gy: int, walls: list[pygame.Rect]) -> bool:
        # Стены статичны, поэтому результат кэшируется (раньше каждый поиск пути
        # заново проверял тысячи клеток против сотен стен).
        key = (gx, gy)
        cached = self._blocked_cache.get(key)
        if cached is None:
            cached = self._compute_cell_blocked(gx, gy, walls)
            self._blocked_cache[key] = cached
        return cached

    def _compute_cell_blocked(self, gx: int, gy: int, walls: list[pygame.Rect]) -> bool:
        cell = settings.NAV_CELL_SIZE
        size = self.rect.width
        off = (cell - size) // 2
        test_rect = pygame.Rect(gx * cell + off, gy * cell + off, size, size)  # убийца стоит по центру клетки
        if test_rect.left < 0 or test_rect.right > settings.WORLD_WIDTH:
            return True
        if test_rect.top < 0 or test_rect.bottom > settings.WORLD_HEIGHT:
            return True
        return test_rect.collidelist(walls) != -1

    def _nearest_open_cell(
        self,
        origin: tuple[int, int],
        walls: list[pygame.Rect],
        max_radius: int = 8,
    ) -> tuple[int, int] | None:
        cols, rows = self._grid_size()
        ox, oy = origin
        for radius in range(max_radius + 1):
            for gy in range(oy - radius, oy + radius + 1):
                for gx in range(ox - radius, ox + radius + 1):
                    if max(abs(gx - ox), abs(gy - oy)) != radius:
                        continue
                    if (
                        0 <= gx < cols
                        and 0 <= gy < rows
                        and not self._is_cell_blocked(gx, gy, walls)
                    ):
                        return gx, gy
        return None

    def _recover_from_walls(self, walls: list[pygame.Rect]) -> None:
        if self.rect.collidelist(walls) == -1:
            return
        cell = settings.NAV_CELL_SIZE
        start = (self.rect.centerx // cell, self.rect.centery // cell)
        destination = self._nearest_open_cell(start, walls)
        if destination is None:
            return
        self.set_center(
            destination[0] * cell + cell // 2,
            destination[1] * cell + cell // 2,
        )

    def _has_clear_line(
        self,
        target: pygame.Rect,
        walls: list[pygame.Rect],
        max_distance: float | None = None,
    ) -> bool:
        start = self.rect.center
        end = target.center
        dx, dy = end[0] - start[0], end[1] - start[1]
        if max_distance is not None and dx * dx + dy * dy > max_distance ** 2:
            return False
        w, h = self.rect.size
        return not any(wall.inflate(w, h).clipline(start, end) for wall in walls)

    def _find_path(
        self,
        start: tuple[int, int],
        goal: tuple[int, int],
        walls: list[pygame.Rect],
    ) -> list[tuple[int, int]]:
        sig = tuple(
            (wall.x, wall.y, wall.width, wall.height)
            for wall in walls
        )
        if sig != self._walls_sig:
            self._walls_sig = sig
            self._blocked_cache.clear()
        cols, rows = self._grid_size()
        if not (0 <= start[0] < cols and 0 <= start[1] < rows):
            return []
        if not (0 <= goal[0] < cols and 0 <= goal[1] < rows):
            return []

        if self._is_cell_blocked(*start, walls):
            start = self._nearest_open_cell(start, walls)
            if start is None:
                return []
        if self._is_cell_blocked(*goal, walls):
            goal = self._nearest_open_cell(goal, walls)
            if goal is None:
                return []

        if start == goal:
            return [goal]

        open_heap: list[tuple[int, tuple[int, int]]] = [(0, start)]
        came_from: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
        g_score: dict[tuple[int, int], int] = {start: 0}

        neighbors = ((1, 0), (-1, 0), (0, 1), (0, -1))
        while open_heap:
            _, current = heapq.heappop(open_heap)
            if current == goal:
                path: list[tuple[int, int]] = []
                node: tuple[int, int] | None = current
                while node is not None and node != start:
                    path.append(node)
                    node = came_from[node]
                path.reverse()
                return path

            for dx, dy in neighbors:
                nx, ny = current[0] + dx, current[1] + dy
                if not (0 <= nx < cols and 0 <= ny < rows):
                    continue
                nxt = (nx, ny)
                if nxt in g_score:
                    continue
                if self._is_cell_blocked(nx, ny, walls):
                    continue
                tentative_g = g_score[current] + 1
                g_score[nxt] = tentative_g
                came_from[nxt] = current
                h = abs(goal[0] - nx) + abs(goal[1] - ny)
                heapq.heappush(open_heap, (tentative_g + h, nxt))

        return []

    def _move_with_walls(
        self,
        amount: float,
        axis: str,
        walls: list[pygame.Rect],
        blocking_rects: list[pygame.Rect] | None = None,
    ) -> None:
        colliders = walls + (blocking_rects or [])
        if axis == "x":
            self.pos_x += amount
            self.pos_x = max(0.0, min(self.pos_x, float(settings.WORLD_WIDTH - self.rect.width)))
            self.rect.x = int(round(self.pos_x))
            for wall in colliders:
                if self.rect.colliderect(wall):
                    if amount > 0:
                        self.rect.right = wall.left
                    elif amount < 0:
                        self.rect.left = wall.right
                    self.pos_x = float(self.rect.x)
        else:
            self.pos_y += amount
            self.pos_y = max(0.0, min(self.pos_y, float(settings.WORLD_HEIGHT - self.rect.height)))
            self.rect.y = int(round(self.pos_y))
            for wall in colliders:
                if self.rect.colliderect(wall):
                    if amount > 0:
                        self.rect.bottom = wall.top
                    elif amount < 0:
                        self.rect.top = wall.bottom
                    self.pos_y = float(self.rect.y)

    def set_center(self, cx: float, cy: float) -> None:
        self.rect.center = (int(cx), int(cy))
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)
        self._path.clear()
        self._stuck_timer = 0.0
        self._force_path_timer = 0.0

    def _update_stamina(self, dt: float, target_dist: float) -> float:
        """Use stamina for pursuit sprints and occasional independent bursts."""
        self._random_sprint_timer = max(0.0, self._random_sprint_timer - dt)
        self._random_sprint_cooldown -= dt
        if self._random_sprint_cooldown <= 0.0:
            self._random_sprint_cooldown = random.uniform(
                settings.KILLER_RANDOM_SPRINT_INTERVAL_MIN,
                settings.KILLER_RANDOM_SPRINT_INTERVAL_MAX,
            )
            if (
                target_dist > settings.KILLER_SPRINT_MIN_DIST
                and self.stamina >= settings.KILLER_SPRINT_START
                and random.random() < settings.KILLER_RANDOM_SPRINT_CHANCE
            ):
                self._random_sprint_timer = random.uniform(
                    settings.KILLER_RANDOM_SPRINT_DURATION_MIN,
                    settings.KILLER_RANDOM_SPRINT_DURATION_MAX,
                )

        pursuit_sprint = (
            self.chasing
            and self.target_sprinting
            and settings.KILLER_SPRINT_MIN_DIST <= target_dist <= settings.KILLER_SPRINT_MAX_DIST
        )
        random_sprint = (
            self._random_sprint_timer > 0.0
            and target_dist > settings.KILLER_SPRINT_MIN_DIST
        )
        wants_sprint = pursuit_sprint or random_sprint
        if self.sprinting:
            if not wants_sprint or self.stamina <= settings.KILLER_STAMINA_RESERVE:
                self.sprinting = False
        elif wants_sprint and self.stamina >= settings.KILLER_SPRINT_START:
            self.sprinting = True

        if self.raging_pace_timer > 0.0:
            self.sprinting = False
            self.stamina = min(self.stamina_cap, self.stamina + settings.KILLER_STAMINA_REGEN * dt)
            return 1.0
        if self.sprinting:
            self.stamina = max(0.0, self.stamina - settings.KILLER_STAMINA_DRAIN * dt)
            return settings.KILLER_SPRINT_MULT
        self.stamina = min(self.stamina_cap, self.stamina + settings.KILLER_STAMINA_REGEN * dt)
        return 1.0

    def use_ability1(self) -> bool:
        if self.ability1_cd > 0.0:
            return False
        self.ability1_cd = 16.0
        self.ability1_timer = 3.0
        return True

    def use_ability2(self) -> bool:
        if self.ability2_cd > 0.0:
            return False
        self.ability2_cd = 24.0
        self.ability2_timer = 5.0
        return True

    def knockback(self, dx: float, dy: float, distance: float, walls: list[pygame.Rect]) -> None:
        length = (dx * dx + dy * dy) ** 0.5
        if length <= 0.0:
            dx, dy, length = -self.dir_x, -self.dir_y, 1.0
        ux, uy = dx / length, dy / length
        moved = 0.0
        while moved < distance:
            step = min(8.0, distance - moved)
            self._move_with_walls(ux * step, "x", walls)
            self._move_with_walls(uy * step, "y", walls)
            moved += step
        self._path.clear()
        self._repath_timer = 0.0

    def update(
        self,
        dt: float,
        target_rect: pygame.Rect,
        walls: list[pygame.Rect],
        blocking_rects: list[pygame.Rect] | None = None,
    ) -> None:
        self.ability1_cd = max(0.0, self.ability1_cd - dt)
        self.ability2_cd = max(0.0, self.ability2_cd - dt)
        self.ability1_timer = max(0.0, self.ability1_timer - dt)
        self.ability2_timer = max(0.0, self.ability2_timer - dt)
        self.slasher_slash_cd = max(0.0, self.slasher_slash_cd - dt)
        self.slasher_behead_cd = max(0.0, self.slasher_behead_cd - dt)
        self.slasher_gashing_cd = max(0.0, self.slasher_gashing_cd - dt)
        self.raging_pace_cd = max(0.0, self.raging_pace_cd - dt)
        self.raging_pace_timer = max(0.0, self.raging_pace_timer - dt)
        self.slasher_reveal_timer = max(0.0, self.slasher_reveal_timer - dt)
        self.slasher_attack_timer = max(0.0, self.slasher_attack_timer - dt)
        if self.raging_pace_timer > 0.0:
            self.raging_stamina_cap_timer = max(0.0, self.raging_stamina_cap_timer - dt)
            cap_ratio = self.raging_stamina_cap_timer / settings.SLASHER_RAGE_STAMINA_CAP_TIME
            self.stamina_cap = settings.SLASHER_RAGE_STAMINA_CAP + (
                settings.KILLER_MAX_STAMINA - settings.SLASHER_RAGE_STAMINA_CAP
            ) * cap_ratio
            self.stamina = min(self.stamina, self.stamina_cap)
            self.stun_timer = 0.0
        else:
            self.stamina_cap = float(settings.KILLER_MAX_STAMINA)
            self.raging_stamina_cap_timer = 0.0
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.helpless_timer = max(0.0, self.helpless_timer - dt)
        self._force_path_timer = max(0.0, self._force_path_timer - dt)
        self._recover_from_walls(walls)
        if self.stun_timer > 0.0:
            self.stun_timer = max(0.0, self.stun_timer - dt)
            self.sprinting = False
            self.stamina = min(settings.KILLER_MAX_STAMINA, self.stamina + settings.KILLER_STAMINA_REGEN * dt)
            return
        if self.character_id == "c00lkidd" and self.c00lkidd_dash_timer > 0.0:
            dx, dy = self.c00lkidd_dash_direction
            self.dir_x, self.dir_y = dx, dy
            step = self.speed * 60.0 * dt
            self._move_with_walls(dx * step, "x", walls, blocking_rects)
            self._move_with_walls(dy * step, "y", walls, blocking_rects)
            self.c00lkidd_dash_timer = max(0.0, self.c00lkidd_dash_timer - dt)
            self.sprinting = False
            return
        cell = settings.NAV_CELL_SIZE
        tdist = (
            (target_rect.centerx - self.rect.centerx) ** 2 + (target_rect.centery - self.rect.centery) ** 2
        ) ** 0.5
        # На возвышенности препятствий нет — идёт напрямик
        if self._force_path_timer <= 0.0 and self._has_clear_line(
            target_rect,
            walls,
            settings.KILLER_DIRECT_CHASE_DIST,
        ):
            self._path.clear()
            self._repath_timer = 0.0
            dx = target_rect.centerx - self.rect.centerx
            dy = target_rect.centery - self.rect.centery
            dist = (dx * dx + dy * dy) ** 0.5
        else:
            self._repath_timer -= dt
            if self._repath_timer <= 0.0:
                self._repath_timer = 0.15
                start_cell = (self.rect.centerx // cell, self.rect.centery // cell)
                goal_cell = (target_rect.centerx // cell, target_rect.centery // cell)
                self._path = self._find_path(start_cell, goal_cell, walls)

            if self._path:
                tx, ty = self._path[0]
                target_x = float(tx * cell + (cell - self.rect.width) // 2)
                target_y = float(ty * cell + (cell - self.rect.height) // 2)
                dx = target_x - self.pos_x
                dy = target_y - self.pos_y
                dist = (dx * dx + dy * dy) ** 0.5
                if dist < 5.0 and len(self._path) > 1:
                    self._path.pop(0)
                    tx, ty = self._path[0]
                    target_x = float(tx * cell + (cell - self.rect.width) // 2)
                    target_y = float(ty * cell + (cell - self.rect.height) // 2)
                    dx = target_x - self.pos_x
                    dy = target_y - self.pos_y
                    dist = (dx * dx + dy * dy) ** 0.5
            else:
                dx = target_rect.centerx - self.rect.centerx
                dy = target_rect.centery - self.rect.centery
                dist = (dx * dx + dy * dy) ** 0.5

        sprint = self._update_stamina(dt, tdist)
        if dist > 0.0:
            old_x, old_y = self.pos_x, self.pos_y
            self.dir_x = dx / dist
            self.dir_y = dy / dist
            slow = settings.SLOWNESS_II_MULT if self.slow_timer > 0.0 else 1.0
            step = min(self.speed * slow * sprint * 60.0 * dt, dist)
            self._move_with_walls(self.dir_x * step, "x", walls, blocking_rects)
            self._move_with_walls(self.dir_y * step, "y", walls, blocking_rects)
            moved = ((self.pos_x - old_x) ** 2 + (self.pos_y - old_y) ** 2) ** 0.5
            if moved < 0.5 and dist > 4.0:
                self._stuck_timer += dt
                if self._stuck_timer >= settings.KILLER_STUCK_REPATH_TIME:
                    self._path.clear()
                    self._repath_timer = 0.0
                    self._force_path_timer = 0.75
                    self._stuck_timer = 0.0
            else:
                self._stuck_timer = 0.0

    def draw(self, screen: pygame.Surface, cam_x: int = 0, cam_y: int = 0) -> None:
        if draw_killer(self, screen, cam_x, cam_y):  # модели из characters.py
            return
        base_rect = self.rect.move(-cam_x, -cam_y)
        depth_scale = 1.0 + max(0.0, base_rect.centery / 426.0) * settings.DEPTH_SCALE_RANGE
        model_w = int(50 * settings.MODEL_SCALE * depth_scale)
        model_h = int(64 * settings.MODEL_SCALE * depth_scale)
        cx, bottom = base_rect.centerx, base_rect.bottom
        left, top = cx - model_w // 2, bottom - model_h

        pygame.draw.ellipse(screen, (18, 20, 26), (cx - model_w // 2, bottom - 5, model_w, 15))
        pygame.draw.ellipse(screen, (74, 58, 68), (cx - model_w // 2 + 5, bottom - 3, model_w - 10, 8))

        body = self.character["body"]
        outline = self.character["outline"]
        accent = self.character["accent"]
        if self.spike_boosted:
            body = tuple(min(255, c + 28) for c in body)

        leg_w = max(11, model_w // 5)
        pygame.draw.rect(screen, tuple(max(0, c - 42) for c in body), (left + model_w // 2 - leg_w - 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), border_radius=5)
        pygame.draw.rect(screen, tuple(max(0, c - 42) for c in body), (cx + 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), border_radius=5)
        pygame.draw.rect(screen, outline, (left + model_w // 2 - leg_w - 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), 2, border_radius=5)
        pygame.draw.rect(screen, outline, (cx + 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), 2, border_radius=5)

        torso = pygame.Rect(left + model_w // 6, top + model_h * 29 // 100, model_w * 2 // 3, model_h * 47 // 100)
        pygame.draw.rect(screen, body, torso, border_radius=8)
        pygame.draw.rect(screen, outline, torso, 3, border_radius=8)
        pygame.draw.rect(screen, tuple(min(255, c + 18) for c in body), (torso.left + 5, torso.top + 7, torso.width - 10, 6), border_radius=3)

        # Деформированные руки и характерные атрибуты каждого убийцы.
        arm_y = torso.centery
        claw_len = model_w // 3
        pygame.draw.line(screen, outline, (torso.left, arm_y), (torso.left - claw_len // 2, arm_y + claw_len // 2), 11)
        pygame.draw.line(screen, body, (torso.left, arm_y), (torso.left - claw_len // 2, arm_y + claw_len // 2), 7)
        right_hand = (torso.right + claw_len // 2, arm_y + claw_len // 2)
        pygame.draw.line(screen, outline, (torso.right, arm_y), right_hand, 12)
        pygame.draw.line(screen, accent, (torso.right, arm_y), right_hand, 7)

        head_r = max(13, model_w // 4)
        head_center = (cx, top + head_r)
        pygame.draw.circle(screen, tuple(min(255, c + 18) for c in body), head_center, head_r)
        pygame.draw.circle(screen, outline, head_center, head_r, 3)
        eye_x = int(cx + self.dir_x * head_r // 2)
        eye_y = int(head_center[1] + self.dir_y * 3)
        pygame.draw.circle(screen, accent, (eye_x, eye_y), max(4, head_r // 3))
        pygame.draw.circle(screen, (48, 12, 18), (eye_x, eye_y), max(4, head_r // 3), 2)

        if self.character_id == "johndoe":
            pygame.draw.rect(screen, (48, 14, 32), (torso.left + 5, torso.bottom - 20, torso.width - 10, 13), border_radius=4)
            for i in range(3):
                pygame.draw.polygon(screen, settings.COLOR_CORRUPT_SPIKE, (
                    (right_hand[0] - 10 + i * 7, right_hand[1]),
                    (right_hand[0] - 5 + i * 7, right_hand[1] - 18),
                    (right_hand[0] + i * 7, right_hand[1]),
                ))
        elif self.character_id == "c00lkidd":
            pygame.draw.circle(screen, accent, head_center, head_r // 2)
            pygame.draw.rect(screen, accent, (torso.left + 7, torso.top + 8, torso.width - 14, 7), border_radius=3)
        elif self.character_id == "1x1":
            pygame.draw.rect(screen, accent, (torso.left + 5, torso.centery - 3, torso.width - 10, 6))
            pygame.draw.polygon(screen, outline, ((cx, top - 8), (cx - 10, top + 12), (cx + 10, top + 12)))
        elif self.character_id == "noli":
            pygame.draw.circle(screen, accent, head_center, head_r - 3, 3)
            pygame.draw.circle(screen, (54, 24, 84), head_center, 5)
        elif self.character_id == "slasher":
            pygame.draw.rect(screen, accent, (head_center[0] - head_r - 3, head_center[1] - 12, head_r * 2 + 6, 10), border_radius=4)
            pygame.draw.rect(screen, outline, (torso.right - 8, torso.top + 5, 8, 34), border_radius=3)
        elif self.character_id == "nosferatu":
            pygame.draw.polygon(screen, accent, ((cx - head_r + 3, top + 7), (cx - head_r - 5, top - 7), (cx - 5, top + 5)))
            pygame.draw.polygon(screen, accent, ((cx + head_r - 3, top + 7), (cx + head_r + 5, top - 7), (cx + 5, top + 5)))
        elif self.character_id == "guest666":
            pygame.draw.polygon(screen, accent, ((cx - 16, top), (cx - 24, top - 16), (cx - 7, top - 5)))
            pygame.draw.polygon(screen, accent, ((cx + 16, top), (cx + 24, top - 16), (cx + 7, top - 5)))
        elif self.character_id == "azure":
            pygame.draw.polygon(screen, accent, (
                (torso.left - 8, torso.top),
                (torso.left - 22, torso.top - 20),
                (torso.left - 3, torso.top - 5),
            ))

        if self.stun_timer > 0.0:
            pygame.draw.ellipse(screen, (255, 230, 90), (cx - model_w // 2 - 12, top - 14, model_w + 24, model_h + 28), 3)

        bar = pygame.Rect(left, top - 10, model_w, 5)
        pygame.draw.rect(screen, (30, 34, 40), bar)
        ratio = max(0.0, min(1.0, self.stamina / settings.KILLER_MAX_STAMINA))
        pygame.draw.rect(screen, (255, 190, 70) if self.sprinting else (150, 160, 175), (bar.x, bar.y, int(bar.width * ratio), bar.height))
