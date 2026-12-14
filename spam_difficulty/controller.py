"""Rung 7: difficulty as a price on device time.

A control loop with a floor and hysteresis. Rises fast under sustained
saturation, decays slowly, never panics on one window, never reaches zero.
"""
from __future__ import annotations

from dataclasses import dataclass, field


class DifficultyError(ValueError):
    pass


@dataclass(frozen=True)
class DifficultyParams:
    capacity_motion_us: float
    min_floor: float = 0.001
    rise_factor: float = 2.0
    decay_factor: float = 0.5
    rise_window: int = 3
    decay_delay: int = 2

    def __post_init__(self) -> None:
        if self.capacity_motion_us <= 0:
            raise DifficultyError("capacity must be positive")
        if self.min_floor <= 0:
            raise DifficultyError("min_floor must be positive")
        if self.rise_factor <= 1.0:
            raise DifficultyError("rise_factor must exceed 1")
        if not 0 < self.decay_factor < 1:
            raise DifficultyError("decay_factor must be in (0, 1)")
        if self.rise_window < 1:
            raise DifficultyError("rise_window must be at least 1")
        if self.decay_delay < 1:
            raise DifficultyError("decay_delay must be at least 1")


@dataclass
class DifficultyController:
    params: DifficultyParams
    fee_floor: float = field(init=False)
    _saturated_run: int = field(default_factory=int, init=False)
    _quiet_run: int = field(default_factory=int, init=False)
    history: list[dict] = field(default_factory=list, init=False)

    def __post_init__(self) -> None:
        self.fee_floor = self.params.min_floor

    def observe_window(self, offered_motion_us: float, window: int) -> float:
        """Feed one block window's offered demand; returns the new floor.

        A window is saturated when offered demand exceeds capacity. The
        floor rises only after `rise_window` consecutive saturated windows;
        it decays only after `decay_delay` consecutive quiet windows — the
        asymmetry is the point: an attacker who floods must pay a rising
        floor, then stay completely quiet longer than the flood lasted
        before any relief.
        """
        if offered_motion_us < 0:
            raise DifficultyError("negative demand")
        saturated = offered_motion_us > self.params.capacity_motion_us
        if saturated:
            self._saturated_run += 1
            self._quiet_run = 0
            if self._saturated_run >= self.params.rise_window:
                self.fee_floor *= self.params.rise_factor
        else:
            self._quiet_run += 1
            self._saturated_run = 0
            if self._quiet_run >= self.params.decay_delay and self.fee_floor > self.params.min_floor:
                self.fee_floor = max(
                    self.params.min_floor,
                    self.fee_floor * self.params.decay_factor,
                )
        record = {
            "window": window,
            "offered_motion_us": offered_motion_us,
            "saturated": saturated,
            "fee_floor": self.fee_floor,
        }
        self.history.append(record)
        return self.fee_floor

    def admits(self, fee_per_us: float) -> bool:
        return fee_per_us >= self.fee_floor

    def rejected_share(self) -> float:
        """Fraction of saturated windows so far — the spam pressure trace."""
        if not self.history:
            return 0.0
        sat = sum(1 for r in self.history if r["saturated"])
        return sat / len(self.history)
