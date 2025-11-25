import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
import threading
import keyboard

# Добавляем путь к корню проекта, чтобы можно было импортировать модули
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

from src.core.config_manager import ConfigManager
from src.core.hotkey_listener import HotkeyListener
from src.core.action_engine import ActionEngine
from src.gui.tray_icon import TrayIcon
from src.gui.visual_coordinate_editor import VisualCoordinateEditor


class MainWindow(tk.Tk):
    def __init__(self, config_manager: ConfigManager, action_engine: ActionEngine):
        """
        Инициализирует главное окно приложения.
        
        Args:
            config_manager (ConfigManager): Экземпляр менеджера конфигурации.
            action_engine (ActionEngine): Экземпляр движка действий.
        """
        super().__init__()
        
        self.config_manager = config_manager
        self.action_engine = action_engine
        self.tray_icon = None
        self.tray_thread = None
        self.hotkey_listener = None  # Будет инициализирован позже
        
        
        # Загружаем конфигурацию
        self.config = self.config_manager.load_config()
        
        # Настройка основного окна
        self.title("D2R Character Creator")
        # Увеличим размер окна, так как добавятся новые элементы
        self.geometry("450x650")
        self.resizable(True, True)
        self.minsize(450, 650)
        # Иконку установим позже, если потребуется
        
        # Обработчик закрытия окна (нажатие на крестик)
        self.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)
        
        # Создание виджетов
        self.create_widgets()
        
        # Инициализируем HotkeyListener
        self.init_hotkey_listener()
        
    def init_hotkey_listener(self):
        """Инициализирует и запускает HotkeyListener."""
        def hotkey_callback():
            print("Hotkey pressed! Starting character creation...")
            # Вызываем метод создания персонажа из движка действий
            self.action_engine.create_character()
            
        self.hotkey_listener = HotkeyListener(self.config_manager, hotkey_callback)
        # Проверяем, что горячая клавиша корректна, перед запуском слушателя
        hotkey = self.config.get("hotkey", "F3")
        try:
            # Пробуем зарегистрировать горячую клавишу напрямую, чтобы проверить на конфликты
            import keyboard
            keyboard.add_hotkey(hotkey, lambda: None)
            # Если дошли до этой точки, значит регистрация успешна
            # Отменяем регистрацию
            try:
                keyboard.remove_hotkey(hotkey)
            except:
                pass
                
            # Запускаем слушатель горячих клавиш
            self.hotkey_listener.start_listening()
        except Exception as e:
            print(f"Ошибка при инициализации слушателя горячих клавиш: {e}")
            messagebox.showerror("Ошибка", f"Не удалось зарегистрировать горячую клавишу '{hotkey}': {e}\nБудет использована клавиша F3 по умолчанию.")
            # Используем клавишу F3 по умолчанию
            self.config["hotkey"] = "F3"
            self.entry_hotkey.delete(0, "end")
            self.entry_hotkey.insert(0, "F3")
            # Обновляем слушатель
            self.hotkey_listener.hotkey = "F3"
            self.hotkey_listener.start_listening()
        
    def on_closing(self):
        """Обработчик закрытия окна."""
        # Останавливаем HotkeyListener
        if self.hotkey_listener:
            self.hotkey_listener.stop_listening()
            
        # Останавливаем иконку в трее, если она есть
        if self.tray_icon and self.tray_icon.icon:
            self.tray_icon.icon.stop()
            
        # Уничтожаем окно
        self.destroy()
        
    def create_widgets(self):
        """Создает виджеты для главного окна."""
        # Создаем основной фрейм для размещения всех элементов
        self.main_frame = tk.Frame(self)
        self.main_frame.pack(fill="both", expand=True)
        
        # Создаем Canvas со скроллбаром
        
        # Создаем фрейм для размещения элементов
        self.content_frame = tk.Frame(self.main_frame, bg="white")
        self.content_frame.pack(fill="both", expand=True)
        
        # Теперь добавляем виджеты в content_frame
        
        # === Секция "Основные настройки" ===
        self.create_main_settings_section(self.content_frame)
        
        # === Секция "Настройки персонажа" ===
        self.create_character_settings_section(self.content_frame)
        
        # === Секция "Координаты элементов" ===
        self.create_coordinates_section(self.content_frame)
        
        # === Секция "Управление" ===
        self.create_control_section(self.content_frame)
        
        self.update_idletasks()
        
        
    def create_main_settings_section(self, parent):
        """Создает секцию 'Основные настройки'."""
        frame_main = tk.LabelFrame(parent, text="Основные настройки", padx=10, pady=10)
        frame_main.pack(fill="x", pady=0)
        
        # Префикс имени
        tk.Label(frame_main, text="Префикс имени:").grid(row=0, column=0, sticky="w", pady=2)
        self.entry_name_prefix = tk.Entry(frame_main, width=30)
        self.entry_name_prefix.grid(row=0, column=1, pady=2, padx=(10, 0))
        self.entry_name_prefix.insert(0, self.config.get("name_prefix", "D2R_"))
        
        # Имена для подстановки
        tk.Label(frame_main, text="Имена для подстановки:").grid(row=1, column=0, sticky="nw", pady=2)
        
        # Фрейм для Text и Scrollbar
        frame_text = tk.Frame(frame_main)
        frame_text.grid(row=1, column=1, pady=2, padx=(10, 0), sticky="ew")
        frame_main.columnconfigure(1, weight=1)
        
        self.text_name_list = tk.Text(frame_text, height=5, width=30)
        scrollbar_text = tk.Scrollbar(frame_text, orient="vertical", command=self.text_name_list.yview)
        self.text_name_list.configure(yscrollcommand=scrollbar_text.set)
        
        # Функция для проверки допустимости символа
        def validate_char(char):
            # Разрешаем только английские буквы, пробелы и символы новой строки
            return char.isalpha() and ord(char) < 128 or char in [' ', '\n']
        
        # Функция для фильтрации содержимого текстового поля
        def filter_content():
            # Получаем содержимое текстового поля
            content = self.text_name_list.get("1.0", "end-1c")
            # Фильтруем содержимое, оставляя только английские буквы, пробелы и символы новой строки
            filtered_content = ''.join(char for char in content if validate_char(char))
            # Если содержимое изменилось, обновляем текстовое поле
            if content != filtered_content:
                # Сохраняем позицию курсора
                cursor_pos = self.text_name_list.index(tk.INSERT)
                # Обновляем содержимое
                self.text_name_list.delete("1.0", "end")
                self.text_name_list.insert("1.0", filtered_content)
                # Восстанавливаем позицию курсора (примерно)
                try:
                    self.text_name_list.mark_set(tk.INSERT, cursor_pos)
                except:
                    pass
        
        # Функция для обработки вставки текста
        def on_paste(event=None):
            # Небольшая задержка для того, чтобы вставка успела произойти
            self.after(10, filter_content)
        
        # Функция для обработки нажатия клавиш
        def on_key_release(event=None):
            # Фильтруем содержимое при каждом нажатии клавиши
            filter_content()
        
        # Привязываем функции к событиям
        self.text_name_list.bind("<<Paste>>", on_paste)
        self.text_name_list.bind("<KeyRelease>", on_key_release)
        
        # Также фильтруем содержимое при фокусировке
        self.text_name_list.bind("<FocusOut>", lambda event: filter_content())
        
        # Заполняем Text именами из конфига
        name_list = self.config.get("name_list", [])
        self.text_name_list.insert("1.0", "\n".join(name_list))
        
        self.text_name_list.pack(side="left", fill="both", expand=True)
        scrollbar_text.pack(side="right", fill="y")
        
        # Фрейм для кнопки "Удалить"
        frame_buttons = tk.Frame(frame_main)
        frame_buttons.grid(row=2, column=1, pady=5, padx=(10, 0), sticky="w")
        
        # Кнопка "Удалить"
        btn_remove_name = tk.Button(frame_buttons, text="Удалить", command=self.remove_name)
        btn_remove_name.pack(side="left", padx=(5, 0))
        
        # Текущая горячая клавиша
        tk.Label(frame_main, text="Горячая клавиша:").grid(row=3, column=0, sticky="w", pady=2)
        self.entry_hotkey = tk.Entry(frame_main, width=20)
        self.entry_hotkey.grid(row=3, column=1, sticky="w", pady=2, padx=(10, 0))
        self.entry_hotkey.insert(0, self.config.get("hotkey", "F3"))
        
        # Убираем кнопку "Назначить...", так как поле теперь редактируемое
        
        # Тестовый режим
        self.var_test_mode = tk.BooleanVar(value=self.config.get("test_mode", False))
        chk_test_mode = tk.Checkbutton(frame_main, text="Тестовый режим", variable=self.var_test_mode)
        chk_test_mode.grid(row=5, column=0, sticky="w", pady=2)
        
        # Задержка загрузки экрана создания персонажа
        tk.Label(frame_main, text="Задержка экрана создания (сек):").grid(row=6, column=0, sticky="w", pady=(10,2))
        self.entry_cc_delay = tk.Entry(frame_main, width=10)
        self.entry_cc_delay.grid(row=6, column=1, sticky="w", pady=(10,2), padx=(10, 0))
        self.entry_cc_delay.insert(0, str(self.config.get("character_creation_screen_delay", 3.0)))
        
    def create_character_settings_section(self, parent):
        """Создает секцию 'Настройки персонажа'."""
        frame_char = tk.LabelFrame(parent, text="Настройки персонажа", padx=10, pady=10)
        frame_char.pack(fill="x", pady=0)
        
        # Класс персонажа
        tk.Label(frame_char, text="Класс персонажа:").grid(row=0, column=0, sticky="w", pady=2)
        self.character_classes = ["Amazon", "Sorceress", "Necromancer", "Paladin", "Barbarian", "Druid", "Assassin"]
        self.combo_character_class = ttk.Combobox(frame_char, values=self.character_classes, state="readonly", width=27)
        self.combo_character_class.grid(row=0, column=1, pady=2, padx=(10, 0))
        self.combo_character_class.set(self.config.get("character_class", "Amazon"))
        
        # Hardcore режим
        self.var_is_hardcore = tk.BooleanVar(value=self.config.get("is_hardcore", False))
        chk_hardcore = tk.Checkbutton(frame_char, text="Hardcore режим", variable=self.var_is_hardcore)
        chk_hardcore.grid(row=1, column=0, sticky="w", pady=2)
        
        # Classic режим
        self.var_is_classic = tk.BooleanVar(value=self.config.get("is_classic", False))
        chk_classic = tk.Checkbutton(frame_char, text="Classic режим", variable=self.var_is_classic)
        chk_classic.grid(row=1, column=1, sticky="w", pady=2, padx=(10, 0))
        
        # Online / Offline
        tk.Label(frame_char, text="Режим игры:").grid(row=2, column=0, sticky="w", pady=2)
        self.var_is_online = tk.BooleanVar(value=self.config.get("is_online", True))
        radio_online = tk.Radiobutton(frame_char, text="Online", variable=self.var_is_online, value=True)
        radio_offline = tk.Radiobutton(frame_char, text="Offline", variable=self.var_is_online, value=False)
        radio_online.grid(row=2, column=1, sticky="w", pady=2, padx=(10, 0))
        radio_offline.grid(row=3, column=1, sticky="w", pady=2, padx=(10, 0))
        
        frame_char.columnconfigure(1, weight=1)
        
    def create_coordinates_section(self, parent):
        """Создает секцию 'Координаты элементов'."""
        frame_coords = tk.LabelFrame(parent, text="Координаты элементов", padx=10, pady=10)
        frame_coords.pack(fill="x", pady=0)
        
        # Кнопка для открытия визуального редактора координат
        btn_open_editor = tk.Button(
            frame_coords,
            text="Открыть визуальный редактор координат...",
            command=self.open_visual_coordinate_editor
        )
        btn_open_editor.pack(fill="x", pady=10)
        
    def open_visual_coordinate_editor(self):
        """Открывает визуальный редактор координат."""
        # Создаем экземпляр редактора
        editor = VisualCoordinateEditor(self, self.config_manager)
        
        # Делаем окно модальным (блокируем главное окно до закрытия редактора)
        editor.transient(self)
        editor.grab_set()
        
        # Ждем закрытия редактора
        self.wait_window(editor)
        
        # После закрытия редактора перезагружаем конфигурацию,
        # чтобы получить обновленные координаты
        self.config = self.config_manager.load_config()
        
    def create_control_section(self, parent):
        """Создает секцию 'Управление'."""
        frame_control = tk.LabelFrame(parent, text="Управление", padx=10, pady=10)
        frame_control.pack(fill="both", expand=True)
        
        # Создаем фрейм для кнопок
        frame_buttons = tk.Frame(frame_control)
        frame_buttons.pack(fill="x")
        
        frame_buttons.columnconfigure(0, weight=1)
        frame_buttons.columnconfigure(1, weight=1)
        frame_buttons.columnconfigure(2, weight=1)
        
        # Кнопка "Сохранить настройки"
        btn_save = tk.Button(
            frame_buttons,
            text="Сохранить настройки",
            command=self.save_settings
        )
        btn_save.grid(row=0, column=0, sticky="ew", padx=5)
        
        # Кнопка "Свернуть в трей"
        btn_minimize = tk.Button(
            frame_buttons,
            text="Свернуть в трей",
            command=self.minimize_to_tray
        )
        btn_minimize.grid(row=0, column=1, sticky="ew", padx=5)
        
        # Кнопка "Выход"
        btn_exit = tk.Button(
            frame_buttons,
            text="Выход",
            command=self.exit_app
        )
        btn_exit.grid(row=0, column=2, sticky="ew", padx=5)
        
    def remove_name(self):
        """Удаляет выделенное имя из списка."""
        try:
            # Получаем индекс выделенной строки
            index = self.text_name_list.index("sel.first")
            line_num = int(index.split('.')[0])
            
            # Удаляем строку
            self.text_name_list.delete(f"{line_num}.0", f"{line_num + 1}.0")
        except tk.TclError:
            # Если ничего не выделено, ничего не делаем
            pass
            
        
    def save_settings(self):
        """Логика для сохранения настроек."""
        # Собираем данные с виджетов
        config = {}
        
        # Основные настройки
        config["name_prefix"] = self.entry_name_prefix.get()
        hotkey = self.entry_hotkey.get()
        
        # Проверяем корректность горячей клавиши перед сохранением
        try:
            # Пробуем зарегистрировать горячую клавишу напрямую, чтобы проверить на конфликты
            import keyboard
            keyboard.add_hotkey(hotkey, lambda: None)
            # Если дошли до этой точки, значит регистрация успешна
            # Отменяем регистрацию
            try:
                keyboard.remove_hotkey(hotkey)
            except:
                pass
                
            # Если проверка прошла успешно, сохраняем горячую клавишу
            config["hotkey"] = hotkey
            
        except Exception as e:
            # Если возникла ошибка при проверке, показываем сообщение об ошибке
            messagebox.showerror("Ошибка", f"Не удалось зарегистрировать горячую клавишу '{hotkey}': {e}\nНастройки не будут сохранены.")
            return
            
        # Получаем список имен из Text
        name_list_text = self.text_name_list.get("1.0", "end-1c")  # -1c удаляет последний символ новой строки
        config["name_list"] = [name.strip() for name in name_list_text.split("\n") if name.strip()]
        
        # Настройки персонажа
        config["character_class"] = self.combo_character_class.get()
        config["is_hardcore"] = self.var_is_hardcore.get()
        config["is_classic"] = self.var_is_classic.get()
        config["is_online"] = self.var_is_online.get()
        
        # Заглушки для остальных полей (из дефолтного конфига)
        # В будущем они будут заполняться из других секций UI
        config["ui_coordinates"] = self.config.get("ui_coordinates", {})
        config["screenshot_paths"] = self.config.get("screenshot_paths", {})
        config["delays"] = self.config.get("delays", {"base": 0.5, "random": [0.1, 0.3]})
        config["test_mode"] = self.var_test_mode.get()
        config["character_creation_screen_delay"] = float(self.entry_cc_delay.get() or 3.0)
        
        # Сохраняем конфигурацию
        self.config_manager.save_config(config)
        print("Настройки сохранены в файл конфигурации.")
        
        # Обновляем внутреннюю конфигурацию
        self.config = config
        
        # Если HotkeyListener уже создан, обновляем горячую клавишу
        if self.hotkey_listener:
            self.hotkey_listener.set_hotkey(hotkey)
        
    def minimize_to_tray(self):
        """Логика для сворачивания окна в трей."""
        # Скрываем главное окно
        self.withdraw()
        print("Окно свернуто в трей.")
        
        # Создаем иконку в трее в отдельном потоке
        if self.tray_icon is None:
            self.tray_icon = TrayIcon()
            icon = self.tray_icon.create_tray_icon(self.show_window, self.exit_app)
            
            # Функция для запуска иконки в трее
            def run_tray():
                icon.run()
                
            # Запускаем иконку в отдельном потоке
            self.tray_thread = threading.Thread(target=run_tray, daemon=True)
            self.tray_thread.start()
        
    def show_window(self):
        """Показывает главное окно и останавливает иконку в трее."""
        # Восстанавливаем окно
        self.deiconify()
        self.lift()
        
        # Если иконка в трее существует, останавливаем её
        if self.tray_icon and self.tray_icon.icon:
            self.tray_icon.icon.stop()
            self.tray_icon = None
            self.tray_thread = None
            
    def exit_app(self):
        """Логика для выхода из приложения."""
        print("Выход из приложения.")
        self.on_closing()