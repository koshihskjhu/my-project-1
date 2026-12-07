import math

import pygame
import settings
from characters import draw_survivor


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

        # Статусы: Regeneration / Resistance / Haste (Helperbot) и аура способности
        self.regen_timer = 0.0
        self.resist_timer = 0.0
        self.resist_level = 0
        self.haste_timer = 0.0
        self.haste_level = 0
        self.damage_mult = 1.0
        self.ability_flash = 0.0
        self._hb_last_hp = 0.0
        self.ability1_max = 18.0
        self.ability2_max = 24.0
        self.hb = HBState() if character_id == "helper_bot" else None
        self.second_life_used = False   # Two Time: вторая жизнь
        self.second_life_timer = 0.0
        self.vulnerable_timer = 0.0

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
        amount *= self.damage_mult  # Resistance
        if self.vulnerable_timer > 0.0:
            amount *= settings.SECOND_LIFE_VULNERABLE_MULT
        shield_used = min(self.shield, amount)
        self.shield -= shield_used
        amount -= shield_used
        if amount <= 0.0:
            return
        self.hp = max(0.0, self.hp - self._absorb(amount))
        if self.hp <= 0.0 and self.character_id == "two_time" and not self.second_life_used:
            self._second_life()

    def _second_life(self) -> None:
        """Two Time: один раз возрождается с крыльями (Vulnerable + короткая неуязвимость)."""
        self.second_life_used = True
        self.hp = float(getattr(self, "max_hp_override", settings.PLAYER_MAX_HP)) * settings.SECOND_LIFE_HP_FRAC
        self.second_life_timer = settings.SECOND_LIFE_TIME
        self.vulnerable_timer = settings.SECOND_LIFE_TIME
        self.invuln_timer = settings.SECOND_LIFE_INVULN
        self.boost_timer = settings.SECOND_LIFE_SPEED_TIME
        self.regen_timer = 0.0
        self.resist_timer = 0.0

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
        if self.character_id == "helper_bot":
            return hb_request(self, 1)
        if self.ability1_cd > 0.0 or self.charging:
            return False
        self.ability1_cd = 18.0
        self.ability1_max = 18.0
        self.ability_flash = settings.HB_AURA_REVEAL_TIME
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
        if self.character_id == "helper_bot":
            return hb_request(self, 2)
        if self.ability2_cd > 0.0 or self.charging:
            return False
        self.ability2_cd = 24.0
        self.ability2_max = 24.0
        self.ability_flash = settings.HB_AURA_REVEAL_TIME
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

        if self.hb is not None and self.hb.pulse_wind > 0.0:
            speed_mult *= settings.HB_PULSE_WINDUP_SLOW  # замах Pulse: -10% скорости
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
        if draw_survivor(self, screen, cam_x, cam_y):  # модели из characters.py
            return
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


# ======================================================================
# Helperbot: Radar / Pulse / Inspire и баффы Regeneration / Resistance / Haste
# ======================================================================

class HBState:
    """Состояние способностей одного Helperbot."""

    def __init__(self) -> None:
        self.charges = 1              # Pulse: стартует с 1 зарядом, максимум 3
        self.radar_cd = 2.0           # до следующего скана
        self.radar_left = 0.0         # сколько ещё горит подсветка
        self.pulse_wind = 0.0         # остаток замаха Pulse
        self.wave: dict | None = None  # расширяющаяся волна
        self.inspire_wind = 0.0
        self.inspire_left = 0.0
        self.progress: dict[int, float] = {}   # прогресс заряда у каждого выжившего
        self.done: set[int] = set()            # кто уже дал заряд за этот каст


# ---------------------------------------------------------------- вспомогательное
def _survivors(game) -> list:
    return [game.player] + [b.player for b in game.bots if not b.dead]


def _max_hp(p) -> float:
    return float(getattr(p, "max_hp_override", settings.PLAYER_MAX_HP))


def _dist(a, b) -> float:
    return math.hypot(a.rect.centerx - b.rect.centerx, a.rect.centery - b.rect.centery)


