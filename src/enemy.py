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

    def _grid_size(self) -> tuple[int, int]:
        cell = settings.NAV_CELL_SIZE
        return settings.WORLD_WIDTH // cell, settings.WORLD_HEIGHT // cell

    def _is_cell_blocked(self, gx: int, gy: int, walls: list[pygame.Rect]) -> bool:
        cell = settings.NAV_CELL_SIZE
        test_rect = pygame.Rect(
            gx * cell + 2,
            gy * cell + 2,
            max(10, self.rect.width - 4),
            max(10, self.rect.height - 4),
        )
        if test_rect.left < 0 or test_rect.right > settings.WORLD_WIDTH:
            return True
        if test_rect.top < 0 or test_rect.bottom > settings.WORLD_HEIGHT:
            return True
        return any(test_rect.colliderect(w) for w in walls)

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

    def update(self, dt: float, target_rect: pygame.Rect, walls: list[pygame.Rect]) -> None:
        cell = settings.NAV_CELL_SIZE
        if self._has_clear_line(target_rect, walls):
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

        if dist > 0.0:
            self.dir_x = dx / dist
            self.dir_y = dy / dist
            step = min(self.speed * 60.0 * dt, dist)
            self._move_with_walls(self.dir_x * step, "x", walls)
            self._move_with_walls(self.dir_y * step, "y", walls)

    def draw(self, screen: pygame.Surface, cam_x: int = 0, cam_y: int = 0) -> None:
        draw_rect = self.rect.move(-cam_x, -cam_y)
        pygame.draw.rect(screen, settings.COLOR_SHADOW, draw_rect.move(4, 5), border_radius=5)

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