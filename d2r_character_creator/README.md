# Полная документация проекта D2R Character Creator

## Общая информация
Проект представляет собой приложение для автоматизации создания персонажа в игре **Diablo 2 Resurrected (D2R)**. Использует библиотеку [`pyautogui`](https://pyautogui.readthedocs.io/) для симуляции кликов мыши и ввода текста по заранее заданным координатам элементов интерфейса игры. 

Приложение работает в полноэкранном режиме игры, активирует окно D2R по названию и выполняет последовательность действий для создания персонажа с заданными параметрами (класс, режимы Hardcore/Classic/Online, имя).

**Ключевые особенности:**
- Визуальный редактор координат на скриншотах UI игры.
- Горячая клавиша (по умолчанию F3) для запуска создания персонажа.
- Сворачивание в системный трей.
- Тестовый режим (логирование без действий).
- Сохранение настроек в `%APPDATA%/D2R Character Creator/config.json`.

**Зависимости** (из [`requirements.txt`](d2r_character_creator/requirements.txt)):
- `pillow` — работа с изображениями.
- `pystray` — иконка в трее.
- `pyautogui` — автоматизация UI.
- `keyboard`, `pynput` — захват горячих клавиш.
- `pygetwindow` — работа с окнами.

## Архитектура приложения

### Основные компоненты
```
graph TB
    subgraph Entry["Точка входа"]
        Main[main.py]
    end
    subgraph Core["Ядро (src/core/)"]
        CM[ConfigManager<br/>load/save config.json]
        AE[ActionEngine<br/>create_character() — последовательность кликов]
        HL[HotkeyListener<br/>listen hotkey → callback]
        CR[coordinate_recorder.py<br/>(пустой)]
    end
    subgraph GUI["Интерфейс (src/gui/)"]
        MW[MainWindow (Tkinter)<br/>настройки, init HL/VCE/Tray]
        TI[TrayIcon<br/>system tray icon]
        VCE[VisualCoordinateEditor<br/>marking coords на screenshots]
    end
    subgraph Data["Данные"]
        Default[default_config.json]
        UserConfig[config.json в AppData]
    end
    Main --> CM
    Main --> AE
    Main --> MW
    MW --> HL
    HL -.->|F3| AE
    MW --> VCE
    VCE <--> CM
    AE <--> CM
    MW --> TI
    CM <--> Default
    CM <--> UserConfig
```

### Поток выполнения
```
sequenceDiagram
    participant U as User
    participant MW as MainWindow
    participant HL as HotkeyListener
    participant AE as ActionEngine
    participant D2R as Diablo 2 Resurrected
    participant C as ConfigManager
    U->>+MW: Запуск main.py
    MW->>+C: load_config()
    MW->>+HL: start_listening(callback=AE.create_character)
    MW->>+: GUI настройки + VCE для coords
    U->>+HL: Нажатие горячей клавиши (F3)
    HL->>+AE: create_character()
    AE->>+C: _get_config() — coords, params
    AE->>+D2R: pyautogui клики/ввод
    Note over AE,D2R: 1. activate window<br/>2. Online/Offline Tab<br/>3. Create Button<br/>4. sleep(delay)<br/>5. Class click<br/>6. Checkboxes<br/>7. write(name)<br/>8. Final Create
    AE-->>-HL: done
    HL-->>-U
```

**Логика работы:**
1. **Настройка:** Пользователь редактирует параметры (имена, класс, чекбоксы, hotkey, test_mode, delay экрана создания) в GUI.
2. **Координаты:** В VisualCoordinateEditor загружает скриншоты двух экранов (`main_menu`, `character_creation`), кликает для marking элементов UI → сохраняет экранные координаты в `ui_coordinates.{screen}.{element}: [(x,y)]`.
3. **Автоматизация:** Hotkey → HL → AE: активирует окно "Diablo II", кликает по координатам из config (первый элемент списка), генерирует имя `prefix + random(name_list)[:15]`, вводит `pyautogui.write()`.
4. **Test mode:** Логирует действия без `click/move/write`.

## Детальное описание модулей и функций

### `main.py` (33 строки)
```python
def [`main()`](d2r_character_creator/main.py:12):
```
- Точка входа: `ConfigManager()` → `ActionEngine(cm)` → `MainWindow(cm, ae)` → `mainloop()`.
- `sys.exit(0)` после loop.

**gui.py**: Пустой файл.

### `src/core/config_manager.py` (67 строк)
```python
class [`ConfigManager`](d2r_character_creator/src/core/config_manager.py:9):
```
- [`__init__()`](d2r_character_creator/src/core/config_manager.py:10): `%APPDATA%/D2R Character Creator/config.json`, создаёт dir.
- [`load_config()`](d2r_character_creator/src/core/config_manager.py:32): load user json или default `src/data/default_config.json`.
- [`save_config(config)`](d2r_character_creator/src/core/config_manager.py:56): dump в user json (indent=4, utf-8).

### `src/core/action_engine.py` (447 строк)
```python
class [`ActionEngine`](d2r_character_creator/src/core/action_engine.py:12)(config_manager):
```
**Публичные:**
- [`create_character()`](d2r_character_creator/src/core/action_engine.py:32): Основной метод. Последовательность private методов. Логгер INFO/ERROR. Возврат bool успеха.
  
**Private (все с test_mode log-only, coords из `ui_coordinates.{screen}.{element}[0]`):**
- [`_get_config()`](d2r_character_creator/src/core/action_engine.py:23): `cm.load_config()`.
- [`_activate_game_window()`](d2r_character_creator/src/core/action_engine.py:95): `pygetwindow.getWindowsWithTitle("Diablo II")[0].activate()`.
- [`_select_game_mode()`](d2r_character_creator/src/core/action_engine.py:126): click `main_menu.Online/Offline Tab` по `is_online`.
- [`_click_create_button()`](d2r_character_creator/src/core/action_engine.py:171): click `main_menu.Create Button`.
- [`_select_character_class()`](d2r_character_creator/src/core/action_engine.py:214): click `character_creation.{class}`.
- [`_set_checkboxes()`](d2r_character_creator/src/core/action_engine.py:258): `_click_checkbox("Hardcore/Classic Checkbox")` если enabled.
- [`_click_checkbox(name)`](d2r_character_creator/src/core/action_engine.py:292): click `character_creation.{name}`.
- [`_enter_character_name()`](d2r_character_creator/src/core/action_engine.py:334): `_generate_character_name()` → `pyautogui.write(name)`.
- [`_generate_character_name()`](d2r_character_creator/src/core/action_engine.py:369): `prefix + random.choice(name_list)[:15]` или "D2R_Hero".
- [`_click_final_create_button()`](d2r_character_creator/src/core/action_engine.py:404): click `character_creation.Final Create Button`, sleep 1.5s.

**coordinate_recorder.py**: Пустой.

### `src/core/hotkey_listener.py` (132 строки)
```python
class [`HotkeyListener`](d2r_character_creator/src/core/hotkey_listener.py:7)(config_manager, callback):
```
- [`__init__()`](d2r_character_creator/src/core/hotkey_listener.py:8): hotkey="F3", debounce 5s, thread.
- [`start_listening()`](d2r_character_creator/src/core/hotkey_listener.py:29): thread `_listen_hotkey`: `keyboard.add_hotkey(hotkey, _on_hotkey_pressed)`.
- [`stop_listening()`](d2r_character_creator/src/core/hotkey_listener.py:46): `remove_hotkey`, join thread.
- [`set_hotkey(new)`](d2r_character_creator/src/core/hotkey_listener.py:67): stop/start.
- [`_on_hotkey_pressed()`](d2r_character_creator/src/core/hotkey_listener.py:113): if >5s → callback().

### `src/gui/main_window.py` (434 строки)
```python
class [`MainWindow`](d2r_character_creator/src/gui/main_window.py:18)(tk.Tk)(config_manager, action_engine):
```
**UI секции (LabelFrame):**
- **Основные настройки:** Entry prefix, Text+scroll names (filter alpha/EN), Entry hotkey, Chk test_mode, Entry delay.
- **Настройки персонажа:** Combobox class (Amazon..), Chk hardcore/classic, Radio online/offline.
- **Координаты:** Btn "Открыть визуальный редактор координат" → [`open_visual_coordinate_editor()`](d2r_character_creator/src/gui/main_window.py:275).
- **Управление:** Btn save/minimize/exit.

**Методы:**
- [`init_hotkey_listener()`](d2r_character_creator/src/gui/main_window.py:56): HL(callback=ae.create_character), validate hotkey.
- [`save_settings()`](d2r_character_creator/src/gui/main_window.py:342): collect vars/text, validate hotkey, save_config, hl.set_hotkey.
- [`remove_name()`](d2r_character_creator/src/gui/main_window.py:328): delete selected line in text names.
- [`minimize_to_tray()`](d2r_character_creator/src/gui/main_window.py:400): withdraw → thread TrayIcon.
- `on_closing()`: stop HL/tray, destroy.

### `src/gui/tray_icon.py` (68 строк)
```python
class [`TrayIcon`](d2r_character_creator/src/gui/tray_icon.py:10):
```
- [`create_image()`](d2r_character_creator/src/gui/tray_icon.py:15): PIL 64x64 white+blue rect.
- [`create_tray_icon(show_cb, exit_cb)`](d2r_character_creator/src/gui/tray_icon.py:36): pystray.Icon(menu: "Открыть"/"Статус"/"Выход").

### `src/gui/visual_coordinate_editor.py` (715 строк)
```python
class [`VisualCoordinateEditor`](d2r_character_creator/src/gui/visual_coordinate_editor.py:13)(tk.Toplevel)(config_manager):
```
**Сложный визуальный редактор координат.**
- Notebook tabs: main_menu / character_creation.
- Load screenshots → Entry path, Canvas scaled display (center, max scale<=1).
- Sidebar: Combobox element (Online Tab, Create Button, classes, checkboxes, Name Field, Final Create Button), btn add/delete point, Listbox points, btn delete/clear/save.

**Режимы:**
- Marking: crosshair click → calc screen coord (img_size / screen_size * click_pos), draw red cross, add to list/ui_coordinates.
- Delete: target click → remove point if match element.

**Ключевые:**
- [`load_image(key)`](d2r_character_creator/src/gui/visual_coordinate_editor.py:194): filedialog → PIL → display, save path in screenshot_paths.
- [`display_image(key)`](d2r_character_creator/src/gui/visual_coordinate_editor.py:241): resize LANCZOS, PhotoImage, draw_existing_points.
- [`on_canvas_click(event, key)`](d2r_character_creator/src/gui/visual_coordinate_editor.py:306): calc original → screen coord, add/remove point.
- [`save_coordinates()`](d2r_character_creator/src/gui/visual_coordinate_editor.py:659): config["ui_coordinates"] = self.coordinates, save_config.

Поддержка redraw при resize, load saved paths/images.

### `src/utils/helpers.py`: Пустой.

## default_config.json
```json
{
  "hotkey": "F3",
  "name_prefix": "D2R_",
  "name_list": ["Hero", "Warrior", "Mage"],
  "character_class": "Amazon",
  "is_hardcore": false,
  "is_classic": false,
  "is_online": true,
  "test_mode": false,
  "character_creation_screen_delay": 3.0,
  "ui_coordinates": {},
  "screenshot_paths": {}
}
```

## Установка и запуск
1. `pip install -r requirements.txt`
2. Запуск: `python main.py`
3. Настройка coords в GUI → VCE (сделать скриншоты UI D2R).
4. Test mode для проверки логов.
5. В игре: F3 на экране выбора персонажа.

## Возможные улучшения
- Заполнить пустые файлы (coordinate_recorder для auto-detect?).
- Более robust window detection.
- Random delays/mouse moves для anti-bot.
- Multi-monitor support.
- Validation unique names.

Документация полная на основе анализа кода (2025-11-25).