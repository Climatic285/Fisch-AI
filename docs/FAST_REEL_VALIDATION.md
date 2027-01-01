# 1.5.4 – gyorsabb REEL-észlelés és rövid kapások

**Nem élő fogási arány.** A cél a képi detektor munkájának csökkentése, az első REEL-képek megőrzése és többféle geometria felismerése. Az egérvezérlés, F9, fókuszbiztonság és a különleges botképességek korlátai változatlanok. A Soul Judgement és más külön készség automatikus aktiválása nem igazolt.

## Megerősítési szabály

Három külön időbélyegű, egyező REEL-kép és legalább 0,07 mp szükséges, legfeljebb 0,65 mp-es jelöltablakon belül. A jelölt egyetlen, az utolsó megbízható képtől számított legfeljebb 0,24 mp-es kiesést áthidalhat, ha a REEL jelenlétére még vannak képi jelek. Nem számít plusz mintának. A valódi SHAKE, eszköztár, más csíkgeometria vagy ismételt kiesés törli. Nincs REEL-vezérlés a megerősítés előtt. Az első megbízható képek mért értékei csak a sikeres megerősítés után kerülnek az adott fogás metrikáihoz; nincs visszamenőleg kitalált egérművelet. A teljes fogásra vonatkozó vizuális eredményszabályok változatlanok.

## Vizsgált videók és helyi mikrobenchmark

A két korábban kapott játékvideó 6 fps-re mintázva, 640×360 felbontásban, összesen 433 kép. A felvételek nincsenek a repóban; az alábbi mérés nem teljes kézzel felcímkézett pontosságvizsgálat.

| Eredmény | 1.5.3 | 1.5.4 |
| --- | ---: | ---: |
| REEL-nek minősített képkocka | 199 | 199 |
| REEL-kép észlelt markerrel | 199 | 199 |
| Megerősített siker a visszajátszásban | 3 | 3 |

A két verzió besorolása, vezérlőfázisa, markerkoordinátája és fogásösszesítése minden képen megegyezett.

Az 1.5.3 által REEL-nek minősített 199 képet a fő `Vision.find_reel` függvényen is külön átfuttattuk azonos előző csíkadattal (`hint=True`); az 1.5.3 által WAIT-nek minősített 165 képen külön mértük az `idle_hotbar` függvényt. Az azonos Linux/Python/NumPy környezetben, faliórával mért mediánok és átlagok:

| Metrika | 1.5.3 | 1.5.4 |
| --- | ---: | ---: |
| Fő REEL detektor, medián | 31,652 ms | 1,780 ms |
| Fő REEL detektor, átlag | 34,055 ms | 3,322 ms |
| Eszköztárvizsgálat, medián | 1,951 ms | 0,788 ms |

Mind a 364 függvényhívás kimenete (csík, jelölő, progress, illetve eszköztár) a két verzióban azonos. A fő gyorsulás a ténylegesen vizsgált 640×360-as képi részterületen végzett RGB-fényességvizsgálatból, a progress-sáv sorainak újrafelhasználásából és a vektorizált marker-/eszköztárkeresésből ered. Az eredmény nem tartalmaz képrögzítést, SHAKE- és eredménykeresést, hálózatot, vezérlést vagy játékfizikát; Windows/macOS élő teljesítménye eltérhet.

## Szélsőséges csíkszélességek

Mesterséges 16, 20, 25, 29, 220 és 225 px széles kontrollsávokon a független horgászati felirattal a geometriai út felismerte a csíkot és a jelölőt, hibahatár 2 referenciapixel. Az eredeti tartományon kívüli jelöltek erősebb kitöltés-egyenletességet és függőleges, keskeny marker-bizonyítékot igényelnek. A felirat nélküli teljesen új szélsőséges csík, sima csíkhatár és vastag grafika elutasítását külön teszteljük. Nem jelent igazolt támogatást az összes bothoz, képarányhoz vagy játékfrissítéshez.

## Tesztek

190 alkalmazásteszt (21 új), 64 integrációs, 12 hosting teszt. Összesen 266. A GitHub Actions külön ellenőrzi a Windows-telepítőt, a két macOS-architektúrát és a demófelületet. Élő játékbeli visszajelzés továbbra is szükséges.
