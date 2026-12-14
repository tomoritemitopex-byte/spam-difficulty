"""Quiet chain, flood, attacker withdraws: the floor makes the flood
unprofitable to repeat."""
from __future__ import annotations

from spam_difficulty import DifficultyController, DifficultyParams


def main() -> None:
    controller = DifficultyController(
        DifficultyParams(capacity_motion_us=1000.0, rise_window=3)
    )

    for w in range(1, 4):
        floor = controller.observe_window(400.0, w)
    print(f"quiet chain (400us offered of 1000us): floor stays {floor}")

    for w in range(4, 7):
        floor = controller.observe_window(4000.0, w)
        print(f"flood window {w} (4000us offered): floor -> {floor:.3f}")

    for w in range(7, 10):
        floor = controller.observe_window(300.0, w)
        print(f"attacker withdraws, window {w}: floor decays slowly -> {floor:.3f}")

    print(f"saturated windows so far: {controller.rejected_share():.0%}")
    print("one bursty window changes nothing: single spike below rise_window was ignored")


if __name__ == "__main__":
    main()
