import sys
import traceback
from pathlib import Path

import pygame

SRC_DIR = Path(__file__).resolve().parent
src_dir = str(SRC_DIR)
if src_dir in sys.path:
    sys.path.remove(src_dir)
sys.path.insert(0, src_dir)

from game import Game


def main() -> int:
    exit_code = 0
    try:
        if not pygame.get_init():
            pygame.init()
        Game().run()
    except Exception:
        traceback.print_exc()
        try:
            (SRC_DIR / "crash.log").write_text(traceback.format_exc(), encoding="utf-8")
        except OSError:
            pass
        exit_code = 1
        if sys.stdin is not None and sys.stdin.isatty():
            input("Press Enter to exit...")
    finally:
        pygame.quit()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
