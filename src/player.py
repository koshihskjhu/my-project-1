import pygame
import settings


class Player:
    """Guest 1337 — выживший класса Sentinel (110 HP): Block, Charge, Punch."""

    def __init__(self, x: int, y: int):
        size = settings.PLAYER_SIZE
        self.rect = pygame.Rect(x, y, size, size)
        self.pos_x = float(x)
        self.pos_y = float(y)
        self.stamina = float(settings.PLAYER_MAX_STAMINA)
        self.exhausted = False
        self.sprinting = False
        self.hp = float(settings.PLAYER_MAX_HP)
        self.overheal = 0.0
        self.shield = 0.0
        self.invuln_timer = 0.0
        self.aim_dx = 1.0
        self.aim_dy = 0.0

        # Способности Guest 1337
        self.block_timer = 0.0
        self.block_cd = 0.0
        self.parry_timer = 0.0
        self.charge_timer = 0.0
        self.charge_elapsed = 0.0
        self.charge_cd = 0.0
        self.charge_dx = 1.0
        self.charge_dy = 0.0
        self.punch_cd = 0.0
        self.slow_timer = 0.0
        self.boost_timer = 0.0

        # Высота: 0 — земля, 1 — на возвышенности
        self.level = 0
        self.climb_timer = 0.0
        self.climb_block: pygame.Rect | None = None

    def set_center(self, cx: float, cy: float) -> None:
        self.rect.center = (int(cx), int(cy))
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

    def on_fall(self) -> None:
        """Выживший при падении замедляется на 1.5 с (убийца — нет)."""
        self.slow_timer = max(self.slow_timer, settings.FALL_SLOW_TIME)

    # ---------- состояние ----------
    @property
    def blocking(self) -> bool:
        return self.block_timer > 0.0

    @property
    def charging(self) -> bool:
        return self.charge_timer > 0.0

    # ---------- урон ----------
    def _absorb(self, amount: float) -> float:
        used = min(self.overheal, amount)
        self.overheal -= used
        return amount - used

    def lose_hp(self, amount: float) -> None:
        """Урон без неуязвимости (шипы, порча). Сначала расходуются щит и Overheal."""
        shield_used = min(self.shield, amount)
        self.shield -= shield_used
        amount -= shield_used
        if amount <= 0.0:
            return
        self.hp = max(0.0, self.hp - self._absorb(amount))

    def take_damage(self, amount: float) -> None:
        if self.invuln_timer <= 0.0:
            self.lose_hp(amount)
            self.invuln_timer = settings.PLAYER_INVULN_TIME

    def take_special_damage(self, amount: float) -> None:
        """Спецспособность убийцы: блок ломается, но урон снижается на 40%."""
        if self.blocking:
            amount *= 1.0 - settings.BLOCK_SPECIAL_REDUCTION
            self.block_timer = 0.0
        self.lose_hp(amount)

    # ---------- способности ----------
    def start_block(self) -> None:
        if self.block_cd <= 0.0 and not self.blocking and not self.charging:
            self.block_timer = settings.BLOCK_DURATION
            self.block_cd = settings.BLOCK_COOLDOWN

    def on_block_success(self) -> None:
        """Успешный блок M1: без урона, +Overheal, ускорение, окно парирования, сброс Punch."""
        self.overheal = min(settings.GUEST_OVERHEAL_MAX, self.overheal + settings.BLOCK_OVERHEAL_GAIN)
        self.boost_timer = settings.BLOCK_BOOST_TIME
        self.parry_timer = settings.PARRY_WINDOW
        self.punch_cd = 0.0
        self.invuln_timer = 0.6

    def start_charge(self) -> None:
        if self.charge_cd <= 0.0 and not self.charging:
            self.block_timer = 0.0
            self.charge_timer = settings.CHARGE_DURATION
            self.charge_elapsed = 0.0
            self.charge_cd = settings.CHARGE_COOLDOWN
            self.charge_dx, self.charge_dy = self.aim_dx, self.aim_dy

    def end_charge(self) -> None:
        """Рывок закончился попаданием в убийцу (без штрафа замедления)."""
        self.charge_timer = 0.0

    def can_punch(self) -> bool:
        return self.punch_cd <= 0.0 and not self.charging

    def use_punch(self) -> bool:
        """Тратит Punch; возвращает True, если это парирующий удар."""
        parry = self.parry_timer > 0.0
        self.parry_timer = 0.0
        self.block_timer = 0.0
        self.punch_cd = settings.PUNCH_COOLDOWN
        return parry

    # ---------- движение ----------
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

    def _tick_timers(self, dt: float) -> None:
        self.invuln_timer = max(0.0, self.invuln_timer - dt)
        self.block_timer = max(0.0, self.block_timer - dt)
        self.block_cd = max(0.0, self.block_cd - dt)
        self.parry_timer = max(0.0, self.parry_timer - dt)
        self.charge_cd = max(0.0, self.charge_cd - dt)
        self.punch_cd = max(0.0, self.punch_cd - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.boost_timer = max(0.0, self.boost_timer - dt)

    def update(self, dt: float, keys, walls: list[pygame.Rect], speed_mult: float = 1.0) -> None:
        self._tick_timers(dt)

        if self.climb_timer > 0.0:  # карабкается — стоит на месте
            self.sprinting = False
            self.stamina = min(float(settings.PLAYER_MAX_STAMINA), self.stamina + settings.STAMINA_REGEN * dt)
            return

        if self.charging:
            # Рывок плечом: управление отключено, быстрое движение вперёд
            self.charge_timer = max(0.0, self.charge_timer - dt)
            self.charge_elapsed += dt
            if self.charge_timer <= 0.0:
                self.slow_timer = settings.CHARGE_MISS_SLOW_TIME  # промах: Slowness II
            self.sprinting = False
            speed = settings.CHARGE_SPEED * speed_mult
            self._move_axis(self.charge_dx * speed * 60.0 * dt, "x", walls)
            self._move_axis(self.charge_dy * speed * 60.0 * dt, "y", walls)
            self.stamina = min(float(settings.PLAYER_MAX_STAMINA), self.stamina + settings.STAMINA_REGEN * dt)
            return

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
        self.sprinting = (
            is_moving and wants_sprint and not self.exhausted and self.stamina > 0.0 and not self.blocking
        )

        if self.blocking:
            speed_mult *= settings.BLOCK_SPEED_MULT
        if self.slow_timer > 0.0:
            speed_mult *= settings.SLOWNESS_II_MULT
        if self.boost_timer > 0.0:
            speed_mult *= settings.BLOCK_BOOST_MULT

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
        base_rect = self.rect.move(-cam_x, -cam_y)
        draw_rect = base_rect.move(0, -settings.HEIGHT_LIFT) if self.level == 1 else base_rect
        blink = self.invuln_timer > 0.0 and int(self.invuln_timer * 16) % 2 == 0
        body_color = (180, 248, 202) if blink else settings.COLOR_PLAYER

        if self.charging:
            for i in range(1, 4):
                tx = int(round(draw_rect.centerx - self.charge_dx * i * 14))
                ty = int(round(draw_rect.centery - self.charge_dy * i * 14))
                pygame.draw.circle(screen, (150, 210, 255), (tx, ty), max(3, 14 - i * 3), 2)

        # Мягкая тень и корпус выжившего
        pygame.draw.rect(screen, settings.COLOR_SHADOW, base_rect.move(3, 4), border_radius=6)
        pygame.draw.rect(screen, body_color, draw_rect, border_radius=6)
        pygame.draw.rect(screen, settings.COLOR_PLAYER_OUTLINE, draw_rect, 2, border_radius=6)

        # Индикатор направления взгляда / движения
        fx = int(round(draw_rect.centerx + self.aim_dx * 10))
        fy = int(round(draw_rect.centery + self.aim_dy * 10))
        pygame.draw.circle(screen, (240, 255, 245), (fx, fy), 4)
        pygame.draw.circle(screen, settings.COLOR_PLAYER_OUTLINE, (fx, fy), 4, 1)

        if self.blocking:  # щит Guest 1337
            sx = int(round(draw_rect.centerx + self.aim_dx * 24))
            sy = int(round(draw_rect.centery + self.aim_dy * 24))
            pygame.draw.circle(screen, (110, 190, 255), draw_rect.center, 29, 2)
            pygame.draw.circle(screen, (150, 215, 255), (sx, sy), 10)
            pygame.draw.circle(screen, (40, 90, 150), (sx, sy), 10, 2)
        if self.overheal > 0.0:
            pygame.draw.circle(screen, (255, 214, 90), draw_rect.center, 24, 1)