def hb_request(player, slot: int) -> bool:
    """Нажатие Q (slot=1, Pulse) или F (slot=2, Inspire). Возвращает True, если способность пошла."""
    hb = player.hb
    if hb is None or player.charging:
        return False
    if slot == 1:
        if player.ability1_cd > 0.0 or hb.pulse_wind > 0.0:
            return False
        hb.pulse_wind = settings.HB_PULSE_WINDUP
        player.ability1_cd = settings.HB_PULSE_COOLDOWN
        player.ability1_max = settings.HB_PULSE_COOLDOWN
    else:
        if player.ability2_cd > 0.0 or hb.inspire_wind > 0.0 or hb.inspire_left > 0.0:
            return False
        hb.inspire_wind = settings.HB_INSPIRE_WINDUP
        player.ability2_cd = settings.HB_INSPIRE_COOLDOWN
        player.ability2_max = settings.HB_INSPIRE_COOLDOWN
    player.ability_flash = settings.HB_AURA_REVEAL_TIME
    return True


# ---------------------------------------------------------------- баффы всех выживших
def _tick_buffs(p, dt: float) -> None:
    p.ability_flash = max(0.0, p.ability_flash - dt)
    p.second_life_timer = max(0.0, p.second_life_timer - dt)
    p.vulnerable_timer = max(0.0, p.vulnerable_timer - dt)

    # Haste: кулдауны способностей восстанавливаются быстрее (+20% за уровень)
    if p.haste_timer > 0.0:
        extra = settings.HB_HASTE_PER_LEVEL * p.haste_level * dt
        for name in ("ability1_cd", "ability2_cd", "block_cd", "charge_cd", "punch_cd"):
            if name == "ability2_cd" and p.hb is not None:
                continue  # Inspire другого Helperbot не ускоряется (фикс 5.3.1)
            setattr(p, name, max(0.0, getattr(p, name) - extra))
        p.haste_timer = max(0.0, p.haste_timer - dt)

    # Resistance: -20% входящего урона за уровень
    if p.resist_timer > 0.0:
        p.resist_timer = max(0.0, p.resist_timer - dt)
        p.damage_mult = max(0.0, 1.0 - settings.HB_RESIST_PER_LEVEL * p.resist_level)
    else:
        p.damage_mult = 1.0

    # Regeneration: лечит со временем; сильный удар (>=10 урона за раз) её сбивает
    if p.regen_timer > 0.0 and p._hb_last_hp - p.hp >= settings.HB_REGEN_CANCEL_HIT:
        p.regen_timer = 0.0
    if p.regen_timer > 0.0:
        p.regen_timer = max(0.0, p.regen_timer - dt)
        p.hp = min(_max_hp(p), p.hp + settings.HB_REGEN_HP_PER_SEC * dt)
    p._hb_last_hp = p.hp


# ---------------------------------------------------------------- способности
def _radar(game, p, dt: float) -> None:
    hb = p.hb
    hb.radar_cd -= dt
    if hb.radar_left > 0.0:
        hb.radar_left -= dt
    if hb.radar_cd <= 0.0:
        hb.radar_cd = settings.HB_RADAR_INTERVAL
        hb.radar_left = settings.HB_RADAR_DURATION
    if hb.radar_left <= 0.0:
        return
    cx, cy = p.rect.center
    reach = settings.HB_RADAR_RADIUS * settings.STUD
    for g in game.generators:
        if not g.done and math.hypot(g.rect.centerx - cx, g.rect.centery - cy) <= reach:
            game.hb_highlights.append(g.rect)
    for it in game.items:
        if math.hypot(it.rect.centerx - cx, it.rect.centery - cy) <= reach:
            game.hb_highlights.append(it.rect)


