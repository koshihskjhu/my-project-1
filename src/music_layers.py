import logging

import pygame

import settings


MUSIC_LAYERS = {
    "lms": settings.SOUNDS_DIR / "Eternal_hope_eternal_fight_better_quality.mp3.mpeg",
    "c00lkidd_007n7_lms": settings.SOUNDS_DIR / "Meet_Your_Making.ogg",
    "1x1_shedletsky_lms": settings.SOUNDS_DIR / "1xShed_LSS-1.ogg",
    "johndoe_layer_1": settings.SOUNDS_DIR / "JOHN_LAYER1_FINAL.ogg",
    "johndoe_layer_2": settings.SOUNDS_DIR / "JOHN_LAYER2_FINAL.ogg",
    "johndoe_layer_3": settings.SOUNDS_DIR / "JOHN_LAYER3_FINAL.ogg",
    "johndoe_chase": settings.SOUNDS_DIR / "JOHN_CHASE_FINAL_New.ogg",
    "c00lkidd_layer_1": settings.SOUNDS_DIR / "Ceaseless_Jollity_Layer_1.ogg",
    "c00lkidd_layer_2": settings.SOUNDS_DIR / "Ceaseless_Jollity_Layer_2.ogg",
    "c00lkidd_layer_3": settings.SOUNDS_DIR / "Ceaseless_Jollity_Layer_3.ogg",
    "c00lkidd_chase": settings.SOUNDS_DIR / "Ceaseless_Jollity_Chase.ogg",
    "1x1_layer_1": settings.SOUNDS_DIR / "Severe_Storm_Warninglayer1.ogg",
    "1x1_layer_2": settings.SOUNDS_DIR / "Severe_Storm_Warninglayer2.ogg",
    "1x1_layer_3": settings.SOUNDS_DIR / "Severe_Storm_Warninglayer3.ogg",
    "1x1_chase": settings.SOUNDS_DIR / "Severe_Storm_WarningChase.ogg",
    "slasher_layer_1": settings.SOUNDS_DIR / "Jason_layer_1.mp3.mpeg",
    "slasher_layer_2": settings.SOUNDS_DIR / "Jason_layer_2.ogg",
    "slasher_layer_3": settings.SOUNDS_DIR / "Jason_layer_3.ogg",
    "slasher_chase": settings.SOUNDS_DIR / "Jason_chase.ogg",
}
KILLER_MUSIC_TRACKS = {
    "johndoe": {
        "layer_1": "johndoe_layer_1",
        "layer_2": "johndoe_layer_2",
        "layer_3": "johndoe_layer_3",
        "chase": "johndoe_chase",
    },
    "c00lkidd": {
        "layer_1": "c00lkidd_layer_1",
        "layer_2": "c00lkidd_layer_2",
        "layer_3": "c00lkidd_layer_3",
        "chase": "c00lkidd_chase",
    },
    "1x1": {
        "layer_1": "1x1_layer_1",
        "layer_2": "1x1_layer_2",
        "layer_3": "1x1_layer_3",
        "chase": "1x1_chase",
    },
    "slasher": {
        "layer_1": "slasher_layer_1",
        "layer_2": "slasher_layer_2",
        "layer_3": "slasher_layer_3",
        "chase": "slasher_chase",
    },
}
LMS_SPECIAL_TRACKS = {
    ("c00lkidd", "007n7"): "c00lkidd_007n7_lms",
    ("1x1", "shedletsky"): "1x1_shedletsky_lms",
}
LMS_TRACK_DURATIONS = {
    "lms": settings.LMS_TIME_LIMIT,
    "c00lkidd_007n7_lms": settings.LMS_C00LKIDD_007N7_DURATION,
    "1x1_shedletsky_lms": settings.LMS_1X1_SHEDLETSKY_DURATION,
}
MAP_AMBIENTS = {
    map_data["id"]: settings.SOUNDS_DIR / (
        "Brandon.ogg"
        if map_data["id"] == "brandon_place"
        else "SHATTERED.mp3.mpeg"
    )
    for map_data in settings.MAP_ROSTER
}


def lms_track_for(killer_id: str, survivor_id: str | None) -> str:
    return LMS_SPECIAL_TRACKS.get((killer_id, survivor_id), "lms")


def lms_duration_for(killer_id: str, survivor_id: str | None) -> float:
    return LMS_TRACK_DURATIONS[lms_track_for(killer_id, survivor_id)]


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

    def update(
        self,
        killer_id: str,
        distance: float,
        lms_active: bool = False,
        survivor_id: str | None = None,
    ) -> None:
        if not self._available:
            return

        if lms_active:
            track = lms_track_for(killer_id, survivor_id)
        elif killer_id not in KILLER_MUSIC_TRACKS:
            self.stop()
            return
        else:
            layer = next(
                (name for name in ("chase", "layer_3", "layer_2", "layer_1") if distance <= MUSIC_RADII[name]),
                None,
            )
            track = KILLER_MUSIC_TRACKS[killer_id].get(layer) if layer is not None else None
        if track == self._current_track:
            self.resume()
            return
        if track is None:
            self.stop()
            return

        path = MUSIC_LAYERS[track]
        if not path.is_file():
            raise FileNotFoundError(f"Music track is missing: {path}")
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.play(-1)
        except pygame.error as error:
            raise RuntimeError(f"Could not play music track: {path}") from error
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


class MapAmbientMusic:
    def __init__(self) -> None:
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._channel: pygame.mixer.Channel | None = None
        self._active = False
        self._paused = False
        self._current_map: str | None = None
        self._unavailable_maps: set[str] = set()
        self._normal_volume = 0.6
        self._danger_volume = 0.15
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
        except pygame.error as error:
            logging.warning("Map ambient music is unavailable: %s", error)
            self._available = False
        else:
            self._available = True

    def _load(self, map_id: str) -> pygame.mixer.Sound:
        path = MAP_AMBIENTS[map_id]
        cache_key = str(path)
        if cache_key in self._sounds:
            return self._sounds[cache_key]
        if not path.is_file():
            raise FileNotFoundError(f"Map ambient track is missing: {path}")
        try:
            sound = pygame.mixer.Sound(str(path))
        except pygame.error as error:
            raise RuntimeError(f"Could not load map ambient track: {path}") from error
        self._sounds[cache_key] = sound
        return sound

    def update(self, map_id: str, in_danger: bool) -> None:
        if not self._available:
            return
        if map_id not in MAP_AMBIENTS or map_id in self._unavailable_maps:
            self.stop()
            return

        if map_id != self._current_map:
            self.stop()
            self._current_map = map_id
        if not self._active:
            path = MAP_AMBIENTS[map_id]
            if not path.is_file():
                logging.warning("Map ambient track is missing; ambience disabled for %s: %s", map_id, path)
                self._unavailable_maps.add(map_id)
                return
            sound = self._load(map_id)
            if self._channel is None:
                self._channel = pygame.mixer.Channel(pygame.mixer.get_num_channels() - 1)
            self._channel.play(sound, loops=-1)
            self._active = True
            self._paused = False

        self._channel.set_volume(
            self._danger_volume if in_danger else self._normal_volume
        )
        if self._paused:
            self.resume()

    def pause(self) -> None:
        if self._active and not self._paused:
            self._channel.pause()
            self._paused = True

    def resume(self) -> None:
        if self._active and self._paused:
            self._channel.unpause()
            self._paused = False

    def stop(self) -> None:
        if self._active:
            self._channel.stop()
        self._active = False
        self._paused = False
        self._current_map = None
