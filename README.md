> **1.3.0 Beta** · [Közösségi tanulás és helyi szerver](KOZOSSEG.md) · [Windows build](https://github.com/Climatic285/Fisch-AI/actions/workflows/windows.yml) · A lenti letöltés és SHA-256 az 1.2.0 kiadáshoz tartozik.

<p align="center"><a href="#magyar"><strong>Magyar</strong></a> &nbsp;·&nbsp; <a href="#english"><strong>English</strong></a> &nbsp;·&nbsp; <a href="#русский"><strong>Русский</strong></a></p>

<p align="center"><img src="docs/fisch.svg" width="72" alt="Fisch AI"></p>
<h1 align="center">Fisch AI Control Center v1.2.0 Beta</h1>

<p align="center">
  <a href="https://github.com/Climatic285/Fisch-AI/actions/runs/53057438742/artifacts/18367723810"><strong>↓ Windows x64 (.exe in ZIP)</strong></a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/archive/9677188a3012f8d5f93a93afb3161f068dff7ee3.zip">Python 3.12 (.zip)</a>
  &nbsp;·&nbsp; <a href="VALTOZASNAPLO.md">Release notes</a>
  &nbsp;·&nbsp; <a href="https://github.com/Climatic285/Fisch-AI/actions/workflows/windows.yml">Windows builds</a>
</p>

<p align="center"><a href="https://ko-fi.com/climatic285" title="Ko-fi · Climatic285"><img src="docs/support.svg" alt="Support" width="124" height="36"></a></p>

<details>
<summary>SHA-256 · FischAI_Setup_v1.2.0.exe · <a href="https://github.com/Climatic285/Fisch-AI/actions/runs/53057438742">Build #2</a></summary>

```text
5b7b779da725c276a90d86f363ae6b490d99997ad362ac2d9383d639dea2e5f8
```

</details>

## Magyar

A Fisch AI a Roblox ablakában követi a SHAKE gombot és a REEL sávot. Kézi horgászat közben megfigyelheti, hogyan tartod a halat a sávban, és horgászbotonként külön modellben tanulhat a mozdulataidból.

### Első indítás

1. A privát tárolóhoz hozzáférő GitHub-fiókkal töltsd le a **Windows x64** csomagot. Csomagold ki, majd indítsd el a `FischAI_Setup_v1.2.0.exe` fájlt. A telepítő tartalmazza a Pythont. Digitális aláírása nincs.
2. A **Beállítások** oldalon válaszd ki a Roblox-ablakot. Az első próbához hagyd kikapcsolva az automatikus egér- és billentyűvezérlést.
3. Az adatkezelési oldalon válaszd a **Kalibráció** gombot. Öt másodperced van átváltani a játékra. Horgássz kézzel, majd nyomj **F9**-et, és nézd meg a Naplót.

A letöltés hét napig él. Ha lejárt, a [Windows builds](https://github.com/Climatic285/Fisch-AI/actions/workflows/windows.yml) oldalon válaszd a **Run workflow** lehetőséget. A sikeres futás **Artifacts** részében találod az új csomagot. A fenti SHA-256 csak a második futásból kicsomagolt EXE-re vonatkozik.

![Kék keretes SHAKE és a hal jelölője a REEL sávban](docs/reel.svg)

*Sematikus példa. A 86% még folyamatban lévő fogás. A REEL melletti kérdőjel azt jelenti, hogy a haladás nem mérhető.*

### Melyik módot válasszam?

| Cél | Gomb | Mit csinál? |
| --- | --- | --- |
| Felismerés ellenőrzése | Kalibráció | Kijelzi, mit lát, játékparancs nélkül. |
| Tanulás kézi játékból | F6 | Megfigyeli a sávot és a bal egérgomb állapotát. |
| Jóváhagyott terv futtatása | F7 | Elindítja az előnézetben elfogadott lépéseket. |
| Horgászat | F8 | A beállított engedélyek szerint indul. |
| Azonnali leállítás | **F9** | Megszakítja a visszaszámlálást is. |

### Hasznos beállítások

- **SHAKE** · A Robloxban kapcsold be a **UI Navigation Toggle** beállítást. Enterhez a program a kék kijelölést keresi. SHAKE nélkül közvetlenül a REEL következhet.
- **Háttérben futás** · A kezelőfelület elrejthető. Vezérlés közben a Roblox maradjon előtérben. Ha a követés megáll, ellenőrizd a fókuszt és a Naplót.
- **Fogás javítása** · Az aktív fogáslistában jelöld ki a sort. **F10** veszteséget, **F11** sikert rögzít. A javítás visszavonható.

### Adatkezelés

Frissítés előtt zárd be a programot, és másold le a `%LOCALAPPDATA%\FischAI` mappát. A taktikakereső elküldi a megjelenített kérdést az internetre. Az Ollama külön választható helyi szolgáltatás. A Windows-build és az önellenőrzés sikerült, élő játékban a működés még nincs igazolva.

[Útmutató](UTMUTATO.md) · [Ellenőrzési jegyzőkönyv](ELLENORZES.md) · [Összeállítás](BUILD.md)

## English

Fisch AI tracks the SHAKE button and REEL bar in the Roblox window. It can observe how you keep the fish inside the bar and learn from manual play using separate rod profiles. The app interface is in Hungarian.

### Get started

1. Sign in with a GitHub account that has access to this private repository. Extract the **Windows x64** download and run `FischAI_Setup_v1.2.0.exe`. Python is included. The installer is unsigned.
2. Select the Roblox window in **Beállítások**. Leave mouse and keyboard automation off for your first test.
3. Choose **Kalibráció** on the data page. Switch to Roblox within five seconds, fish manually, then press **F9** and check **Napló** for detection results.

Downloads expire after seven days. Use [Windows builds](https://github.com/Climatic285/Fisch-AI/actions/workflows/windows.yml) → **Run workflow** and download the new package under **Artifacts** after a successful run. The SHA-256 above applies only to the extracted EXE from build #2.

![Selected SHAKE button and fish marker inside the REEL bar](docs/reel.svg)

*Illustration. At 86% the catch is still in progress. A question mark beside REEL means progress could not be measured.*

### Which mode should I use?

| Goal | Key | What happens |
| --- | --- | --- |
| Check detection | Kalibráció | Displays detections without sending game input. |
| Learn from manual play | F6 | Observes the bar and left mouse button. |
| Run a plan | F7 | Executes the steps approved in the preview. |
| Fish | F8 | Uses the permissions selected in settings. |
| Stop | **F9** | Also cancels a pending start. |

### Useful settings

- **SHAKE** · Enable **UI Navigation Toggle** in Roblox. The app looks for the blue outline before pressing Enter. Some catches go straight to REEL.
- **Background mode** · You can hide the app. Keep Roblox in the foreground during control. Check focus and the log if tracking stops.
- **Corrections** · Select a row in the focused catch list. Press **F10** for a loss or **F11** for a catch. You can undo the correction.

### Privacy

Close the app and back up `%LOCALAPPDATA%\FischAI` before updating. Online tactics search sends the displayed query to the web. Ollama is an optional local service. The Windows build and startup check passed. Live gameplay remains unverified.

## Русский

Fisch AI отслеживает кнопку SHAKE и шкалу REEL в окне Roblox. Программа может учиться на ваших действиях во время ручной рыбалки. Для каждой удочки можно создать отдельный профиль. Интерфейс программы на венгерском языке.

### Первый запуск

1. Войдите в GitHub с аккаунтом, у которого есть доступ к этому закрытому репозиторию. Скачайте архив **Windows x64**, распакуйте его и запустите `FischAI_Setup_v1.2.0.exe`. Python уже входит в комплект. Установщик без цифровой подписи.
2. В разделе **Beállítások** выберите окно Roblox. Для первой проверки оставьте автоматическое управление мышью и клавиатурой выключенным.
3. На странице управления данными нажмите **Kalibráció**. За пять секунд переключитесь в Roblox. Ловите рыбу вручную, затем нажмите **F9** и проверьте журнал **Napló**.

Ссылка действует семь дней. Если срок истёк, откройте [Windows builds](https://github.com/Climatic285/Fisch-AI/actions/workflows/windows.yml), нажмите **Run workflow** и скачайте новый архив в разделе **Artifacts** после успешной сборки. Указанная выше сумма SHA-256 относится только к распакованному EXE из сборки № 2.

![Выделенная кнопка SHAKE и указатель рыбы на шкале REEL](docs/reel.svg)

*Схема. При 86% ловля ещё продолжается. Вопросительный знак рядом с REEL означает, что измерить прогресс не удалось.*

### Какой режим выбрать?

| Задача | Клавиша | Действие |
| --- | --- | --- |
| Проверка распознавания | Kalibráció | Показывает результат без управления игрой. |
| Обучение на ручной игре | F6 | Отслеживает шкалу и состояние левой кнопки мыши. |
| Выполнение плана | F7 | Выполняет одобренные при просмотре шаги. |
| Рыбалка | F8 | Учитывает разрешения в настройках. |
| Остановка | **F9** | Отменяет и отложенный запуск. |

### Полезные настройки

- **SHAKE** · Включите **UI Navigation Toggle** в Roblox. Перед нажатием Enter программа ищет голубую рамку. Иногда сразу появляется шкала REEL.
- **Фоновый режим** · Программу можно свернуть. Во время управления окно Roblox должно оставаться активным. Если отслеживание остановилось, проверьте активное окно и журнал.
- **Исправления** · Выберите строку в активном списке уловов. **F10** отмечает потерю рыбы, **F11** — успешный улов. Исправление можно отменить.

### Конфиденциальность

Перед обновлением закройте программу и сделайте копию папки `%LOCALAPPDATA%\FischAI`. Поиск тактик отправляет показанный запрос в интернет. Ollama — дополнительный локальный сервис. Сборка для Windows и проверка запуска прошли успешно. Работа в самой игре пока не проверена.
