# 1.5.3 – különleges botok alapkövetése

**Nem élő Black Fairy teszt.** A készség vizuális formája nincs igazolva. A [Fisch Wiki Black Fairy adatlapja](https://fisch.wiki/wiki/black-fairy-rod/) (2027. január 1-jén ellenőrizve) külön, időzített Soul Judgement műveletet ír le. A sikeres időzítés a haladásra és a hal mozgására is hat. Az alkalmazás nem nyom automatikusan külön készségbillentyűt és nem próbálja pusztán időzítéssel kitalálni, mikor kellene megnyomni.

## Javítások

- Üres progresscsík: az új REEL csak független horgászati felirat, geometriailag elkülöníthető csík, ténylegesen látható keskeny jelölő és vékony, teljes szélességű üres progresszvájat mellett jelenhet meg. A háromképes megerősítés megmarad. A progress `progress_valid=False`; nincs kitalált haladás vagy siker.
- Színes perem: a jelölőnek a control csík szélén túl is kétoldali kontrasztot, keskeny és függőlegesen folytonos kiterjedést kell mutatnia.
- Feliratot eltakaró effekt: legfeljebb 0,8 másodperc a legutóbbi független erős felismeréstől; csak illeszkedő csíkméret, friss vékony marker és valódi progress esetén. Nem hosszabbítja meg önmagát, nincs progress nélküli kitalált vezérlés. A meglévő F9, fókusz-, elavult kép- és eredményvédelmek maradnak.
- A diagnosztika memóriában tartott, legfeljebb 900 mintás és 90 másodperces, kb. 10 Hz-es numerikus trace. Kézi JSON-export; nem osztja meg a program a közösségi szerverrel.

## Mérések

### Korábban kapott két játékvideó

6 fps, 640×360. Ugyanaz a 433 képkocka mindkét verzióban. A fájlok nincsenek a repóban. Nem teljes kézzel felcímkézett pontosságmérés.

| Mért eredmény | 1.5.2 | 1.5.3 |
| --- | ---: | ---: |
| Képkocka | 433 | 433 |
| REEL-nek minősített kép | 199 | 199 |
| REEL-kép észlelt jelölővel | 199 | 199 |
| Visszajátszásban megerősített siker | 3 | 3 |

A két verzió besorolása, a vezérlő fázisa és a felismert marker koordinátája minden képen megegyezett. A speciális bot külön képességéről ezek a felvételek nem adnak hiteles vizuális mintát.

### Geometriai detektor mikrobenchmark

Parancs: `PYTHONPATH=app python tools/geometry_benchmark.py` (a régi verzió app könyvtárával is futtatható).

45 hívás változatonként, 3 szín × 3 markerpozíció × 5 ismétlés, mesterséges képek, azonos helyi Linux/Python/NumPy környezet. Csak a geometriai függvény ideje, nem képernyőfelvétel, UI, teljes detektor vagy játékkésés.

| Metrika | 1.5.2 | 1.5.3 |
| --- | ---: | ---: |
| Medián | 88,68 ms | 25,67 ms |
| Átlag | 94,38 ms | 31,68 ms |

A vektorizált markerkeresés ugyanazokat az alapvető kontraszt- és szórásvizsgálatokat végzi egyetlen tömbműveletben.

### Tesztek

169 alkalmazásteszt (17 új regresszió), 64 integráció, 12 hosting; összesen 245. Az új regressziók a nullához közeli/hiányzó haladás, a színes perem, a felirat-takarás, a hamis marker, a friss megerősítés és a numerikus trace vizsgálatai. A Windows/macOS csomagokat a GitHub Actions ellenőrzi. Az élő játék és a különleges Black Fairy képesség automatikus aktiválása továbbra is ellenőrizetlen.
