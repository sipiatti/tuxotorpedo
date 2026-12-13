# TuxoTorpedo Advanced 🐧🚢

*[English below](#english)*

Pingvines, **felturbózott torpedójáték** Python 3 + pygame alapon, a Tuxo játékcsalád tagja
([Tuxdoku](https://github.com/sipiatti/tuxdoku), [TuxoMiner](https://github.com/sipiatti/tuxominer), [TuxoRovás](https://github.com/sipiatti/tuxorovas) és a többiek mellett).

> **Szerző:** Siposs Attila <sipiatti@gmail.com>  
> A játék *vibe coding* technikával, a **Grok Bot** segítségével készült.

## A játék

Tux hajója egy hosszú, 5 sávos (A–E) tengeri útvonalon halad felfelé a kikötőig. A képernyő csak egy **5 × 7-es ablakot** mutat, ez a hajóval együtt gördül. A hajó az ablak alsó harmadában áll, előtte 5 sor látszik.

Egy kör:

1. **Lövés**: kattints egy mezőre, vagy írd be a mezőt (pl. `C5`) és Enter. A sorok az ablakban 1–7-ig vannak számozva alulról. Szóköz: nem lövök.
2. **Haladás** egy sort: egyenesen, vagy közben átsorolva balra/jobbra (nyilak). Ellenséges hajón nem lehet átmenni.
3. **Az ellenség visszalő**: minden el nem süllyedt hajó, amelynek lőtávolságán belül vagy, lő – minden körben.

* **Radar:** a hajó körül R mezőig lát (négyzetes távolság; Könnyű 3, Nehéz 2, vásárolható 4-ig). A többi köd, oda csak vaktában lőhetsz. A látott hajók lőtávolságát piros sáv jelzi. A ködből lövő hajót a torkolattüze elárulja, de rosszabbul céloz.
* **Ellenség:** őrnaszád (1 mező, lőtáv 2), romboló (2, lőtáv 3), cirkáló (3, lőtáv 3), csatahajó (4, lőtáv 4, 2-es lövedék). A szegecses, **páncélos** hajók mezőihez 2 találat kell.
* **Páncél:** minden találat csökkenti; 0-nál a következő találat elsüllyeszt.
* **Próbálkozások:** az egész expedícióra Könnyű fokozaton 4, Nehézen 2 (azaz 3, illetve 1 újrakezdés). Elsüllyedés után a szint újrakezdhető a szint eleji állapotból; ha elfogynak, vége a játéknak.
* **Radarbólya:** a kör lövése helyett kiteszed (3 × 3 mezőt felderít), a hajó ebben a körben horgonyon marad, az ellenség viszont lő.
* **Beúszás:** ha a célvonal már látszik, és nincs több el nem süllyedt ellenség előtted, a hajó magától beúszik a kikötőbe.
* **Bolt** minden szint előtt: nehéz torpedó, sortűz, mélységi bomba, radarbólya, javítás, páncélzat +1, radar +1. A sima torpedó korlátlan.
* **Módok:** Expedíció (8 szint) és Végtelen tenger; Könnyű és Nehéz fokozat. Külön rekordlista mindegyikhez.
* Pontos folytatás (Folytatás) a szint közepéről is, magyar és angol felület, M / S: zene / hangok, F11: teljes képernyő.

## Futtatás

```
python3 -m tuxotorpedo            # --mute, --fullscreen, --lang en
python3 -m unittest discover -s tests -t .
python3 tools/simulate.py 100     # egyensúly-szimuláció (erős gépi játékos)
python3 tools/screenshots.py DIR  # képernyőképek
```

Függőség: `python3-pygame` (2.1+). Mentés: `~/.local/share/tuxotorpedo/progress.json`.

## Licenc

MIT © 2026 Siposs Attila. A grafika és a hangok CC0, a Baloo 2 betűtípus SIL OFL 1.1 – lásd a [CREDITS.md](CREDITS.md) fájlt.

## English

TuxoTorpedo Advanced is a souped-up battleship game. Tux sails up a long, five-lane sea track seen through a scrolling 5 × 7 window and a radar fog. Each turn: fire one shot (click, or type a cell like `C5` + Enter), then advance one row (straight or sidestep), then **every enemy ship still afloat within range fires back**.

* Armored ships need two hits per cell; you have armor points, and a hit at 0 armor sinks you.
* **Attempts are shared by the whole expedition**: 4 on Easy, 2 on Hard (3 / 1 retries of the level).
* The radar buoy uses up the turn's shot and the ship stays at anchor (the enemy still fires).
* With the finish line in view and no enemy ship left ahead, the ship sails into the harbor by itself.
* Sink ships for coins and spend them in the shipyard between levels. Expedition (8 levels) and Endless, Easy and Hard, records, mid-level resume, Hungarian and English UI.

Run: `python3 -m tuxotorpedo` (needs python3-pygame). License: MIT © 2026 Siposs Attila.
