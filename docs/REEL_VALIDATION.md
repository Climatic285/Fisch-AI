# REEL pontossági ellenőrzés – 1.5.2 Beta

Ez visszajátszásos és szimulált ellenőrzés, **nem élő, automatikus Roblox-horgászati teszt**. A horgászat eredménye változhat a bot, a játékfrissítés, az ablakméret, a hardver és a késleltetés függvényében. A különleges botképességeket nem igazoltuk.

## Korábban kapott két játékfelvétel

A két, korábban feltöltött felvételből másodpercenként 6 képet mintáztunk, a detektor mindkét változatát 640×360 felbontáson futtattuk. A videók nem részei a repónak. A jelölő jelenlétét a REEL-nek minősített képeken számoltuk; nem teljes kézzel felcímkézett pontossági mérés.

| Mérőszám | 1.5.1 | 1.5.2 |
| --- | ---: | ---: |
| Feldolgozott képek | 433 | 433 |
| REEL-nek felismert képek | 199 | 199 |
| REEL-képek észlelt haljelölővel | 197 | 199 |
| Utólag szemrevételezett javított széli jelölők | – | 2 |
| Visszajátszásban megerősített siker | 3 | 3 |

A két hibás képen a jelölő a fehér téglalap szélét fedte. A csíkhatáron túlnyúló, vékony függőleges jel felismerése visszanyerte őket. A SHAKE/REEL/WAIT besorolás a két felvételen nem változott. A rövid második videó a veszteségüzenet megjelenése után, de még az eredmény végleges időbeli megerősítése előtt véget ér; nem számoltuk új sikernek vagy igazolt veszteségnek.

## Numerikus vezérlési próbapad

`PYTHONPATH=app python tools/reel_benchmark.py`

Bottól független, mesterséges mozgás: 20 véletlenmag, 3 gyorsulás, 2 késleltetés, zajjal/képkieséssel és anélkül, 4 csíkszélességgel (960 darab 24 másodperces futás változatonként). A mért érték a cél a csíkon belül töltött időaránya. A fizika csak közelítés, az értékek nem valós fogási százalékok.

| Csíkszélesség (referenciapixel) | 1.5.1 | 1.5.2 |
| --- | ---: | ---: |
| 48 | 61.07% | 68.58% |
| 76 | 77.55% | 82.95% |
| 124 | 92.90% | 95.27% |
| 170 | 97.99% | 99.24% |

A csík méretéhez igazított, korlátozott fékezés, időbélyeghez igazított sebességszűrés és a képkiesés utáni friss újraindítás a cél. A meglévő botprofilok, neurális adatok és közösségi protokoll változatlanok. Nem alkalmazunk bemenetet elavult képre; fókuszvesztés, tartós képkiesés, álló kép vagy F9 továbbra is leállítja a vezérlést.
