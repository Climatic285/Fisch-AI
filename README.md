<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

<p align="center"><img src="docs/fisch.svg" width="72" alt="Fisch AI"></p>
<h1 align="center">Fisch AI Control Center v1.5.4 Beta</h1>
<p align="center">
  <a href="https://github.com/Climatic285/Fisch-AI/releases"><strong>↓ Downloads / Releases</strong></a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/archive/refs/heads/main.zip">Python source</a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_v1.5.3_tutorial.mp4">Tutorial MP4</a>
  &nbsp;·&nbsp; <a href="VALTOZASNAPLO.md">Changelog</a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/actions">Builds</a>
</p>
<p align="center"><a href="https://ko-fi.com/climatic285"><img src="docs/support.svg" alt="Support" width="124" height="36"></a></p>

## Magyar

A Fisch AI a Roblox ablakában képernyő alapján követi a SHAKE és REEL állapotokat. Kézi horgászatból is tanulhat, és külön horgászbotprofilokat kezel. A kezelőfelület magyar.

### Letöltés

A v1.5.4 forráskódja elérhető; az új telepítők a sikeres GitHub build után jelennek meg. A legutóbbi ellenőrzött csomagok az alábbiak.

A **[v1.5.3 Beta](https://github.com/Climatic285/Fisch-AI/releases/tag/v1.5.3)** kiadás mindhárom platformon elkészült.

| Rendszer | Letöltés | Ellenőrzés |
| --- | --- | --- |
| Windows x64 | [**EXE telepítő**](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_Setup_v1.5.3.exe) | ✅ Build, önellenőrzés, felületpróba |
| macOS, Apple Silicon (M-sorozat) | [**DMG**](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-arm64.dmg) · [ZIP](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-arm64.zip) | ✅ Build, önellenőrzés, felületpróba, DMG ellenőrzése |
| macOS, Intel | [**DMG**](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-x86_64.dmg) · [ZIP](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-x86_64.zip) | ✅ Build, önellenőrzés, felületpróba, DMG ellenőrzése |

[SHA-256 ellenőrzőösszegek](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/SHA256SUMS.txt) · [Sikeres GitHub build (mindhárom platform)](https://github.com/Climatic285/Fisch-AI/actions/runs/53170466359)

A Windows EXE közvetlenül letölthető, nem kell ZIP-et kibontani vagy Pythont telepíteni. A Mac-alkalmazások nem rendelkeznek Apple Developer ID-val vagy notarizálással. A Windows telepítő aláíratlan. A tényleges Roblox-játékvezérlést és a telepítést végfelhasználói gépen még külön tesztelni kell.

### Fejlesztési állapot

| Fejlesztés | Állapot |
| --- | --- |
| Helyi EXE készítés | ✅ Build szkript, Windows CI-n elkészült telepítő |
| GitHub automatikus build | ✅ Három platform, tesztelés, új verzió automatikus kiadása |
| macOS-kompatibilitás | ✅ Intel és Apple Silicon csomagok; élő játékteszt még szükséges |
| Közös AI-tanulás | 🟡 Központi HTTPS-szerver működik zárt, meghívásos próbában; egyéni kulcsokkal |

A [build futás](https://github.com/Climatic285/Fisch-AI/actions/runs/53170466359) mindhárom platformon sikeres volt, és a kiadási feladat is befejeződött. A Windows CI-n a csendes telepítés és az azonos verzió újratelepítése adatmegőrzéssel is sikeres volt. Ezek nem jelentenek garantált, hibamentes működést az élő játékban, és nem igazolják a teljes automatikus frissítési láncot valós felhasználói gépen.

### Újdonságok az 1.5.4-ben – gyorsabb és változó szélességű REEL

- A háromképes megerősítés egyetlen, legfeljebb 0,24 mp-es, továbbra is látható REEL-kiesést áthidalhat; a hiányzó kép nem számít felismerésnek, és nincs elavult célra vezérlés. A valós SHAKE, eszköztár, ismételt kiesés vagy más geometria megszakítja a jelöltet.
- A megerősítést megelőző megbízható képek haladásadatait is hozzáadja ugyanahhoz a fogáshoz. A gyors fogásoknál nem vesznek el az első mérések; visszamenőleges egérminta nincs, 86%-nál továbbra sincs siker.
- A felirattal megerősített geometriai út 16–225 referenciapixeles csíkokra bővült szigorúbb jelölő- és alakvizsgálattal. A szélsőséges szélességek mesterséges tesztek, nem ellenőrzött botlista.
- Régióalapú és vektorizált fő detektor, progresscsík-gyorsítótár, vektorizált eszköztárvizsgálat. A 199 korábbi REEL-képen a fő függvény medián ideje 31,65 ms → 1,78 ms volt helyben; a teljes játékbeli reakcióidő ettől eltér.
- 266 sikeres helyi teszt, 433 visszajátszott képkockán változatlan besorolás, 199/199 jelölő és 3 megerősített fogás. [Mérési jegyzőkönyv](docs/FAST_REEL_VALIDATION.md). Élő játék és a különleges képesség automatizálása még nem igazolt.

### Újdonságok az 1.5.3-ban – speciális botok alapkövetése

- A közvetlen REEL indulás üres haladássávnál is felismerhető, ha a horgászati felirat, a keskeny marker és az üresnek látszó külön progresscsík együttesen látszik; a haladás ilyenkor ismeretlen, nem nulla vagy siker.
- Színes csík szélén is keres jelölőt. Az aktív REEL felirat rövid eltakarásakor (legfeljebb 0,8 mp) szigorúbb geometriai felismeréssel folytat, kizárólag látható, friss csík és haladás mellett; az eltakart jelölőre nem küld bemenetet.
- Vektorizált geometriai markerkeresés; 45 mesterséges, színes képen a medián feldolgozási idő 88,68 ms-ról 25,67 ms-ra csökkent azonos helyi környezetben (nem teljes élő képfeldolgozás).
- A két korábbi videó 433 képe változatlanul 199/199 jelölőt és 3 megerősített sikert adott; 245 teszt helyben sikeres. [1.5.3 ellenőrzés és korlátok](docs/SPECIAL_REEL_VALIDATION.md).
- Hiba esetén STOP, majd **Beállítások → Haladó beállítások megjelenítése → Adatkezelés / közösség → Névtelen diagnosztika mentése (JSON)**. Az utolsó 90 mp numerikus felismeréseit tárolja memóriában, kép, fiókadat vagy automatikus feltöltés nélkül. A Black Fairy Soul Judgement külön aktiválása továbbra is kézi, amíg nincs hiteles vizuális minta.

### Újdonságok az 1.5.2-ben

- A haljelölő felismerése akkor is, ha a fehér horgászcsík szélére kerül; színes csík követése igazolt REEL mellett átmenetileg hiányzó haladásjelzés esetén is.
- Pontosabb előrejelzés és csíkszélességhez korlátozott fékezés; rövid képkiesés után friss jelölővel folytat, a korábbi sebességet nem használja. A F9 és a fókuszbiztonság változatlan.
- A két korábbi felvétel 199 REEL-nek minősített képe közül korábban 197, most 199 tartalmazott felismert haljelölőt. A numerikus próbapadon is javult a követés. [Részletes mérés és korlátok](docs/REEL_VALIDATION.md).
- 216 alkalmazás-/integrációs és 12 hosztolási teszt helyben sikeres. A valós játékban mért fogási arány és az összes bot különleges mechanikája még nincs igazolva.

### Újdonságok az 1.5.1-ben

- **Automatikus frissítés** (alapból kikapcsolva). A Beállítások → Program- és botadat-frissítések alatt engedélyezhető az automatikus letöltés, telepítés és újraindítás.
- A telepítés csak a program nyugalmi állapotában, legalább 15 másodperc megszakítás nélküli szünet után indul. A horgászat, megfigyelés, prompt, modelltanítás és várakozó közösségi művelet elsőbbséget élvez.
- A GitHub-kiadást és SHA-256 kivonatot a külön frissítő ismét ellenőrzi; a tanulási adatok mentése az `UpdateBackups` mappába kerül. Hibánál a korábbi program visszaállítását megkísérli, ugyanazt a kiadást nem próbálja újra végtelenül.
- Windows x64-en a szabványos helyi telepítés, Macen az írható Applications vagy saját Applications mappában lévő FischAI.app támogatott. A Mac ZIP alapján frissít; a DMG kézi telepítéshez használható.
- A v1.5.0 → v1.5.1 frissítést **egyszer kézzel** kell telepíteni, mivel a korábbi verzió még nem telepít automatikusan. A funkció béta; az automatikus teljes frissítési folyamat valós végfelhasználói gépen még ellenőrizendő. Az SHA-256 nem helyettesíti a kiadói aláírást.

### Újdonságok az 1.5.0-ban

- Négy fő fül: **Horgászat, AI, Prompt, Beállítások**. A gyakori műveletek rögtön elérhetők, a haladó lehetőségek összecsukhatók.
- Egyszerű botválasztás és START / STOP / Tanulj tőlem közvetlenül a kezdőlapon.
- Magyar feliratos oktatóvideó készült a demófelületről a GitHub build során.

### Az 1.4.0-ban bevezetett funkciók

- **222 botnév**, 183 statisztikás tétel a [Fisch Wiki listájából](https://fisch.wiki/wiki/fishing-rods/) és a [Black Fairy Rod adatlapjáról](https://fisch.wiki/wiki/black-fairy-rod/). Forrásellenőrzés: 2027-01-01. A lista nem garantáltan teljes; a még ismeretlen bothoz egyedi profil adható meg.
- Többféle színű, geometriailag megfelelő horgászcsík felismerése független képi megerősítéssel. A különleges botképességek (például Soul Judgement) automatikus aktiválása még nem igazolt.
- A Beállításokban kikapcsolható, automatikus GitHub-kiadáskeresés és napi wiki-adatfrissítés. SHA-256-tal ellenőrzött csomagletöltés, kézi telepítési lehetőség. A meglévő tanulási adatok megmaradnak.
- A helyi közösségi szerver új botlistát kezel. Nyilvános, korlátlan közös adatgyűjtés nincs.

### Oktatóvideó

**1 perc 4 másodperc, Full HD MP4, magyar feliratokkal.** Az alkalmazás valódi bemutatófelületét mutatja be (nem élő játékfelvétel). Botválasztás, START, STOP, kézi tanítás, promptok és haladó beállítások.

- [**Oktatóvideó letöltése – MP4**](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_v1.5.3_tutorial.mp4).
- [Írásos útmutató](UTMUTATO.md).

### Első indítás

1. Windows: a letöltött EXE telepítőt futtasd, külön Python nem szükséges. Mac: a chiphez illő DMG-ből vagy alkalmazás-ZIP-ből másold az appot az Applications mappába. [Mac útmutató](MAC.md).
2. A Horgászat fülön válaszd ki a botot. A Beállítások → Haladó beállítások alatt ellenőrizheted a Roblox-ablakot; a felismerési próbához az automatikát hagyd kikapcsolva.
3. A Beállítások → Haladó beállítások → Felismerési próba gombbal indíts próbát, válts át a Robloxra, és horgássz kézzel. Nyomj F9-et, majd olvasd el a Naplót.

![SHAKE és REEL szemléltetése](docs/reel.svg)

*A kép sematikus ábra. A 86% még nem igazolt sikeres fogás.*

| Funkció | Billentyű |
| --- | --- |
| Tanulás kézi játékból | F6 |
| Jóváhagyott terv indítása | F7 |
| Horgászati mód | F8 |
| Leállítás | **F9** (Mac: szükség esetén Fn + F9) |
| Kijelölt fogás eredményének javítása | F10 / F11 |

A program kezelőfelülete elrejthető, a Robloxnak vezérlés közben előtérben kell maradnia. Macen a képernyőfelvételhez, a bevitel figyeléséhez és az aktív vezérléshez külön rendszerengedélyek szükségesek.

### Közösségi tanulás

A [PythonAnywhere WSGI-adapter és telepítési útmutató](hosting/README.md) elkészült az egyéni kulcsos zárt próbához. Az ingyenes hosztoló a saját hozzáférési naplóiban IP-címeket rögzíthet; nyilvános, korlátlan adatgyűjtést még nem nyitunk meg. A próbaszerver címét és egyéni kulcsát az üzemeltető adja az engedélyezett résztvevőknek.

Az új fogások megosztása és a közös modell használata külön választható. A megosztás alapból ki van kapcsolva. A helyi szerver és a résztvevők kulcskezelése elérhető. A több gépről elérhető HTTPS-szerver zárt, meghívásos próbában működik; a kulcsot az üzemeltető biztosítja. [Közösségi útmutató](KOZOSSEG.md).

### Helyi összeállítás

- [Windows EXE](BUILD.md) · `powershell -ExecutionPolicy Bypass -File .\build.ps1`
- [Mac DMG / ZIP](MAC.md) · `bash build-mac.sh`
- [GitHub automatikus build](https://github.com/Climatic285/Fisch-AI/actions/workflows/build-release.yml)

### Adatkezelés és korlátok

Frissítés előtt készíts másolatot a mentési mappáról. Windows: `%LOCALAPPDATA%\FischAI`. Mac: `~/Library/Application Support/FischAI`. Az internetes taktikakereső elküldi a keresőkérdést. Az Ollama opcionális helyi szolgáltatás. Élő játékban a hibamentes működés nincs igazolva, különösen Macen. Ellenőrizd a játék szabályait az aktív automatika használata előtt.

[Felhasználói útmutató](UTMUTATO.md) · [Korábbi ellenőrzési jegyzőkönyv](ELLENORZES.md)

## English

Fisch AI detects SHAKE and REEL in the Roblox window and can learn from manual play. Its interface is Hungarian. Version 1.5.2 improves marker-edge tracking, predictive braking and short frame-gap recovery. [Validation and limitations](docs/REEL_VALIDATION.md). Version 1.5.3 adds initial empty-trough recognition, colored edge marker recovery, faster shape-based detection and a local 90-second numeric diagnostic export. Version 1.5.4 improves initial REEL recovery and fast-catch evidence, supports more extreme bar widths with stronger geometric guards, and accelerates the primary vision path. [Validation](docs/FAST_REEL_VALIDATION.md). New installers follow the successful build; the links below are the last verified v1.5.3 packages. Black Fairy special action activation remains manual. Version 1.5.1 adds opt-in unattended updates on supported installations; install v1.5.1 manually once. Full real-device upgrades remain unverified. Version 1.5.0 introduced four simplified tabs and includes the 222-name rod catalog, geometry-based reel detection and optional update checks with verified package downloads. [Hungarian tutorial video](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_v1.5.3_tutorial.mp4). Special action automation and live gameplay are not yet verified.

- **Windows x64:** [Download EXE installer](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_Setup_v1.5.3.exe). Python is bundled.
- **macOS:** Apple Silicon [DMG](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-arm64.dmg) / [ZIP](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-arm64.zip); Intel [DMG](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-x86_64.dmg) / [ZIP](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-x86_64.zip). Open the DMG or extract the macOS app ZIP. See the [Mac guide](MAC.md). Both Mac architectures passed build, launch, GUI and disk image checks.
- Start with calibration and leave automatic mouse and keyboard permissions off. F6 observes manual play, F7 runs an approved plan, F8 starts fishing mode and F9 stops.
- Community sharing is opt-in. The local server can be tested now. A shared HTTPS endpoint is live for an invitation-only pilot. See [community setup](KOZOSSEG.md).
- [Source build](BUILD.md) · [Mac build](MAC.md) · [Actions](https://github.com/Climatic285/Fisch-AI/actions)

Installers are not commercially signed or notarized. Live gameplay remains unverified. Back up your local data and check the game's applicable rules.

## Русский

Fisch AI распознаёт SHAKE и REEL в окне Roblox и может учиться на ручной игре. Интерфейс на венгерском языке. Версия 1.5.2 улучшает отслеживание маркера у края полосы, торможение и восстановление после краткой потери кадров. [Проверка и ограничения](docs/REEL_VALIDATION.md). Версия 1.5.3 улучшает распознавание пустой шкалы, края цветной полосы и временного перекрытия интерфейса; добавлен локальный числовой журнал за 90 секунд. Версия 1.5.4 ускоряет основной детектор, улучшает подтверждение коротких фаз REEL и поддерживает более узкие и широкие полосы при усиленной проверке. Ниже — проверенные пакеты 1.5.3; новые будут доступны после сборки. Особое действие Black Fairy остаётся ручным. В версии 1.5.1 добавлено автоматическое обновление с явным согласием. Первую установку 1.5.1 нужно выполнить вручную. Полное обновление на устройстве пользователя ещё не проверено. В версии 1.5.0 интерфейс упрощён до четырёх вкладок; сохранены каталог из 222 названий удочек, распознавание по геометрии и опциональная проверка обновлений. [Видеоинструкция на венгерском](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_v1.5.3_tutorial.mp4). Автоматизация особых действий ещё не проверена.

- **Windows x64:** [Скачать EXE](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI_Setup_v1.5.3.exe). Python входит в комплект.
- **macOS:** Apple Silicon [DMG](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-arm64.dmg) / [ZIP](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-arm64.zip); Intel [DMG](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-x86_64.dmg) / [ZIP](https://github.com/Climatic285/Fisch-AI/releases/download/v1.5.3/FischAI-1.5.3-x86_64.zip). Откройте DMG или распакуйте ZIP приложения. См. [руководство](MAC.md). Сборка, запуск, проверка интерфейса и образа диска прошли на обеих архитектурах.
- Сначала проверьте распознавание без автоматического управления. F6 — наблюдение, F7 — утверждённый план, F8 — рыбалка, F9 — остановка.
- Обмен данными добровольный. Локальный сервер доступен для проверки. Общий HTTPS-сервер работает в закрытом тестовом режиме по приглашениям. [Настройка](KOZOSSEG.md).
- [Сборка Windows](BUILD.md) · [Сборка Mac](MAC.md) · [Actions](https://github.com/Climatic285/Fisch-AI/actions)

Коммерческая цифровая подпись и нотарификация отсутствуют. Работа в самой игре ещё не проверена. Сохраните резервную копию данных и проверьте правила игры.