def _pulse(p, surv: list, n_hb: int, dt: float) -> None:
    hb = p.hb
    if hb.pulse_wind > 0.0:
        hb.pulse_wind -= dt
        if hb.pulse_wind <= 0.0:
            level = hb.charges          # уровень = накопленные заряды (0..3)
            hb.charges = 0              # выпускание расходует все заряды
            dur = settings.HB_PULSE_BASE_DUR + level
            dur = max(1.0, dur - (n_hb - 1))   # каждый доп. Helperbot -1 с, минимум 1 с
            hb.wave = {
                "x": p.rect.centerx, "y": p.rect.centery, "r": 0.0,
                "max": (settings.HB_PULSE_RADIUS + settings.HB_PULSE_RADIUS_STEP * level) * settings.STUD,
                "dur": dur, "hit": set(), "level": level,
            }
    w = hb.wave
    if w is None:
        return
    w["r"] += settings.HB_PULSE_WAVE_SPEED * dt
    reach = min(w["r"], w["max"])
    for s in surv:
        if id(s) in w["hit"]:
            continue
        if math.hypot(s.rect.centerx - w["x"], s.rect.centery - w["y"]) <= reach:
            w["hit"].add(id(s))
            d = w["dur"] * (0.5 if (s.hb is not None and s is not p) else 1.0)
            s.regen_timer = max(s.regen_timer, d)
            s.resist_timer = max(s.resist_timer, d)
            s.resist_level = 1
            s._hb_last_hp = s.hp
    if w["r"] >= w["max"] + 24.0:
        hb.wave = None


def _inspire(p, surv: list, n_hb: int, dt: float) -> None:
    hb = p.hb
    if hb.inspire_wind > 0.0:
        hb.inspire_wind -= dt
        if hb.inspire_wind <= 0.0:
            hb.inspire_left = settings.HB_INSPIRE_DURATION
            hb.progress.clear()
            hb.done.clear()
        return
    if hb.inspire_left <= 0.0:
        return
    hb.inspire_left -= dt
    reach = settings.HB_INSPIRE_RADIUS * settings.STUD
    haste = max(1, settings.HB_INSPIRE_HASTE - (n_hb - 1))   # доп. Helperbot -1 уровень, минимум I
    for s in surv:
        inside = _dist(p, s) <= reach
        if inside:
            s.haste_timer = max(s.haste_timer, 0.3)
            s.haste_level = haste
        if s is p:
            continue
        key = id(s)
        if key in hb.done:
            continue
        if inside:
            hb.progress[key] = hb.progress.get(key, 0.0) + dt
            if hb.progress[key] >= settings.HB_INSPIRE_CHARGE_TIME:
                hb.done.add(key)        # каждый выживший даёт заряд один раз за каст
                hb.charges = min(settings.HB_MAX_CHARGES, hb.charges + 1)
        elif key in hb.progress:        # вышел из зоны — прогресс постепенно тает
            hb.progress[key] = max(0.0, hb.progress[key] - dt * settings.HB_INSPIRE_DRAIN)


def _ai(p, surv: list) -> None:
    """Простой ИИ для Helperbot-бота: лечит раненых и вдохновляет, когда рядом команда."""
    hb = p.hb
    if hb.pulse_wind > 0.0 or hb.inspire_wind > 0.0:
        return
    team_near = any(s is not p and _dist(p, s) <= settings.HB_INSPIRE_RADIUS * settings.STUD for s in surv)
    if team_near and p.ability2_cd <= 0.0 and hb.inspire_left <= 0.0:
        hb_request(p, 2)
        return
    if p.ability1_cd <= 0.0:
        hurt = any(_dist(p, s) <= settings.HB_PULSE_RADIUS * settings.STUD and s.hp < _max_hp(s) * 0.75
                   for s in surv)
        if hurt or hb.charges >= settings.HB_MAX_CHARGES:
            hb_request(p, 1)


