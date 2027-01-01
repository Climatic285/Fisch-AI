<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

<p align="center"><img src="docs/fisch.svg" width="72" alt="Fisch AI"></p>
<h1 align="center">Fisch AI Control Center v1.3.1 Beta</h1>
<p align="center">
  <a href="https://github.com/Climatic285/Fisch-AI/releases"><strong>↓ Downloads / Releases</strong></a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/archive/refs/heads/main.zip">Python source</a>
  &nbsp;·&nbsp; <a href="VALTOZASNAPLO.md">Changelog</a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/actions">Builds</a>
</p>
<p align="center"><a href="https://ko-fi.com/climatic285"><img src="docs/support.svg" alt="Support" width="124" height="36"></a></p>

## Magyar

A Fisch AI a Roblox ablakában képernyő alapján követi a SHAKE és REEL állapotokat. Kézi horgászatból is tanulhat, és külön horgászbotprofilokat kezel. A kezelőfelület magyar.

### Letöltés

Az 1.3.1 új, egyesített Windows és Mac buildje ellenőrzés alatt áll. A sikeres kiadások a [Releases](https://github.com/Climatic285/Fisch-AI/releases) oldalon jelennek meg. A legutóbbi igazolt csomagok:

| Rendszer | Csomag | Ellenőrzés |
| --- | --- | --- |
| Windows x64 | [1.3.0 EXE](https://github.com/Climatic285/Fisch-AI/actions/runs/53063858336/artifacts/18370787264) | Sikeres build és önellenőrzés |
| macOS, Apple Silicon (M-sorozat) | [1.3.0 DMG](https://github.com/Climatic285/Fisch-AI/actions/runs/53063858289/artifacts/18369204960) | Sikeres build és felületpróba |
| macOS, Intel | [Build](https://github.com/Climatic285/Fisch-AI/actions) | A korábbi buildben a DMG-készítés hibázott. Az új változat ZIP-tartalékot készít. |

Az Actions-archívumok letöltéséhez GitHub-bejelentkezés szükséges és idővel lejárhatnak. A Release-fájlok tartós letöltések. A Windows telepítő aláíratlan. A Mac-alkalmazások nem rendelkeznek Apple Developer ID-val vagy notarizálással.

### Első indítás

1. Windows: a ZIP-ből kibontott telepítőt futtasd, külön Python nem szükséges. Mac: a chiphez illő DMG-ből vagy alkalmazás-ZIP-ből másold az appot az Applications mappába. [Mac útmutató](MAC.md).
2. A Beállítások oldalon válaszd ki a Roblox-ablakot. A felismerési próbához az egér- és billentyűvezérlést hagyd kikapcsolva.
3. Az adatkezelési oldalon válaszd a Kalibráció gombot, válts át a Robloxra, és horgássz kézzel. Nyomj F9-et, majd olvasd el a Naplót.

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

Az új fogások megosztása és a közös modell használata külön választható. A megosztás alapból ki van kapcsolva. A helyi szerver és a résztvevők kulcskezelése elérhető. Több géphez közösen elérhető HTTPS-szerver szükséges, amely jelenleg nincs üzembe helyezve. [Közösségi útmutató](KOZOSSEG.md).

### Helyi összeállítás

- [Windows EXE](BUILD.md) · `powershell -ExecutionPolicy Bypass -File .\build.ps1`
- [Mac DMG / ZIP](MAC.md) · `bash build-mac.sh`
- [GitHub automatikus build](https://github.com/Climatic285/Fisch-AI/actions/workflows/build-release.yml)

### Adatkezelés és korlátok

Frissítés előtt készíts másolatot a mentési mappáról. Windows: `%LOCALAPPDATA%\FischAI`. Mac: `~/Library/Application Support/FischAI`. Az internetes taktikakereső elküldi a keresőkérdést. Az Ollama opcionális helyi szolgáltatás. Élő játékban a hibamentes működés nincs igazolva, különösen Macen. Ellenőrizd a játék szabályait az aktív automatika használata előtt.

[Felhasználói útmutató](UTMUTATO.md) · [Korábbi ellenőrzési jegyzőkönyv](ELLENORZES.md)

## English

Fisch AI detects SHAKE and REEL in the Roblox window and can learn from manual play. Its interface is Hungarian.

- **Windows x64:** run the installer from [Releases](https://github.com/Climatic285/Fisch-AI/releases) or the successful Actions build. Python is bundled.
- **macOS:** choose arm64 for Apple Silicon or x86_64 for Intel. Open the DMG or extract the macOS app ZIP. See the [Mac guide](MAC.md). The Intel packaging fix is being tested.
- Start with calibration and leave automatic mouse and keyboard permissions off. F6 observes manual play, F7 runs an approved plan, F8 starts fishing mode and F9 stops.
- Community sharing is opt-in. The local server can be tested now. A shared HTTPS server still needs deployment. See [community setup](KOZOSSEG.md).
- [Source build](BUILD.md) · [Mac build](MAC.md) · [Actions](https://github.com/Climatic285/Fisch-AI/actions)

Installers are not commercially signed or notarized. Live gameplay remains unverified. Back up your local data and check the game's applicable rules.

## Русский

Fisch AI распознаёт SHAKE и REEL в окне Roblox и может учиться на ручной игре. Интерфейс на венгерском языке.

- **Windows x64:** установщик доступен в [Releases](https://github.com/Climatic285/Fisch-AI/releases) или успешных сборках Actions. Python входит в комплект.
- **macOS:** arm64 для Apple Silicon, x86_64 для Intel. Откройте DMG или распакуйте ZIP приложения. См. [руководство](MAC.md). Исправление упаковки Intel проверяется.
- Сначала проверьте распознавание без автоматического управления. F6 — наблюдение, F7 — утверждённый план, F8 — рыбалка, F9 — остановка.
- Обмен данными добровольный. Локальный сервер доступен для проверки. Общий HTTPS-сервер ещё не развёрнут. [Настройка](KOZOSSEG.md).
- [Сборка Windows](BUILD.md) · [Сборка Mac](MAC.md) · [Actions](https://github.com/Climatic285/Fisch-AI/actions)

Коммерческая цифровая подпись и нотарификация отсутствуют. Работа в самой игре ещё не проверена. Сохраните резервную копию данных и проверьте правила игры.
