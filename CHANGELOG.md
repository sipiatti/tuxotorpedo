# Changelog

## 0.1.0 – 2026-12-13
- Fixed: while the ship sailed into the finish by itself, the cells scrolling in at the bottom of the board stayed blank (white); they now show water.
- Enemy accuracy raised on both difficulties, Hard clearly more than Easy (Hard base 50%, Easy 33%). Both start with 10 armor; Hard gets more harbor repair (+9) and starting coins (80).
- Reaction volley: on the early levels (Easy 1–4, Hard 1–3) a newly spotted enemy ship fires back at once, even if the revealing shot sank it, so early levels are no longer damage-free.
- Balance tuned with a stronger autoplay bot.
- Scrolling 5×7 view over a 5-lane sea track, radar fog, fire → sail → enemy fire turns.
- Every unsunk enemy ship within gun range fires every turn.
- Enemy fleet (patrol boat, destroyer, cruiser, battleship), armored ships; fleets grow with the level, also on early levels.
- Attempts for the whole expedition: Easy 4, Hard 2 (hearts in the HUD, retry from the level-start state).
- Radar buoy uses up the turn's shot, the ship stays at anchor.
- Automatic sail into the harbor when the finish line is in view and no enemy is left ahead.
- Coins and shipyard: heavy torpedo, salvo, depth charge, radar buoy, repair, hull +1, radar +1.
- Expedition (8 levels) + Endless, Easy/Hard, records, mid-level save and "Folytatás".
- HU/EN UI, help screen, IBus-safe keyboard (coordinates typed as e.g. C5 + Enter).
- Tests and a balance simulation (tools/simulate.py); Debian packaging.
