# ASS Host Panel (experimental, target: game 162)

Неофициальный мод для Windows x64 / Unity IL2CPP / BepInEx 6.
**Совместимость с 162 и C#-сборка пока не проверены:** в репозитории нет игры,
её interop DLL и .NET SDK. Это исходники, не готовый проверенный бинарник.
Никаких обходов прав клиента, античита или сетевых проверок нет.

## Возможности

F8 открывает панель только при активных Mirror-сервере и локальном клиенте.
Поиск по зарегистрированным prefab с компонентом `Interactable`, спавн одного
предмета перед локальным игроком через `NetworkServer.Spawn`, задержка 0,5 секунды.
Права хоста проверяются повторно непосредственно перед спавном. Esc/F8 закрывает
панель и восстанавливает курсор. Некоторые предметы требуют дополнительной игровой
инициализации: проверяйте в отдельном приватном лобби. Не все prefab — предметы;
список намеренно ограничен interactable-компонентами. Движение игрока панель не блокирует.

## Получение EXE

GitHub Actions → **Build Windows installer** → Run workflow → артефакт
`ASSHostPanelSetup-windows-x64`. Workflow нужно запустить в GitHub после push.
Или на Windows с Python 3.12:

```powershell
python -m pip install pyinstaller==6.11.1
python -m PyInstaller --onefile --windowed --name ASSHostPanelSetup installer/app.py
```

Результат: `dist/ASSHostPanelSetup.exe`. Python пользователю EXE не требуется.
Неподписанный EXE может вызывать SmartScreen; не отключайте защиту системы.

Установщик ищет игру по Steam registry и libraryfolders.vdf; при нескольких копиях
выберите папку вручную. Перед установкой закройте игру. Шаг 1 скачивает официальный
BepInEx 6 IL2CPP Windows x64 из GitHub Releases (если подходящий архив доступен с
SHA-256). Затем нужно **один раз запустить и закрыть игру**, чтобы получить interop.
Шаг 2 скачивает опубликованный мод. Интернет необходим. Установщик не запрашивает
права администратора, не заменяет существующие файлы и проверяет SHA-256 от GitHub.
Если игра в защищённой папке, настройте права на её папку самостоятельно.

## Сборка и публикация самого мода (автору)

Нужны Windows, .NET SDK 6+ и локальная копия целевой версии игры с уже созданным
`BepInEx/interop`. Игровые DLL не распространяются в этом репозитории.

```powershell
dotnet build mod/HostPanel.csproj -c Release /p:GamePath="D:\SteamLibrary\steamapps\common\Airport Security Sucks!"
New-Item -ItemType Directory -Force package/BepInEx/plugins/ASSHostPanel
Copy-Item mod/bin/Release/net6.0/HostPanel.dll package/BepInEx/plugins/ASSHostPanel/
Compress-Archive -Path package/BepInEx -DestinationPath HostPanel.zip
```

Сначала проверьте сборку и работу на 162. Создайте GitHub Release в
`itttib21-lab/ASS`, приложите `HostPanel.zip` (внутри только
`BepInEx/plugins/ASSHostPanel/HostPanel.dll`). До публикации этого архива кнопка
скачивания мода выдаёт понятную ошибку — готового мода на сервере ещё нет.
Для другого репозитория измените `RELEASE_API` в `installer/core.py`.

## Проверка

```sh
python -m unittest discover -s tests -v
```

Ручная приёмка: F8 не открывается в меню/у клиента; открывается у хоста; один клик
создаёт один сетевой предмет, видимый второму игроку; уход из сессии закрывает панель;
Esc возвращает курсор. Логи: `BepInEx/LogOutput.log`.

Удаление мода: удалить `BepInEx/plugins/ASSHostPanel`. Существующий BepInEx и другие
моды установщик не удаляет. Отдельного автоматического отката при ошибке диска нет.
