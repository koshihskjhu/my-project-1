import heapq
import pygame
import settings


class Enemy:
    def __init__(self, x: int, y: int, speed: float | None = None):
        size = settings.KILLER_SIZE
        self.rect = pygame.Rect(x, y, size, size)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.speed = float(speed if speed is not None else settings.KILLER_SPEED)
        self._path: list[tuple[int, int]] = []
        self._repath_timer = 0.0
        self.dir_x = 0.0
        self.dir_y = 1.0
        self.spike_boosted = False
        self._blocked_cache: dict[tuple[int, int], bool] = {}
        self.stun_timer = 0.0
        self.slow_timer = 0.0
        self.helpless_timer = 0.0  # Helpless: нельзя использовать способности

        # Высота и стамина (убийца сам следит за ней)
        self.level = 0
        self.climb_timer = 0.0
        self.climb_block: pygame.Rect | None = None
        self.stamina = float(settings.KILLER_MAX_STAMINA)
        self.sprinting = False
        self.chasing = False  # True, когда цель — игрок
        self.target_sprinting = False  # цель сейчас бежит: только тогда убийца отвечает бегом
        self._walls_sig: tuple[int, int] | None = None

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

    def _has_clear_line(self, target: pygame.Rect, walls: list[pygame.Rect]) -> bool:
        start = self.rect.center
        end = target.center
        dx, dy = end[0] - start[0], end[1] - start[1]
        if dx * dx + dy * dy > settings.KILLER_DIRECT_CHASE_DIST ** 2:
            return False
        w, h = self.rect.size
        return not any(wall.inflate(w, h).clipline(start, end) for wall in walls)

    def _find_path(
        self,
        start: tuple[int, int],
        goal: tuple[int, int],
        walls: list[pygame.Rect],
    ) -> list[tuple[int, int]]:
        sig = (id(walls), len(walls))
        if sig != self._walls_sig:
            self._walls_sig = sig
            self._blocked_cache.clear()
        cols, rows = self._grid_size()
        if not (0 <= start[0] < cols and 0 <= start[1] < rows):
            return []
        if not (0 <= goal[0] < cols and 0 <= goal[1] < rows):
            return []

        if self._is_cell_blocked(goal[0], goal[1], walls):
            best = None
            best_d = 10 ** 9
            for r in range(max(0, goal[1] - 3), min(rows, goal[1] + 4)):
                for c in range(max(0, goal[0] - 3), min(cols, goal[0] + 4)):
                    if not self._is_cell_blocked(c, r, walls):
                        d = abs(c - goal[0]) + abs(r - goal[1])
                        if d < best_d:
                            best_d = d
                            best = (c, r)
            if best is None:
                return []
            goal = best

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

    def _move_with_walls(self, amount: float, axis: str, walls: list[pygame.Rect]) -> None:
        if axis == "x":
            self.pos_x += amount
            self.pos_x = max(0.0, min(self.pos_x, float(settings.WORLD_WIDTH - self.rect.width)))
            self.rect.x = int(round(self.pos_x))
            for wall in walls:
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
            for wall in walls:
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

    def on_fall(self) -> None:
        pass  # убийца при падении не замедляется

    def _update_stamina(self, dt: float, target_dist: float) -> float:
        """Убийца сам решает, когда бежать: только в погоне за бегущим выжившим, на средней дистанции и пока хватает
        стамины. Бросает бег заранее (запас), чтобы не уйти в ноль, и отдыхает, когда не гонится."""
        if self.sprinting:
            keep = (
                self.chasing
                and self.target_sprinting
                and self.stamina > settings.KILLER_STAMINA_RESERVE
                and target_dist <= settings.KILLER_SPRINT_MAX_DIST
            )
            if not keep:
                self.sprinting = False
        elif (
            self.chasing
            and self.target_sprinting
            and self.stamina >= settings.KILLER_SPRINT_START
            and settings.KILLER_SPRINT_MIN_DIST <= target_dist <= settings.KILLER_SPRINT_MAX_DIST
        ):
            self.sprinting = True

        if self.sprinting:
            self.stamina = max(0.0, self.stamina - settings.KILLER_STAMINA_DRAIN * dt)
            return settings.KILLER_SPRINT_MULT
        self.stamina = min(settings.KILLER_MAX_STAMINA, self.stamina + settings.KILLER_STAMINA_REGEN * dt)
        return 1.0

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

    def update(self, dt: float, target_rect: pygame.Rect, walls: list[pygame.Rect]) -> None:
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.helpless_timer = max(0.0, self.helpless_timer - dt)
        if self.stun_timer > 0.0 or self.climb_timer > 0.0:  # оглушён или карабкается — не двигается
            self.stun_timer = max(0.0, self.stun_timer - dt)
            self.sprinting = False
            self.stamina = min(settings.KILLER_MAX_STAMINA, self.stamina + settings.KILLER_STAMINA_REGEN * dt)
            return
        cell = settings.NAV_CELL_SIZE
        tdist = (
            (target_rect.centerx - self.rect.centerx) ** 2 + (target_rect.centery - self.rect.centery) ** 2
        ) ** 0.5
        # На возвышенности препятствий нет — идёт напрямик
        if self.level == 1 or self._has_clear_line(target_rect, walls):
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
            self.dir_x = dx / dist
            self.dir_y = dy / dist
            slow = settings.SLOWNESS_II_MULT if self.slow_timer > 0.0 else 1.0
            step = min(self.speed * slow * sprint * 60.0 * dt, dist)
            self._move_with_walls(self.dir_x * step, "x", walls)
            self._move_with_walls(self.dir_y * step, "y", walls)

    def draw(self, screen: pygame.Surface, cam_x: int = 0, cam_y: int = 0) -> None:
        base_rect = self.rect.move(-cam_x, -cam_y)
        draw_rect = base_rect.move(0, -settings.HEIGHT_LIFT) if self.level == 1 else base_rect
        pygame.draw.rect(screen, settings.COLOR_SHADOW, base_rect.move(4, 5), border_radius=5)

        body_col = (238, 52, 68) if self.spike_boosted else settings.COLOR_KILLER
        pygame.draw.rect(screen, body_col, draw_rect, border_radius=5)
        pygame.draw.rect(screen, settings.COLOR_KILLER_OUTLINE, draw_rect, 2, border_radius=5)

        # Заражённая порча в нижней части и светящийся глаз Джона Доу
        pygame.draw.rect(screen, (52, 14, 38), (draw_rect.left + 3, draw_rect.bottom - 10, draw_rect.width - 6, 7), border_radius=2)
        eye_x = int(round(draw_rect.centerx + self.dir_x * 7))
        eye_y = int(round(draw_rect.centery + self.dir_y * 7 - 3))
        pygame.draw.circle(screen, (255, 224, 96), (eye_x, eye_y), 4)
        pygame.draw.circle(screen, (140, 20, 20), (eye_x, eye_y), 4, 1)

        # Деформированный шип-рука Джона Доу
        claw_x = int(round(draw_rect.centerx - self.dir_y * 14 + self.dir_x * 8))
        claw_y = int(round(draw_rect.centery + self.dir_x * 14 + self.dir_y * 8))
        pygame.draw.circle(screen, settings.COLOR_CORRUPT_SPIKE, (claw_x, claw_y), 5)
        if self.stun_timer > 0.0:
            pygame.draw.circle(screen, (255, 230, 90), draw_rect.center, 27, 3)
        # Полоска стамины убийцы над головой
        bar = pygame.Rect(draw_rect.left, draw_rect.top - 9, draw_rect.width, 4)
        pygame.draw.rect(screen, (30, 34, 40), bar)
        ratio = max(0.0, min(1.0, self.stamina / settings.KILLER_MAX_STAMINA))
        pygame.draw.rect(screen, (255, 190, 70) if self.sprinting else (150, 160, 175), (bar.x, bar.y, int(bar.width * ratio), bar.height))
