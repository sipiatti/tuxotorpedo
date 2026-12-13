# Changelog

## 0.1.0 – 2026-12-13
- Scrolling 5×7 view over a 5-lane sea track, radar fog, fire → sail → enemy fire turns.
- Every unsunk enemy ship within gun range fires every turn.
- Enemy fleet (patrol boat, destroyer, cruiser, battleship), armored ships; slightly larger fleets, also on early levels.
- Attempts for the whole expedition: Easy 4, Hard 2 (hearts in the HUD, retry from the level-start state).
- Radar buoy uses up the turn's shot, the ship stays at anchor.
- Automatic sail into the harbor when the finish line is in view and no enemy is left ahead.
- Coins and shipyard: heavy torpedo, salvo, depth charge, radar buoy, repair, hull +1, radar +1.
- Expedition (8 levels) + Endless, Easy/Hard, records, mid-level save and "Folytatás".
- HU/EN UI, help screen, IBus-safe keyboard (coordinates typed as e.g. C5 + Enter).
- Tests and a balance simulation (tools/simulate.py); Debian packaging.
