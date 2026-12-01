import pygame
import settings


class Player:
    def __init__(self, x: int, y: int):
        size = settings.PLAYER_SIZE
        self.rect = pygame.Rect(x, y, size, size)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.stamina = float(settings.PLAYER_MAX_STAMINA)
        self.exhausted = False
        self.sprinting = False
        self.hp = float(settings.PLAYER_MAX_HP)
        self.invuln_timer = 0.0
        self.aim_dx = 1.0
        self.aim_dy = 0.0

    def take_damage(self, amount: int) -> None:
        if self.invuln_timer <= 0.0:
            self.hp = max(0.0, self.hp - amount)
            self.invuln_timer = settings.PLAYER_INVULN_TIME

    def _move_axis(self, amount: float, axis: str, walls: list[pygame.Rect]) -> None:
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

    def update(self, dt: float, keys, walls: list[pygame.Rect], speed_mult: float = 1.0) -> None:
        if self.invuln_timer > 0.0:
            self.invuln_timer = max(0.0, self.invuln_timer - dt)

        dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])

        length = (dx * dx + dy * dy) ** 0.5
        if length > 0.0:
            dx /= length
            dy /= length
            self.aim_dx = dx
            self.aim_dy = dy

        is_moving = length > 0.0
        wants_sprint = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
        self.sprinting = is_moving and wants_sprint and not self.exhausted and self.stamina > 0.0

        speed = (settings.PLAYER_SPRINT_SPEED if self.sprinting else settings.PLAYER_SPEED) * speed_mult
        self._move_axis(dx * speed * 60.0 * dt, "x", walls)
        self._move_axis(dy * speed * 60.0 * dt, "y", walls)

        if self.sprinting:
            self.stamina = max(0.0, self.stamina - settings.STAMINA_DRAIN * dt)
            if self.stamina <= 0.0:
                self.exhausted = True
        else:
            self.stamina = min(float(settings.PLAYER_MAX_STAMINA), self.stamina + settings.STAMINA_REGEN * dt)
            if self.exhausted and self.stamina >= settings.STAMINA_RECOVER_THRESHOLD:
                self.exhausted = False

    def draw(self, screen: pygame.Surface, cam_x: int = 0, cam_y: int = 0) -> None:
        draw_rect = self.rect.move(-cam_x, -cam_y)
        blink = self.invuln_timer > 0.0 and int(self.invuln_timer * 16) % 2 == 0
        body_color = (180, 248, 202) if blink else settings.COLOR_PLAYER

        # Мягкая тень и корпус выжившего
        pygame.draw.rect(screen, settings.COLOR_SHADOW, draw_rect.move(3, 4), border_radius=6)
        pygame.draw.rect(screen, body_color, draw_rect, border_radius=6)
        pygame.draw.rect(screen, settings.COLOR_PLAYER_OUTLINE, draw_rect, 2, border_radius=6)

        # Индикатор направления взгляда / движения
        fx = int(round(draw_rect.centerx + self.aim_dx * 10))
        fy = int(round(draw_rect.centery + self.aim_dy * 10))
        pygame.draw.circle(screen, (240, 255, 245), (fx, fy), 4)
        pygame.draw.circle(screen, settings.COLOR_PLAYER_OUTLINE, (fx, fy), 4, 1)