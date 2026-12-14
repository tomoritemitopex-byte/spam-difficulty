# spam-difficulty

Rung 7 of the QCCD-native chain.

Bitcoin's difficulty bounds how fast anyone can hash. That defense does not
exist here: there is no hash race, the machine itself is the bottleneck. The
native spam of a QCCD chain is *queue saturation* — flood the mempool with
cheap ops, and the ion trap spends its day shuttling garbage instead of
serving real users. So difficulty is not a hash target. It is a **price on
device time**.

## The rule

1. **Capacity is physics.** Each block window, the device can serve a fixed
   declared motion budget (rungs 3–5 shapes). That number is a constant of
   the machine, not a vote.
2. **Difficulty is a fee floor, in µs.** `fee_floor` is the minimum
   fee-per-microsecond-of-declared-motion an op must pay to be admitted.
3. **It rises fast under saturation, decays slowly after.** If offered
   demand exceeds capacity for `rise_window` consecutive windows, the floor
   multiplies by `rise_factor`. The floor only decays after `decay_delay`
   consecutive quiet windows — asymmetric on purpose: an attacker who
   saturates pays a rising floor, then must stay completely quiet for
   `decay_delay` consecutive windows before any relief. A quiet chain does
   not crash its floor to zero.
4. **A floor.** The floor never goes below `min_floor`. Quiet chains stay
   affordable; nothing is ever free.
5. **No single-window panic.** One bursty window changes nothing; only a
   sustained run moves the floor. This kills burst-timing games.

## What it is not

- Not a hash difficulty. Nobody races.
- Not a market price. It is a control loop with a floor and hysteresis.
- Not secret. Every parameter is declared, and the window-by-window state
  is auditable.

## Five Machines scoreboard

| # | Machine | Status |
|---|---------|--------|
| 1 | Polyglot Router | N/A — stdlib Python only |
| 2 | Elm | N/A — no UI surface in this rung |
| 3 | Bend/Dafny/property tests | ✅ property tests: hysteresis, asymmetry, floor, burst immunity |
| 4 | TLA+ | N/A — single control loop; monotonicity covered by tests |
| 5 | Playwright + SOL gate | N/A — no browser surface |

## Demo

```
python -m spam_difficulty
```

Walks a chain through quiet → flood → attacker withdraws → floor stays up
long enough to make the flood unprofitable.

## Status

**Pre-hardware.** Capacity numbers are declared constants (same honesty
flag as rung 4), not measurements.