def hb_update(game, dt: float) -> None:
    """Вызывать каждый кадр из Game.update после обновления игрока и ботов."""
    surv = _survivors(game)
    hbs = [s for s in surv if s.hb is not None]
    game.hb_highlights = []
    game.hb_auras = []

    for s in surv:
        _tick_buffs(s, dt)

    n_hb = len(hbs)
    for p in hbs:
        if p is not game.player:         # у ботов кулдауны не тикают сами
            p.ability1_cd = max(0.0, p.ability1_cd - dt)
            p.ability2_cd = max(0.0, p.ability2_cd - dt)
            _ai(p, surv)
        _radar(game, p, dt)
        _pulse(p, surv, n_hb, dt)
        _inspire(p, surv, n_hb, dt)
        if p is game.player:             # Radar: ауры тех, кто применил способность
            for s in surv:
                if s is not p and s.ability_flash > 0.0:
                    ratio = s.hp / max(1.0, _max_hp(s))
                    col = (80, 230, 110) if ratio > 0.66 else (250, 220, 70) if ratio > 0.33 else (240, 70, 70)
                    game.hb_auras.append((s.rect, col))


# ---------------------------------------------------------------- отрисовка
def _alpha_circle(surf, color, center, radius, alpha, width=0) -> None:
    r = max(2, int(radius))
    tmp = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
    pygame.draw.circle(tmp, (*color, alpha), (r + 2, r + 2), r, width)
    surf.blit(tmp, (center[0] - r - 2, center[1] - r - 2))


def hb_draw_fx(game, surf, cam_x: int, cam_y: int) -> None:
    """Волна Pulse, аура Inspire, значки баффов. Рисовать ДО тумана."""
    surv = _survivors(game)
    for p in surv:
        hb = p.hb
        if hb is None:
            continue
        c = (p.rect.centerx - cam_x, p.rect.centery - cam_y)
        if hb.pulse_wind > 0.0:
            k = 1.0 - hb.pulse_wind / settings.HB_PULSE_WINDUP
            _alpha_circle(surf, (110, 255, 160), c, 14 + 22 * k, 150, 3)
        w = hb.wave
        if w is not None:
            wc = (int(w["x"]) - cam_x, int(w["y"]) - cam_y)
            r = min(w["r"], w["max"])
            fade = max(0, 200 - int(max(0.0, w["r"] - w["max"]) * 8))
            _alpha_circle(surf, (90, 255, 150), wc, r, min(45, fade // 4))
            _alpha_circle(surf, (170, 255, 200), wc, r, fade, 4)
        if hb.inspire_wind > 0.0:
            _alpha_circle(surf, (255, 225, 90), c, 16, 160, 3)
        elif hb.inspire_left > 0.0:
            R = settings.HB_INSPIRE_RADIUS * settings.STUD
            pulse = 0.5 + 0.5 * math.sin(game.anim_time * 5.0)
            _alpha_circle(surf, (255, 225, 90), c, R, 28 + int(14 * pulse))
            _alpha_circle(surf, (255, 235, 130), c, R, 170, 3)
    for s in surv:                         # значки баффов над головой
        x, y = s.rect.centerx - cam_x, s.rect.bottom - cam_y - 104
        if s.regen_timer > 0.0:
            pygame.draw.line(surf, (80, 235, 120), (x - 12, y), (x - 4, y), 3)
            pygame.draw.line(surf, (80, 235, 120), (x - 8, y - 4), (x - 8, y + 4), 3)
        if s.resist_timer > 0.0:
            pygame.draw.circle(surf, (110, 190, 255), (x + 6, y), 6, 2)
        if s.haste_timer > 0.0:
            pygame.draw.polygon(surf, (255, 225, 90), [(x + 16, y - 5), (x + 22, y), (x + 16, y + 5)])


def hb_draw_highlights(game, surf, cam_x: int, cam_y: int) -> None:
    """Подсветка Radar и ауры способностей. Рисовать ПОСЛЕ тумана — видно сквозь него."""
    t = 0.5 + 0.5 * math.sin(game.anim_time * 8.0)
    for rect in getattr(game, "hb_highlights", []):
        r = rect.move(-cam_x, -cam_y)
        pygame.draw.rect(surf, (90, 235, 255), r.inflate(14 + int(6 * t), 14 + int(6 * t)), 3, border_radius=6)
    for rect, col in getattr(game, "hb_auras", []):
        r = rect.move(-cam_x, -cam_y)
        pygame.draw.ellipse(surf, col, r.inflate(26, 62).move(0, -26), 3)
