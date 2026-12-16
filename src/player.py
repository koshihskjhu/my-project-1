import random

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
        self.max_hp_override = float(self.character["hp"])
        if self.character_id == "chance":
            self.max_hp_override = float(random.randint(
                settings.CHANCE_START_HP_MIN,
                settings.CHANCE_START_HP_MAX,
            ))
            self.hp = self.max_hp_override
        self.lms_active = False
        self.second_life_used = False
        self.second_life_timer = 0.0
        self.second_life_just_activated = False
        self.vulnerable_timer = 0.0
        self.second_life_teleport_position: tuple[int, int] | None = None
        self.damage_events = 0
        self.large_hp_damage_events = 0
        self.last_hp_loss = 0.0
        self.killer_kill_time_awarded = False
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
        self.punch_attack_timer = 0.0
        self.slow_timer = 0.0
        self.slow1_timer = 0.0
        self.burning_timer = 0.0
        self.burning_dps = 0.0
        self.boost_timer = 0.0
        self.ability1_cd = 0.0
        self.ability2_cd = 0.0
        self.ability3_cd = 0.0
        self.ability4_cd = 0.0
        self.ability1_timer = 0.0
        self.ability2_timer = 0.0
        self.elliot_pizza_throw_pending = False
        self.elliot_rush_pending = False
        self.elliot_rush_charges = (
            settings.ELLIOT_RUSH_HOUR_START_CHARGES
            if character_id == "elliot" else 0
        )
        self.elliot_rush_timer = 0.0
        self.elliot_rush_stacks = 0
        self.elliot_rush_exhausted_pending = False
        self.elliot_exhausted_timer = 0.0
        self.chance_charges = 0
        self.chance_coin_tails = 0
        self.chance_weakness_tier = 0
        self.chance_vulnerable_stacks = 0
        self.chance_vulnerable_timer = 0.0
        self.chance_shot_pending = False
        self.chance_shot_windup_timer = 0.0
        self.chance_shot_visual_timer = 0.0
        self.chance_explosion_timer = 0.0
        self.chance_shot_charges = 0
        self.chance_gun_broken = False
        self.chance_hat_fix_timer = 0.0
        self.chance_feedback = ""
        self.chance_feedback_timer = 0.0
        self.dagger_windup_timer = 0.0
        self.dagger_windup_active = False
        self.dagger_direction = (1.0, 0.0)
        self.dagger_crouched_cast = False
        self.dagger_endlag_timer = 0.0
        self.dagger_resistance_timer = 0.0
        self.dagger_attack_timer = 0.0
        self.two_time_oblation = 0.0
        self.two_time_ritual_position: tuple[int, int] | None = None
        self.two_time_ritual_used = False
        self.ritual_channel_active = False
        self.ritual_channel_timer = 0.0
        self.ritual_channel_damage_events = 0
        self.ritual_channel_position: tuple[int, int] | None = None
        self.ritual_reveal_timer = 0.0
        self.ritual_feedback = ""
        self.ritual_feedback_timer = 0.0
        self.praying = False
        self.two_time_prayer_healed = 0.0
        self.crouch_speed_ramp = 0.0
        self.shedletsky_slash_windup_timer = 0.0
        self.shedletsky_slash_active_timer = 0.0
        self.shedletsky_slash_hit = False
        self.shedletsky_slash_direction = (1.0, 0.0)
        self.shedletsky_resistance_timer = 0.0
        self.shedletsky_slow_timer = 0.0
        self.shedletsky_chicken_charges = settings.SHEDLETSKY_CHICKEN_CHARGES
        self.shedletsky_chicken_regen_timer = 0.0
        self.shedletsky_chicken_regen_remaining = 0.0
        self.noob_cola_drink_timer = 0.0
        self.noob_cola_speed_timer = 0.0
        self.noob_cola_cleanse_pending = False
        self.noob_slateskin_drink_timer = 0.0
        self.noob_slateskin_timer = 0.0
        self.noob_slateskin_overheal_drain = False
        self.noob_slateskin_shatter_pending = False
        self.noob_ghostburger_eat_timer = 0.0
        self.noob_ghostburger_timer = 0.0
        self.noob_ghostburger_heal_budget = 0.0
        self.speed2_timer = 0.0
        self.helpless_timer = 0.0
        self.glitched_timer = 0.0
        self.glitched_level = 0
        self.poisoned_timer = 0.0
        self.poisoned_dps = 0.0
        self.poisoned_level = 0
        self.blindness_timer = 0.0
        self.slowness_x_timer = 0.0
        self.entangled_timer = 0.0
        self.aura_revealed_timer = 0.0
        self.clone_stealth_timer = 0.0
        self.clone_spawn_pending = False
        self.clone_mode = "aimless"
        self.is_clone = False
        self.coolgui_channel_timer = 0.0
        self.coolgui_teleport_pending = False
        self.coolgui_destination: tuple[int, int] | None = None
        self.crouched = False
        self.crouch_timer = 0.0
        self.clone_timer = 0.0
        self.shielded = False

    def set_center(self, cx: float, cy: float) -> None:
        self.rect.center = (int(cx), int(cy))
        self.pos_x = float(self.rect.x)
        self.pos_y = float(self.rect.y)

    # ---------- состояние ----------
    @property
    def blocking(self) -> bool:
        return self.block_timer > 0.0

    @property
    def charging(self) -> bool:
        return self.charge_timer > 0.0

    @property
    def invisible(self) -> bool:
        return (
            self.character_id == "noob" and self.noob_ghostburger_timer > 0.0
            or self.character_id == "007n7" and self.clone_stealth_timer > 0.0
            or self.character_id == "two_time" and self.crouched
        )

    # ---------- урон ----------
    def _absorb(self, amount: float) -> float:
        used = min(self.overheal, amount)
        self.overheal -= used
        return amount - used

    def lose_hp(self, amount: float) -> None:
        """Урон без неуязвимости (шипы, порча). Сначала расходуются щит и Overheal."""
        if amount <= 0.0:
            return
        hp_before = self.hp
        self.last_hp_loss = 0.0
        self.damage_events += 1
        if self.character_id == "two_time":
            self.crouch_speed_ramp = 0.0
            self.praying = False
            if self.dagger_resistance_timer > 0.0:
                amount *= settings.TWO_TIME_DAGGER_RESISTANCE_MULT
        if self.vulnerable_timer > 0.0:
            amount *= settings.SECOND_LIFE_VULNERABLE_MULT
        if self.character_id == "chance" and self.chance_vulnerable_timer > 0.0:
            amount *= 1.0 + (
                settings.CHANCE_VULNERABLE_DAMAGE_PER_STACK
                * self.chance_vulnerable_stacks
            )
        if (
            self.character_id == "007n7"
            and self.coolgui_channel_timer > settings.N7_C00LGUI_LATE_DAMAGE_WINDOW
        ):
            self.cancel_coolgui(force=True)
        if self.character_id == "shedletsky" and self.shedletsky_resistance_timer > 0.0:
            amount *= settings.SHEDLETSKY_SLASH_DAMAGE_MULT
        shield_used = min(self.shield, amount)
        self.shield -= shield_used
        amount -= shield_used
        if amount <= 0.0:
            return
        if (
            self.character_id == "shedletsky"
            and self.shedletsky_chicken_regen_timer > 0.0
            and amount >= settings.SHEDLETSKY_CHICKEN_REGEN_CANCEL_DAMAGE
        ):
            self.shedletsky_chicken_regen_timer = 0.0
            self.shedletsky_chicken_regen_remaining = 0.0
        hp_damage = self._absorb(amount)
        if (
            self.character_id == "two_time"
            and not self.second_life_used
            and hp_damage >= self.hp
            and (
                self.lms_active
                or (
                    self.two_time_ritual_used
                    and self.two_time_ritual_position is not None
                    and self.two_time_oblation >= 100.0
                )
            )
        ):
            self.last_hp_loss = self.hp
            if self.last_hp_loss >= 5.0:
                self.large_hp_damage_events += 1
            self.activate_second_life()
            return
        self.hp = max(0.0, self.hp - hp_damage)
        self.last_hp_loss = max(0.0, hp_before - self.hp)
        if self.last_hp_loss >= 5.0:
            self.large_hp_damage_events += 1

    def activate_second_life(self) -> bool:
        if self.character_id != "two_time" or self.second_life_used or self.hp <= 0.0:
            return False
        if not self.lms_active and (
            not self.two_time_ritual_used
            or self.two_time_ritual_position is None
            or self.two_time_oblation < 100.0
        ):
            return False

        oblation_ratio = max(0.0, min(1.0, self.two_time_oblation / 100.0))
        lms_crouched = self.lms_active and self.crouched
        lms_crouch_timer = self.crouch_timer if lms_crouched else 0.0
        self.second_life_used = True
        self.second_life_just_activated = True
        self.second_life_teleport_position = (
            self.two_time_ritual_position if not self.lms_active else None
        )
        self.two_time_oblation = 0.0
        self.block_timer = 0.0
        self.parry_timer = 0.0
        self.charge_timer = 0.0
        self.slow_timer = 0.0
        self.slow1_timer = 0.0
        self.burning_timer = 0.0
        self.burning_dps = 0.0
        self.helpless_timer = 0.0
        self.glitched_timer = 0.0
        self.glitched_level = 0
        self.poisoned_timer = 0.0
        self.poisoned_dps = 0.0
        self.poisoned_level = 0
        self.blindness_timer = 0.0
        self.slowness_x_timer = 0.0
        self.entangled_timer = 0.0
        self.shedletsky_slow_timer = 0.0
        self.aura_revealed_timer = 0.0
        self.coolgui_channel_timer = 0.0
        self.coolgui_teleport_pending = False
        self.coolgui_destination = None
        self.noob_cola_drink_timer = 0.0
        self.noob_slateskin_drink_timer = 0.0
        self.noob_ghostburger_eat_timer = 0.0
        self.noob_ghostburger_timer = 0.0
        self.clone_stealth_timer = 0.0
        self.crouched = lms_crouched
        self.crouch_timer = lms_crouch_timer
        self.crouch_speed_ramp = 0.0
        self.praying = False
        self.dagger_windup_active = False
        self.dagger_windup_timer = 0.0
        self.dagger_endlag_timer = 0.0
        self.ritual_channel_active = False
        self.ritual_channel_timer = 0.0
        self.shedletsky_chicken_regen_timer = 0.0
        self.shedletsky_chicken_regen_remaining = 0.0
        self.shedletsky_resistance_timer = 0.0
        self.shedletsky_slash_windup_timer = 0.0
        self.shedletsky_slash_active_timer = 0.0
        self.noob_cola_speed_timer = 0.0
        self.noob_slateskin_timer = 0.0
        self.noob_slateskin_overheal_drain = False
        self.noob_ghostburger_heal_budget = 0.0

        self.stamina = min(
            float(settings.PLAYER_MAX_STAMINA),
            self.stamina
            + settings.PLAYER_MAX_STAMINA
            * settings.SECOND_LIFE_STAMINA_RESTORE
            * (oblation_ratio if self.lms_active else 1.0),
        )
        self.exhausted = False
        bonus_ratio = oblation_ratio if self.lms_active else 1.0
        self.speed2_timer = settings.SECOND_LIFE_SPEED_TIME * bonus_ratio
        self.second_life_timer = settings.SECOND_LIFE_TIME * bonus_ratio
        self.invuln_timer = settings.SECOND_LIFE_INVULN * bonus_ratio
        if self.lms_active:
            self.max_hp_override = settings.SECOND_LIFE_LMS_MAX_HP
            self.hp = max(1.0, settings.SECOND_LIFE_LMS_HEAL * oblation_ratio)
            self.vulnerable_timer = 0.0
        else:
            self.hp = settings.SECOND_LIFE_HP
            self.vulnerable_timer = settings.SECOND_LIFE_VULNERABLE_TIME
        return True

    def take_damage(self, amount: float) -> None:
        if self.invuln_timer <= 0.0:
            self.lose_hp(amount)
            if not self.second_life_just_activated:
                self.invuln_timer = max(self.invuln_timer, settings.PLAYER_INVULN_TIME)

    def take_special_damage(self, amount: float) -> None:
        """Спецспособность убийцы: блок ломается, но урон снижается на 40%."""
        if self.blocking:
            amount *= 1.0 - settings.BLOCK_SPECIAL_REDUCTION
            self.block_timer = 0.0
        self.lose_hp(amount)

    def cancel_coolgui(self, force: bool = False) -> None:
        if force or self.coolgui_channel_timer > settings.N7_C00LGUI_LATE_DAMAGE_WINDOW:
            self.coolgui_channel_timer = 0.0
            self.coolgui_teleport_pending = False
            self.coolgui_destination = None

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
        return self.character_id == "guest" and self.punch_cd <= 0.0 and not self.charging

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
        self.ability4_cd = max(0.0, self.ability4_cd - dt)
        self.dagger_windup_timer = max(0.0, self.dagger_windup_timer - dt)
        self.dagger_endlag_timer = max(0.0, self.dagger_endlag_timer - dt)
        self.dagger_resistance_timer = max(0.0, self.dagger_resistance_timer - dt)
        self.dagger_attack_timer = max(0.0, self.dagger_attack_timer - dt)
        self.ritual_channel_timer = max(0.0, self.ritual_channel_timer - dt)
        self.ritual_reveal_timer = max(0.0, self.ritual_reveal_timer - dt)
        self.ritual_feedback_timer = max(0.0, self.ritual_feedback_timer - dt)
        self.second_life_timer = max(0.0, self.second_life_timer - dt)
        self.vulnerable_timer = max(0.0, self.vulnerable_timer - dt)
        self.chance_vulnerable_timer = max(0.0, self.chance_vulnerable_timer - dt)
        if self.chance_vulnerable_timer <= 0.0:
            self.chance_vulnerable_stacks = 0
        self.chance_shot_windup_timer = max(0.0, self.chance_shot_windup_timer - dt)
        self.chance_shot_visual_timer = max(0.0, self.chance_shot_visual_timer - dt)
        self.chance_explosion_timer = max(0.0, self.chance_explosion_timer - dt)
        self.chance_feedback_timer = max(0.0, self.chance_feedback_timer - dt)
        if self.chance_feedback_timer <= 0.0:
            self.chance_feedback = ""
        hat_fix_timer = self.chance_hat_fix_timer
        self.chance_hat_fix_timer = max(0.0, self.chance_hat_fix_timer - dt)
        if hat_fix_timer > 0.0 and self.chance_hat_fix_timer <= 0.0:
            self.chance_vulnerable_stacks = 0
            self.chance_vulnerable_timer = 0.0
            self.chance_weakness_tier = 0
            self.chance_coin_tails = 0
            self.vulnerable_timer = 0.0
            self.chance_gun_broken = False
            self.chance_feedback = "Hat fixed"
            self.chance_feedback_timer = 2.0
        self.block_timer = max(0.0, self.block_timer - dt)
        self.block_cd = max(0.0, self.block_cd - dt)
        self.parry_timer = max(0.0, self.parry_timer - dt)
        self.charge_cd = max(0.0, self.charge_cd - dt)
        self.punch_cd = max(0.0, self.punch_cd - dt)
        self.punch_attack_timer = max(0.0, self.punch_attack_timer - dt)
        self.slow_timer = max(0.0, self.slow_timer - dt)
        self.slow1_timer = max(0.0, self.slow1_timer - dt)
        self.boost_timer = max(0.0, self.boost_timer - dt)
        rush_timer = self.elliot_rush_timer
        self.elliot_rush_timer = max(0.0, rush_timer - dt)
        self.elliot_exhausted_timer = max(0.0, self.elliot_exhausted_timer - dt)
        if rush_timer > 0.0 and self.elliot_rush_timer <= 0.0:
            if self.elliot_rush_exhausted_pending:
                self.elliot_exhausted_timer = settings.ELLIOT_EXHAUSTED_DURATION
            self.elliot_rush_exhausted_pending = False
            self.elliot_rush_stacks = 0
        self.speed2_timer = max(0.0, self.speed2_timer - dt)
        self.glitched_timer = max(0.0, self.glitched_timer - dt)
        if self.glitched_timer <= 0.0:
            self.glitched_level = 0
        self.blindness_timer = max(0.0, self.blindness_timer - dt)
        self.slowness_x_timer = max(0.0, self.slowness_x_timer - dt)
        entangled = self.entangled_timer
        self.entangled_timer = max(0.0, self.entangled_timer - dt)
        if entangled > 0.0 and self.entangled_timer <= 0.0:
            self.boost_timer = max(
                self.boost_timer,
                settings.ONEBYONE_ENTANGLEMENT_ESCAPE_SPEED_DURATION,
            )
        self.aura_revealed_timer = max(0.0, self.aura_revealed_timer - dt)
        self.ability1_cd = max(0.0, self.ability1_cd - dt)
        self.ability2_cd = max(0.0, self.ability2_cd - dt)
        self.ability3_cd = max(0.0, self.ability3_cd - dt)
        self.ability1_timer = max(0.0, self.ability1_timer - dt)
        self.ability2_timer = max(0.0, self.ability2_timer - dt)
        self.shedletsky_slow_timer = max(0.0, self.shedletsky_slow_timer - dt)
        self.shedletsky_resistance_timer = max(0.0, self.shedletsky_resistance_timer - dt)
        slash_windup = self.shedletsky_slash_windup_timer
        if slash_windup > 0.0:
            self.shedletsky_slash_windup_timer = max(0.0, slash_windup - dt)
            if self.shedletsky_slash_windup_timer <= 0.0:
                self.shedletsky_slash_active_timer = settings.SHEDLETSKY_SLASH_ACTIVE_TIME
        else:
            self.shedletsky_slash_active_timer = max(
                0.0,
                self.shedletsky_slash_active_timer - dt,
            )
        self.clone_timer = max(0.0, self.clone_timer - dt)
        self.clone_stealth_timer = max(0.0, self.clone_stealth_timer - dt)
        self.helpless_timer = max(0.0, self.helpless_timer - dt)

        channel = self.coolgui_channel_timer
        self.coolgui_channel_timer = max(0.0, channel - dt)
        if channel > 0.0 and self.coolgui_channel_timer <= 0.0:
            self.coolgui_teleport_pending = True

        cola_drink = self.noob_cola_drink_timer
        self.noob_cola_drink_timer = max(0.0, cola_drink - dt)
        cola_just_finished = False
        if cola_drink > 0.0 and self.noob_cola_drink_timer <= 0.0:
            self.noob_cola_speed_timer = settings.NOOB_COLA_SPEED_TIME
            self.slow_timer = 0.0
            self.noob_cola_cleanse_pending = True
            cola_just_finished = True
        if not cola_just_finished:
            self.noob_cola_speed_timer = max(0.0, self.noob_cola_speed_timer - dt)

        slateskin_drink = self.noob_slateskin_drink_timer
        self.noob_slateskin_drink_timer = max(0.0, slateskin_drink - dt)
        overheal_drain_dt = dt
        slateskin_just_finished = False
        if slateskin_drink > 0.0 and self.noob_slateskin_drink_timer <= 0.0:
            self.noob_slateskin_timer = settings.NOOB_SLATESKIN_DURATION
            self.noob_slateskin_overheal_drain = False
            self.overheal = min(
                settings.NOOB_SLATESKIN_OVERHEAL,
                self.overheal + settings.NOOB_SLATESKIN_OVERHEAL,
            )
            slateskin_just_finished = True
        slateskin = self.noob_slateskin_timer
        if not slateskin_just_finished:
            self.noob_slateskin_timer = max(0.0, slateskin - dt)
        if slateskin > 0.0 and self.noob_slateskin_timer <= 0.0:
            self.ability2_cd = settings.NOOB_SLATESKIN_COOLDOWN
            self.speed2_timer = settings.NOOB_SLATESKIN_SPEED_TIME
            self.noob_slateskin_overheal_drain = True
            overheal_drain_dt = max(0.0, dt - slateskin)
        if self.noob_slateskin_overheal_drain:
            self.overheal = max(
                0.0,
                self.overheal - settings.NOOB_SLATESKIN_OVERHEAL_DRAIN * overheal_drain_dt,
            )
            if self.overheal <= 0.0:
                self.noob_slateskin_overheal_drain = False

        ghostburger_eat = self.noob_ghostburger_eat_timer
        self.noob_ghostburger_eat_timer = max(0.0, ghostburger_eat - dt)
        ghostburger_just_finished = False
        if ghostburger_eat > 0.0 and self.noob_ghostburger_eat_timer <= 0.0:
            missing_hp = max(
                0.0,
                float(getattr(self, "max_hp_override", settings.PLAYER_MAX_HP)) - self.hp,
            )
            self.noob_ghostburger_heal_budget = min(
                missing_hp,
                max(
                    settings.NOOB_GHOSTBURGER_MIN_HEAL,
                    min(settings.NOOB_GHOSTBURGER_MAX_HEAL, missing_hp * 0.25),
                ),
            )
            self.noob_ghostburger_timer = settings.NOOB_GHOSTBURGER_DURATION
            ghostburger_just_finished = True
        if self.noob_ghostburger_timer > 0.0 and not ghostburger_just_finished:
            max_hp = float(getattr(self, "max_hp_override", settings.PLAYER_MAX_HP))
            missing_hp = max(0.0, max_hp - self.hp)
            heal_speed = (
                settings.NOOB_GHOSTBURGER_MAX_HEAL
                / settings.NOOB_GHOSTBURGER_DURATION
                * (1.0 + max(0.0, 1.0 - self.hp / max_hp))
            )
            healed = min(missing_hp, self.noob_ghostburger_heal_budget, heal_speed * dt)
            self.hp += healed
            self.noob_ghostburger_heal_budget -= healed
            self.noob_ghostburger_timer = max(0.0, self.noob_ghostburger_timer - dt)
            if self.noob_ghostburger_timer <= 0.0:
                self.noob_ghostburger_heal_budget = 0.0

        self.crouch_timer = max(0.0, self.crouch_timer - dt)
        if self.crouch_timer <= 0.0:
            self.crouched = False
            self.crouch_speed_ramp = 0.0

        if self.shedletsky_chicken_regen_timer > 0.0:
            regen_dt = min(dt, self.shedletsky_chicken_regen_timer)
            max_hp = float(getattr(self, "max_hp_override", settings.PLAYER_MAX_HP))
            heal_rate = (
                settings.SHEDLETSKY_CHICKEN_REGEN_HEAL
                / settings.SHEDLETSKY_CHICKEN_REGEN_TIME
            )
            healed = min(
                max(0.0, max_hp - self.hp),
                self.shedletsky_chicken_regen_remaining,
                heal_rate * regen_dt,
            )
            self.hp += healed
            self.shedletsky_chicken_regen_remaining -= healed
            self.shedletsky_chicken_regen_timer = max(
                0.0,
                self.shedletsky_chicken_regen_timer - dt,
            )
            if self.shedletsky_chicken_regen_timer <= 0.0:
                self.shedletsky_chicken_regen_remaining = 0.0

    def use_ability1(self) -> bool:
        if (
            self.ability1_cd > 0.0
            or self.charging
            or self.helpless_timer > 0.0
            or self.coolgui_channel_timer > 0.0
            or self.coolgui_teleport_pending
        ):
            return False
        if self.character_id == "two_time":
            self.ability1_cd = settings.TWO_TIME_DAGGER_COOLDOWN
            self.dagger_windup_timer = settings.TWO_TIME_DAGGER_WINDUP
            self.dagger_windup_active = True
            self.dagger_crouched_cast = self.crouched
            aim_length = (self.aim_dx * self.aim_dx + self.aim_dy * self.aim_dy) ** 0.5 or 1.0
            self.dagger_direction = (self.aim_dx / aim_length, self.aim_dy / aim_length)
            self.dagger_resistance_timer = settings.TWO_TIME_DAGGER_RESISTANCE_TIME
            self.sprinting = False
            return True
        if self.character_id == "elliot":
            self.ability1_cd = settings.ELLIOT_PIZZA_COOLDOWN
            self.elliot_pizza_throw_pending = True
            return True
        if self.character_id == "noob":
            self.ability1_cd = settings.NOOB_COLA_COOLDOWN
            self.noob_cola_drink_timer = settings.NOOB_COLA_DRINK_TIME
            return True
        if self.character_id == "007n7":
            self.ability1_cd = settings.N7_CLONE_COOLDOWN
            self.clone_spawn_pending = True
            self.clone_stealth_timer = settings.N7_CLONE_STEALTH_TIME
            self.helpless_timer = settings.N7_CLONE_HELPLESS_TIME
            return True
        if self.character_id == "shedletsky":
            self.ability1_cd = settings.SHEDLETSKY_SLASH_COOLDOWN
            self.shedletsky_slash_windup_timer = settings.SHEDLETSKY_SLASH_WINDUP
            self.shedletsky_slash_active_timer = 0.0
            self.shedletsky_slash_hit = False
            aim_length = (self.aim_dx * self.aim_dx + self.aim_dy * self.aim_dy) ** 0.5 or 1.0
            self.shedletsky_slash_direction = (
                self.aim_dx / aim_length,
                self.aim_dy / aim_length,
            )
            self.shedletsky_resistance_timer = settings.SHEDLETSKY_SLASH_RESISTANCE_TIME
            self.shedletsky_slow_timer = max(
                self.shedletsky_slow_timer,
                settings.SHEDLETSKY_SLASH_SLOW_TIME,
            )
            return True
        if self.character_id == "chance":
            self.ability1_cd = settings.CHANCE_COIN_FLIP_COOLDOWN
            heads_chance = min(
                1.0,
                settings.CHANCE_COIN_HEADS_BASE
                + settings.CHANCE_COIN_HEADS_PITY * self.chance_coin_tails,
            )
            if random.random() < heads_chance:
                self.chance_coin_tails = 0
                if self.chance_charges < settings.CHANCE_MAX_CHARGES:
                    self.chance_charges += 1
                    self.chance_feedback = f"Heads: charge {self.chance_charges}/3"
                else:
                    self.chance_feedback = "Heads: charges full"
            else:
                self.chance_coin_tails += 1
                self.chance_weakness_tier += 1
                self.chance_vulnerable_stacks += 1
                self.chance_vulnerable_timer = settings.CHANCE_VULNERABLE_DURATION
                self.chance_feedback = (
                    f"Tails: Vulnerable {self.chance_vulnerable_stacks} "
                    f"(Weakness {self.chance_weakness_tier})"
                )
            self.chance_feedback_timer = 2.5
            return True
        self.ability1_cd = 18.0
        self.ability1_timer = 1.5
        if self.character_id == "guest":
            self.start_block()
        elif self.character_id == "dusekkar":
            self.shield = min(settings.SHIELD_MAX, self.shield + 35.0)
        elif self.character_id == "jane_doe":
            self.overheal = min(settings.GUEST_OVERHEAL_MAX, self.overheal + 20.0)
        elif self.character_id == "taph":
            self.shield = min(settings.SHIELD_MAX, self.shield + 20.0)
        elif self.character_id == "veeronica":
            self.ability1_timer = 5.0
        return True

    def use_ability2(self) -> bool:
        if self.character_id == "two_time" and self.crouched:
            self.crouched = False
            self.crouch_timer = 0.0
            self.crouch_speed_ramp = 0.0
            return True
        if self.character_id == "noob":
            if (
                self.charging
                or self.noob_slateskin_drink_timer > 0.0
                or self.helpless_timer > 0.0
                or self.coolgui_channel_timer > 0.0
                or self.coolgui_teleport_pending
            ):
                return False
            if self.noob_slateskin_timer > 0.0:
                if self.ability2_cd > 0.0:
                    return False
                self.noob_slateskin_timer = 0.0
                self.noob_slateskin_overheal_drain = True
                self.ability2_cd = settings.NOOB_SLATESKIN_COOLDOWN
                self.boost_timer = max(self.boost_timer, settings.NOOB_SLATESKIN_SPEED_TIME)
                self.noob_slateskin_shatter_pending = True
                return True
            if self.ability2_cd > 0.0:
                return False
            self.ability2_cd = settings.NOOB_SLATESKIN_RECAST_TIME
            self.noob_slateskin_drink_timer = settings.NOOB_SLATESKIN_DRINK_TIME
            return True
        if (
            self.ability2_cd > 0.0
            or self.charging
            or self.helpless_timer > 0.0
            or self.coolgui_channel_timer > 0.0
            or self.coolgui_teleport_pending
        ):
            return False
        if self.character_id == "elliot":
            self.elliot_rush_pending = True
            return True
        if self.character_id == "chance":
            if self.chance_gun_broken or self.chance_shot_pending:
                return False
            self.ability2_cd = settings.CHANCE_ONE_SHOT_COOLDOWN
            self.chance_shot_pending = True
            self.chance_shot_windup_timer = settings.CHANCE_ONE_SHOT_WINDUP
            self.chance_shot_charges = self.chance_charges
            self.chance_charges = 0
            self.chance_feedback = "One Shot winding up"
            self.chance_feedback_timer = settings.CHANCE_ONE_SHOT_WINDUP + 0.5
            return True
        if self.character_id == "007n7":
            self.ability2_cd = settings.N7_C00LGUI_COOLDOWN
            self.coolgui_channel_timer = settings.N7_C00LGUI_CHANNEL_TIME
            self.coolgui_teleport_pending = False
            return True
        if self.character_id == "two_time":
            self.ability2_cd = settings.TWO_TIME_CROUCH_COOLDOWN
            self.crouched = True
            self.crouch_timer = settings.TWO_TIME_CROUCH_DURATION
            self.crouch_speed_ramp = 0.0
            return True
        if self.character_id == "shedletsky":
            max_hp = float(getattr(self, "max_hp_override", settings.PLAYER_MAX_HP))
            if self.shedletsky_chicken_charges <= 0 or self.hp >= max_hp:
                return False
            self.shedletsky_chicken_charges -= 1
            self.ability2_cd = settings.SHEDLETSKY_CHICKEN_COOLDOWN
            self.hp = min(
                max_hp,
                self.hp + settings.SHEDLETSKY_CHICKEN_INSTANT_HEAL,
            )
            self.shedletsky_chicken_regen_timer = settings.SHEDLETSKY_CHICKEN_REGEN_TIME
            self.shedletsky_chicken_regen_remaining = settings.SHEDLETSKY_CHICKEN_REGEN_HEAL
            self.shedletsky_slow_timer = max(
                self.shedletsky_slow_timer,
                settings.SHEDLETSKY_CHICKEN_SLOW_TIME,
            )
            return True
        self.ability2_cd = 24.0
        self.ability2_timer = 4.0
        if self.character_id == "guest":
            self.start_charge()
        elif self.character_id == "builderman":
            self.shield = min(settings.SHIELD_MAX, self.shield + 25.0)
        elif self.character_id == "taph":
            self.slow_timer = 0.0
            self.invuln_timer = 1.0
        elif self.character_id == "veeronica":
            self.ability2_timer = 6.0
            self.boost_timer = 6.0
        elif self.character_id == "dusekkar":
            self.shield = min(settings.SHIELD_MAX, self.shield + 50.0)
        return True

    def use_ability3(self) -> bool:
        if self.character_id == "two_time":
            if (
                not self.two_time_ritual_used
                or self.two_time_ritual_position is None
                or self.ritual_channel_active
                or self.hp <= 0.0
            ):
                return False
            if not self.praying:
                self.two_time_prayer_healed = 0.0
                self.praying = True
            return True
        if (
            self.character_id == "007n7"
            and self.helpless_timer <= 0.0
            and self.coolgui_channel_timer <= 0.0
            and not self.coolgui_teleport_pending
        ):
            modes = settings.N7_CLONE_MODES
            self.clone_mode = modes[(modes.index(self.clone_mode) + 1) % len(modes)]
            return True
        if self.character_id == "chance":
            if (
                self.ability3_cd > 0.0
                or self.charging
                or self.helpless_timer > 0.0
                or self.hp <= 0.0
            ):
                return False
            charges = self.chance_charges
            rolled_hp = random.randint(
                settings.CHANCE_REROLL_HP_MIN,
                settings.CHANCE_REROLL_HP_MAX,
            )
            bonus = 0.05 * max(0, min(2, charges - 1))
            new_max_hp = min(
                float(settings.CHANCE_MAX_HP),
                rolled_hp * (1.0 + bonus),
            )
            old_max_hp = max(1.0, float(self.max_hp_override))
            hp_ratio = max(0.0, min(1.0, self.hp / old_max_hp))
            self.max_hp_override = new_max_hp
            self.hp = new_max_hp * hp_ratio
            self.chance_charges = 0
            self.ability3_cd = settings.CHANCE_REROLL_COOLDOWN
            self.chance_feedback = f"Rerolled: {new_max_hp:.0f} max HP"
            self.chance_feedback_timer = 2.5
            return True
        if (
            self.character_id != "noob"
            or self.ability3_cd > 0.0
            or self.charging
            or self.helpless_timer > 0.0
            or self.coolgui_channel_timer > 0.0
            or self.coolgui_teleport_pending
        ):
            return False
        self.ability3_cd = settings.NOOB_GHOSTBURGER_COOLDOWN
        self.noob_ghostburger_eat_timer = settings.NOOB_GHOSTBURGER_EAT_TIME
        return True

    def use_ability4(self) -> bool:
        if self.character_id == "chance":
            if (
                self.ability4_cd > 0.0
                or self.chance_charges < settings.CHANCE_HAT_FIX_CHARGES
                or self.chance_hat_fix_timer > 0.0
                or self.charging
                or self.hp <= 0.0
            ):
                return False
            self.ability4_cd = settings.CHANCE_HAT_FIX_COOLDOWN
            self.chance_charges = 0
            self.chance_hat_fix_timer = settings.CHANCE_HAT_FIX_DELAY
            self.chance_feedback = "Hat Fixing..."
            self.chance_feedback_timer = settings.CHANCE_HAT_FIX_DELAY + 0.5
            return True
        if (
            self.character_id != "two_time"
            or self.ability4_cd > 0.0
            or self.two_time_ritual_used
            or self.ritual_channel_active
            or self.charging
            or self.hp <= 0.0
        ):
            return False
        self.ability4_cd = settings.TWO_TIME_RITUAL_COOLDOWN
        self.ritual_channel_timer = settings.TWO_TIME_RITUAL_WINDUP
        self.ritual_channel_damage_events = self.damage_events
        self.ritual_channel_position = self.rect.center
        self.ritual_channel_active = True
        self.ritual_feedback = "Carving Ritual..."
        self.ritual_feedback_timer = settings.TWO_TIME_RITUAL_WINDUP
        return True

    def update(
        self,
        dt: float,
        keys,
        walls: list[pygame.Rect],
        speed_mult: float = 1.0,
        crouch_target: tuple[int, int] | None = None,
    ) -> None:
        self._tick_timers(dt)

        if self.ritual_channel_active or self.praying:
            self.sprinting = False
            self.stamina = min(
                float(settings.PLAYER_MAX_STAMINA),
                self.stamina + settings.STAMINA_REGEN * dt,
            )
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
        wants_sprint = (
            (keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
            and not self.dagger_windup_active
        )
        self.sprinting = (
            is_moving and wants_sprint and not self.exhausted
            and self.elliot_exhausted_timer <= 0.0
            and self.stamina > 0.0 and not self.blocking
            and not (
                self.noob_cola_drink_timer > 0.0
                or self.noob_slateskin_drink_timer > 0.0
                or self.noob_ghostburger_eat_timer > 0.0
            )
        )

        if self.blocking:
            speed_mult *= settings.BLOCK_SPEED_MULT
        if self.slow_timer > 0.0:
            speed_mult *= settings.SLOWNESS_II_MULT
        if self.slow1_timer > 0.0:
            speed_mult *= settings.SLOWNESS_I_MULT
        if self.slowness_x_timer > 0.0:
            speed_mult *= settings.ONEBYONE_ENTANGLEMENT_SLOW_MULT
        if (
            self.noob_cola_drink_timer > 0.0
            or self.noob_slateskin_drink_timer > 0.0
            or self.noob_ghostburger_eat_timer > 0.0
        ):
            speed_mult *= settings.NOOB_DRINK_SPEED_MULT
        if self.noob_slateskin_timer > 0.0:
            speed_mult *= settings.NOOB_SLATESKIN_SPEED_MULT
        if self.coolgui_channel_timer > 0.0:
            speed_mult *= settings.N7_C00LGUI_SLOW_MULT
        if self.boost_timer > 0.0:
            speed_mult *= settings.BLOCK_BOOST_MULT
        if self.noob_cola_speed_timer > 0.0:
            speed_mult *= settings.NOOB_COLA_SPEED_MULT
        if self.speed2_timer > 0.0:
            speed_mult *= settings.NOOB_SPEED_II_MULT
        if self.character_id == "elliot" and self.elliot_rush_timer > 0.0:
            speed_mult *= (
                1.0 + settings.ELLIOT_RUSH_HOUR_SPEED_PER_STACK
                * max(1, self.elliot_rush_stacks)
            )
        if self.character_id == "elliot" and self.elliot_exhausted_timer > 0.0:
            speed_mult *= settings.ELLIOT_EXHAUSTED_SPEED_MULT
        if self.character_id == "veeronica" and self.ability1_timer > 0.0:
            speed_mult *= 1.25
        if self.character_id == "shedletsky" and self.shedletsky_slow_timer > 0.0:
            speed_mult *= settings.SHEDLETSKY_SLOW_MULT
        if self.dagger_endlag_timer > 0.0:
            speed_mult *= 0.5

        if self.crouched:
            speed = (
                settings.TWO_TIME_CROUCH_RUN_SPEED
                if self.sprinting
                else settings.TWO_TIME_CROUCH_WALK_SPEED
            )
            if self.sprinting and crouch_target is not None and is_moving:
                to_target_x = crouch_target[0] - self.rect.centerx
                to_target_y = crouch_target[1] - self.rect.centery
                target_length = (to_target_x * to_target_x + to_target_y * to_target_y) ** 0.5
                toward_killer = (
                    target_length > 0.0
                    and (dx * to_target_x + dy * to_target_y) / target_length > 0.5
                )
                if toward_killer:
                    self.crouch_speed_ramp = min(
                        settings.TWO_TIME_CROUCH_SPEED_RAMP,
                        self.crouch_speed_ramp
                        + settings.TWO_TIME_CROUCH_SPEED_RAMP
                        * dt
                        / settings.TWO_TIME_CROUCH_SPEED_RAMP_TIME,
                    )
                else:
                    self.crouch_speed_ramp = 0.0
            else:
                self.crouch_speed_ramp = 0.0
            speed *= 1.0 + self.crouch_speed_ramp
        else:
            self.crouch_speed_ramp = 0.0
            speed = settings.PLAYER_SPRINT_SPEED if self.sprinting else settings.PLAYER_SPEED
        speed *= speed_mult
        self._move_axis(dx * speed * 60.0 * dt, "x", walls)
        self._move_axis(dy * speed * 60.0 * dt, "y", walls)

        if self.sprinting:
            stamina_drain = settings.STAMINA_DRAIN
            if self.character_id == "two_time" and self.crouched:
                stamina_drain *= 0.7
            self.stamina = max(0.0, self.stamina - stamina_drain * dt)
            if self.stamina <= 0.0:
                self.exhausted = True
        else:
            self.stamina = min(float(settings.PLAYER_MAX_STAMINA), self.stamina + settings.STAMINA_REGEN * dt)
            if self.exhausted and self.stamina >= settings.STAMINA_RECOVER_THRESHOLD:
                self.exhausted = False

    def draw(self, screen: pygame.Surface, cam_x: int = 0, cam_y: int = 0) -> None:
        if draw_survivor(self, screen, cam_x, cam_y):
            return

        base_rect = self.rect.move(-cam_x, -cam_y)
        depth_scale = 1.0 + max(0.0, base_rect.centery / 426.0) * settings.DEPTH_SCALE_RANGE
        model_w = int(46 * settings.MODEL_SCALE * depth_scale)
        model_h = int(58 * settings.MODEL_SCALE * depth_scale)
        cx, bottom = base_rect.centerx, base_rect.bottom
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
