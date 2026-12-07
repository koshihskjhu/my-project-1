import logging

import pygame

import settings


MUSIC_LAYERS = {
    "layer_1": settings.SOUNDS_DIR / "JOHN_LAYER1_FINAL.ogg",
    "layer_2": settings.SOUNDS_DIR / "JOHN_LAYER2_FINAL.ogg",
    "layer_3": settings.SOUNDS_DIR / "JOHN_LAYER3_FINAL.ogg",
    "chase": settings.SOUNDS_DIR / "JOHN_CHASE_FINAL_New.ogg",
}

_RADIUS_STEP = (settings.TERROR_RADIUS - settings.CHASE_RADIUS) / 3
MUSIC_RADII = {
    "layer_1": settings.TERROR_RADIUS,
    "layer_2": settings.TERROR_RADIUS - _RADIUS_STEP,
    "layer_3": settings.TERROR_RADIUS - 2 * _RADIUS_STEP,
    "chase": settings.CHASE_RADIUS,
}


class KillerMusic:
    def __init__(self) -> None:
        self._current_track: str | None = None
        self._paused = False
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
        except pygame.error as error:
            logging.warning("Killer music is unavailable: %s", error)
            self._available = False
        else:
            self._available = True

    def update(self, killer_id: str, distance: float) -> None:
        if not self._available:
            return

        if killer_id != "johndoe":
            self.stop()
            return

        track = next(
            (name for name in ("chase", "layer_3", "layer_2", "layer_1") if distance <= MUSIC_RADII[name]),
            None,
        )
        if track == self._current_track:
            self.resume()
            return
        if track is None:
            self.stop()
            return

        path = MUSIC_LAYERS[track]
        if not path.is_file():
            raise FileNotFoundError(f"John Doe music track is missing: {path}")
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.play(-1)
        except pygame.error as error:
            raise RuntimeError(f"Could not play John Doe music track: {path}") from error
        self._current_track = track
        self._paused = False

    def pause(self) -> None:
        if self._available and self._current_track is not None and not self._paused:
            pygame.mixer.music.pause()
            self._paused = True

    def resume(self) -> None:
        if self._available and self._current_track is not None and self._paused:
            pygame.mixer.music.unpause()
            self._paused = False

    def stop(self) -> None:
        if self._available and self._current_track is not None:
            pygame.mixer.music.stop()
        self._current_track = None
        self._paused = False
