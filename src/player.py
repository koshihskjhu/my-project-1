import pygame
import settings


class Player:
    """Адаптированное представление выжившего Forsaken."""

    def __init__(self, x: int, y: int, character_id: str = "guest"):
        size = settings.PLAYER_SIZE
        self.character_id = character_id
        self.character = next(
            (item for item in settings.SURVIVOR_ROSTER if item["id"] == character_id),
            settings.SURVIVOR_ROSTER[0],
        )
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
        self.ability1_cd = 0.0
        self.ability2_cd = 0.0
        self.ability1_timer = 0.0
        self.ability2_timer = 0.0
        self.crouched = False
        self.crouch_timer = 0.0
        self.clone_timer = 0.0
        self.shielded = False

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
        self.ability1_cd = max(0.0, self.ability1_cd - dt)
        self.ability2_cd = max(0.0, self.ability2_cd - dt)
        self.ability1_timer = max(0.0, self.ability1_timer - dt)
        self.ability2_timer = max(0.0, self.ability2_timer - dt)
        self.crouch_timer = max(0.0, self.crouch_timer - dt)
        if self.crouch_timer <= 0.0:
            self.crouched = False

    def use_ability1(self) -> bool:
        if self.ability1_cd > 0.0 or self.charging:
            return False
        self.ability1_cd = 18.0
        self.ability1_timer = 1.5
        if self.character_id == "guest":
            self.start_block()
        elif self.character_id == "007n7":
            self.clone_timer = 8.0
        elif self.character_id == "two_time":
            self.crouched = True
            self.crouch_timer = 6.0
        elif self.character_id == "chance":
            self.hp = float(getattr(self, "max_hp_override", 70.0))
            self.overheal = 25.0
        elif self.character_id == "dusekkar":
            self.shield = min(settings.SHIELD_MAX, self.shield + 35.0)
        elif self.character_id == "jane_doe":
            self.overheal = min(settings.GUEST_OVERHEAL_MAX, self.overheal + 20.0)
        elif self.character_id == "taph":
            self.shield = min(settings.SHIELD_MAX, self.shield + 20.0)
        elif self.character_id == "noob":
            self.shield = min(settings.SHIELD_MAX, self.shield + 30.0)
        elif self.character_id in ("noob", "veeronica"):
            self.ability1_timer = 5.0
        return True

    def use_ability2(self) -> bool:
        if self.ability2_cd > 0.0 or self.charging:
            return False
        self.ability2_cd = 24.0
        self.ability2_timer = 4.0
        if self.character_id == "guest":
            self.start_charge()
        elif self.character_id == "007n7":
            self.invuln_timer = 2.0
            self.clone_timer = 10.0
        elif self.character_id == "shedletsky":
            self.overheal = min(25.0, self.overheal + 10.0)
        elif self.character_id == "elliot":
            self.boost_timer = 4.0
            self.overheal = min(settings.GUEST_OVERHEAL_MAX, self.overheal + 20.0)
        elif self.character_id == "builderman":
            self.shield = min(settings.SHIELD_MAX, self.shield + 25.0)
        elif self.character_id == "taph":
            self.slow_timer = 0.0
            self.invuln_timer = 1.0
        elif self.character_id == "veeronica":
            self.ability2_timer = 6.0
            self.boost_timer = 6.0
        elif self.character_id == "noob":
            self.stamina = min(settings.PLAYER_MAX_STAMINA, self.stamina + 35.0)
            self.exhausted = False
        elif self.character_id == "chance":
            self.overheal = min(settings.GUEST_OVERHEAL_MAX, self.overheal + 10.0)
        elif self.character_id == "dusekkar":
            self.shield = min(settings.SHIELD_MAX, self.shield + 50.0)
        return True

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
        if self.character_id in ("noob", "veeronica") and self.ability1_timer > 0.0:
            speed_mult *= 1.25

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
        lift = settings.HEIGHT_LIFT if self.level == 1 else 0
        depth_scale = 1.0 + max(0.0, base_rect.centery / 426.0) * settings.DEPTH_SCALE_RANGE
        model_w = int(46 * settings.MODEL_SCALE * depth_scale)
        model_h = int(58 * settings.MODEL_SCALE * depth_scale)
        cx, bottom = base_rect.centerx, base_rect.bottom - lift
        left, top = cx - model_w // 2, bottom - model_h

        pygame.draw.ellipse(screen, (18, 30, 24), (cx - model_w // 2, bottom - 5, model_w, 14))
        pygame.draw.ellipse(screen, (70, 95, 78), (cx - model_w // 2 + 5, bottom - 3, model_w - 10, 8))

        body = self.character["body"]
        outline = self.character["outline"]
        accent = self.character["accent"]
        if self.invuln_timer > 0.0 and int(self.invuln_timer * 16) % 2 == 0:
            body = tuple(min(255, c + 40) for c in body)

        # Псевдо-3D корпус: ноги, рубашка, руки и видимый лицевой рельеф.
        leg_w = max(10, model_w // 5)
        pygame.draw.rect(screen, tuple(max(0, c - 45) for c in body), (left + model_w // 2 - leg_w - 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), border_radius=5)
        pygame.draw.rect(screen, tuple(max(0, c - 45) for c in body), (cx + 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), border_radius=5)
        pygame.draw.rect(screen, outline, (left + model_w // 2 - leg_w - 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), 2, border_radius=5)
        pygame.draw.rect(screen, outline, (cx + 2, top + model_h * 58 // 100, leg_w, model_h * 34 // 100), 2, border_radius=5)

        torso = pygame.Rect(left + model_w // 5, top + model_h * 32 // 100, model_w * 3 // 5, model_h * 42 // 100)
        pygame.draw.rect(screen, body, torso, border_radius=8)
        pygame.draw.rect(screen, outline, torso, 3, border_radius=8)
        pygame.draw.rect(screen, tuple(min(255, c + 20) for c in body), (torso.left + 4, torso.top + 5, torso.width - 8, 5), border_radius=3)

        arm_y = torso.centery
        arm_len = model_w // 3
        pygame.draw.line(screen, outline, (torso.left, arm_y), (torso.left - arm_len // 2, arm_y + arm_len // 2), 9)
        pygame.draw.line(screen, tuple(min(255, c + 18) for c in body), (torso.left, arm_y), (torso.left - arm_len // 2, arm_y + arm_len // 2), 5)
        pygame.draw.line(screen, outline, (torso.right, arm_y), (torso.right + arm_len // 2, arm_y + arm_len // 2), 9)
        pygame.draw.line(screen, tuple(min(255, c + 18) for c in body), (torso.right, arm_y), (torso.right + arm_len // 2, arm_y + arm_len // 2), 5)

        head_r = max(12, model_w // 4)
        head_center = (cx, top + head_r)
        pygame.draw.circle(screen, accent, head_center, head_r)
        pygame.draw.circle(screen, outline, head_center, head_r, 3)
        eye_x = int(cx + self.aim_dx * max(4, head_r // 3))
        eye_y = int(head_center[1] + self.aim_dy * max(2, head_r // 4))
        pygame.draw.circle(screen, (245, 248, 238), (eye_x - 4, eye_y), 3)
        pygame.draw.circle(screen, (245, 248, 238), (eye_x + 4, eye_y), 3)
        pygame.draw.circle(screen, outline, (eye_x - 4, eye_y), 1)
        pygame.draw.circle(screen, outline, (eye_x + 4, eye_y), 1)

        if self.character_id == "guest":
            pygame.draw.rect(screen, (70, 145, 205), (torso.left + 6, torso.top + 10, torso.width - 12, 7), border_radius=3)
        elif self.character_id == "elliot":
            pygame.draw.polygon(screen, (214, 48, 48), (
                (cx - head_r, head_center[1] - 2),
                (cx - head_r - 4, head_center[1] - head_r // 2),
                (cx + head_r, head_center[1] - head_r // 2),
                (cx + head_r, head_center[1] + 2),
            ))
        elif self.character_id == "shedletsky":
            pygame.draw.rect(screen, (92, 152, 224), (torso.right - 10, torso.top + 4, 7, 34), border_radius=3)
        elif self.character_id == "007n7":
            pygame.draw.rect(screen, accent, (head_center[0] - 13, head_center[1] - 3, 26, 6), border_radius=2)
        elif self.character_id == "veeronica":
            pygame.draw.rect(screen, accent, (cx - 31, bottom - 8, 62, 6), border_radius=3)
        elif self.character_id == "two_time":
            pygame.draw.polygon(screen, accent, (
                (cx, top - 9),
                (cx - 9, top + 8),
                (cx + 9, top + 8),
            ))
        elif self.character_id == "chance":
            pygame.draw.circle(screen, accent, (cx - 15, top + 6), 7)
        elif self.character_id == "dusekkar":
            pygame.draw.polygon(screen, accent, (
                (cx - 16, top - 3),
                (cx, top - 17),
                (cx + 16, top - 3),
            ))
        elif self.character_id == "builderman":
            pygame.draw.rect(screen, accent, (cx - 16, top - 6, 32, 8), border_radius=3)
        elif self.character_id == "taph":
            pygame.draw.polygon(screen, accent, ((cx - 18, top + 7), (cx, top - 12), (cx + 18, top + 7)))

        if self.charging:
            for i in range(1, 5):
                tx = int(cx - self.aim_dx * i * 16)
                ty = int(bottom - 35 - self.aim_dy * i * 16)
                pygame.draw.ellipse(screen, (150, 210, 255), (tx - 9, ty - 5, 18, 10), 2)
        if self.blocking:
            pygame.draw.ellipse(screen, (110, 190, 255), (cx - model_w // 2 - 8, bottom - model_h - 8, model_w + 16, model_h + 16), 3)
        if self.shield > 0.0:
            pygame.draw.ellipse(screen, (122, 196, 255), (cx - model_w // 2 - 5, top - 5, model_w + 10, model_h + 10), 2)
