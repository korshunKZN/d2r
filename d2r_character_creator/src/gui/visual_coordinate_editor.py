import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
import sys

# Добавляем путь к корню проекта, чтобы можно было импортировать модули
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

from src.core.config_manager import ConfigManager


class VisualCoordinateEditor(tk.Toplevel):
    def __init__(self, parent, config_manager: ConfigManager):
        """
        Инициализирует визуальный редактор координат.
        
        Args:
            parent: Родительское окно.
            config_manager (ConfigManager): Экземпляр менеджера конфигурации.
        """
        super().__init__(parent)
        
        self.parent = parent
        self.config_manager = config_manager
        
        # Загружаем конфигурацию
        self.config = self.config_manager.load_config()
        
        # Словарь для хранения загруженных изображений и их путей
        # Формат: {"main_menu": {"path": "...", "image": PIL.Image, "photo": PhotoImage, "scale": float}}
        self.loaded_images = {
            "main_menu": {"path": "", "image": None, "photo": None, "scale": 1.0},
            "character_creation": {"path": "", "image": None, "photo": None, "scale": 1.0}
        }
        
        # Словарь для хранения координат точек
        # Формат: {"main_menu": {"Online Tab": [(x, y), ...], ...}, "character_creation": {...}}
        self.coordinates = self.config.get("ui_coordinates", {})
        
        # Текущий режим (обычный / разметка / удаление)
        self.marking_mode = False
        self.deleting_mode = False
        self.current_element = None  # Элемент, который сейчас размечается или удаляется
        
        # Настройка окна
        self.title("Визуальный редактор координат")
        self.geometry("1400x900")
        self.resizable(True, True)
        
        # Создание виджетов
        self.create_widgets()
        
        # Заполнение списка точек из конфигурации
        # Отложим заполнение до момента, когда будут созданы все виджеты
        self.after(100, self.populate_points_list)
        # Загружаем сохраненные изображения
        self.after(150, self.load_saved_images)
        
    def create_widgets(self):
        """Создает виджеты для редактора."""
        # === Верхняя часть: Загрузка изображений ===
        self.create_image_loading_section()
        
        # Основной контент с PanedWindow
        self.main_content_frame = ttk.Frame(self)
        self.main_content_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.paned_window = ttk.PanedWindow(self.main_content_frame, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill="both", expand=True)
        
        # === Центральная часть: Область просмотра ===
        self.create_viewing_area()
        self.paned_window.add(self.notebook, weight=4)
        
        # === Боковая панель ===
        self.frame_sidebar = tk.Frame(self.paned_window)
        self.paned_window.add(self.frame_sidebar, weight=1)
        self.create_sidebar_contents(self.frame_sidebar)
        
    def create_image_loading_section(self):
        """Создает секцию для загрузки изображений."""
        frame_loading = tk.LabelFrame(self, text="Загрузка изображений", padx=10, pady=10)
        frame_loading.pack(fill="x", padx=10, pady=5)
        
        # Основное меню игры
        tk.Label(frame_loading, text="Основное меню игры:").grid(row=0, column=0, sticky="w", pady=2)
        self.entry_main_menu = tk.Entry(frame_loading, width=50, state="readonly")
        self.entry_main_menu.grid(row=0, column=1, pady=2, padx=(10, 5))
        btn_load_main = tk.Button(frame_loading, text="Загрузить...", command=lambda: self.load_image("main_menu"))
        btn_load_main.grid(row=0, column=2, pady=2)
        
        # Меню создания персонажа
        tk.Label(frame_loading, text="Меню создания персонажа:").grid(row=1, column=0, sticky="w", pady=2)
        self.entry_character_creation = tk.Entry(frame_loading, width=50, state="readonly")
        self.entry_character_creation.grid(row=1, column=1, pady=2, padx=(10, 5))
        btn_load_char = tk.Button(frame_loading, text="Загрузить...", command=lambda: self.load_image("character_creation"))
        btn_load_char.grid(row=1, column=2, pady=2)
        
        # Кнопка "Загрузить оба"
        btn_load_both = tk.Button(frame_loading, text="Загрузить оба", command=self.load_both_images)
        btn_load_both.grid(row=2, column=1, pady=10)
        
    def create_viewing_area(self):
        """Создает область просмотра изображений."""
        # Создаем Notebook для вкладок
        self.notebook = ttk.Notebook(self)
        
        # Вкладка для основного меню
        self.frame_main_menu = tk.Frame(self.notebook)
        self.notebook.add(self.frame_main_menu, text="Основное меню")
        
        # Вкладка для меню создания персонажа
        self.frame_character_creation = tk.Frame(self.notebook)
        self.notebook.add(self.frame_character_creation, text="Создание персонажа")
        
        # Создаем Canvas для основного меню
        self.create_canvas(self.frame_main_menu, "main_menu")
        
        # Создаем Canvas для меню создания персонажа
        self.create_canvas(self.frame_character_creation, "character_creation")
        
    def create_canvas(self, parent_frame, image_key):
        """
        Создает Canvas для отображения изображения.
        
        Args:
            parent_frame: Родительский фрейм.
            image_key (str): Ключ изображения ("main_menu" или "character_creation").
        """
        # Создаем фрейм для Canvas
        frame_canvas = tk.Frame(parent_frame)
        frame_canvas.pack(fill="both", expand=True)
        
        # Создаем Canvas
        canvas = tk.Canvas(frame_canvas, bg="lightgray")
        canvas.pack(fill="both", expand=True)
        
        # Привязываем обработчики событий
        canvas.bind("<Configure>", lambda e: self.on_canvas_configure(image_key))
        canvas.bind("<Button-1>", lambda e: self.on_canvas_click(e, image_key))
        
        # Сохраняем ссылки на Canvas
        setattr(self, f"canvas_{image_key}", canvas)
        
    def create_sidebar_contents(self, parent):
        """Создает содержимое боковой панели."""
        # Выпадающий список "Элемент для разметки"
        tk.Label(parent, text="Элемент для разметки:").pack(anchor="w", pady=(0, 5))
        self.element_list = [
            "Online Tab", "Offline Tab", "Create Button",
            "Amazon", "Sorceress", "Necromancer", "Paladin", "Barbarian", "Druid", "Assassin",
            "Hardcore Checkbox", "Classic Checkbox",
            "Name Field", "Final Create Button"
        ]
        self.combo_element = ttk.Combobox(parent, values=self.element_list, state="readonly", width=25)
        self.combo_element.pack(pady=(0, 10))
        self.combo_element.set("Online Tab")  # Устанавливаем значение по умолчанию
        
        # Кнопка "Добавить точку"
        self.btn_add_point = tk.Button(parent, text="Добавить точку", command=self.activate_marking_mode)
        self.btn_add_point.pack(fill="x", pady=(0, 5))
        
        # Кнопка "Удалить точку (с изображения)"
        self.btn_delete_point_from_image = tk.Button(parent, text="Удалить точку (с изображения)", command=self.activate_delete_mode)
        self.btn_delete_point_from_image.pack(fill="x", pady=(0, 10))
        
        # Список точек с скроллбаром
        tk.Label(parent, text="Точки:").pack(anchor="w", pady=(0, 5))
        list_frame = tk.Frame(parent)
        list_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        self.listbox_points = tk.Listbox(list_frame, width=30, height=10)
        list_scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=self.listbox_points.yview)
        self.listbox_points.configure(yscrollcommand=list_scrollbar.set)
        
        self.listbox_points.pack(side="left", fill="both", expand=True)
        list_scrollbar.pack(side="right", fill="y")
        
        # Кнопки "Удалить точку" и "Очистить все точки"
        frame_point_buttons = tk.Frame(parent)
        frame_point_buttons.pack(fill="x", pady=(0, 10))
        
        btn_delete_point = tk.Button(frame_point_buttons, text="Удалить точку", command=self.delete_point)
        btn_delete_point.pack(side="left", fill="x", expand=True, padx=(0, 5))
        
        btn_clear_points = tk.Button(frame_point_buttons, text="Очистить все", command=self.clear_all_points)
        btn_clear_points.pack(side="left", fill="x", expand=True, padx=(5, 0))
        
        # Кнопка "Сохранить координаты"
        self.btn_save_coordinates = tk.Button(parent, text="Сохранить координаты", command=self.save_coordinates)
        self.btn_save_coordinates.pack(fill="x", pady=(10, 0))
        
    def load_image(self, image_key):
        """
        Загружает изображение.
        
        Args:
            image_key (str): Ключ изображения ("main_menu" или "character_creation").
        """
        # Открываем диалог выбора файла
        file_path = filedialog.askopenfilename(
            title=f"Выберите изображение для {image_key}",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.bmp *.gif")]
        )
        
        if file_path:
            try:
                # Открываем изображение с помощью PIL
                image = Image.open(file_path)
                
                # Сохраняем путь к файлу
                self.loaded_images[image_key]["path"] = file_path
                
                # Сохраняем изображение
                self.loaded_images[image_key]["image"] = image
                
                # Обновляем Entry
                entry = getattr(self, f"entry_{image_key}")
                entry.config(state="normal")
                entry.delete(0, "end")
                entry.insert(0, file_path)
                entry.config(state="readonly")
                
                # Отображаем изображение на Canvas
                # Сохраняем путь к изображению в конфигурации
                if "screenshot_paths" not in self.config:
                    self.config["screenshot_paths"] = {}
                self.config["screenshot_paths"][image_key] = file_path
                self.config_manager.save_config(self.config)
                self.display_image(image_key)
                
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось загрузить изображение: {e}")
                
    def load_both_images(self):
        """Загружает оба изображения."""
        self.load_image("main_menu")
        self.load_image("character_creation")
        
    def display_image(self, image_key):
        """
        Отображает изображение на Canvas.
        
        Args:
            image_key (str): Ключ изображения ("main_menu" или "character_creation").
        """
        # Получаем Canvas
        canvas = getattr(self, f"canvas_{image_key}")
        
        # Очищаем Canvas
        canvas.delete("all")
        
        # Получаем изображение
        image = self.loaded_images[image_key]["image"]
        if image is None:
            return
            
        # Получаем размеры Canvas
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()
        
        # Если размеры Canvas еще не определены, используем минимальные значения
        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 800
            canvas_height = 600
            
        # Рассчитываем коэффициент масштабирования
        img_width, img_height = image.size
        scale_x = canvas_width / img_width
        scale_y = canvas_height / img_height
        scale = min(scale_x, scale_y, 1.0)  # Не увеличиваем изображение
        
        # Сохраняем коэффициент масштабирования
        self.loaded_images[image_key]["scale"] = scale
        
        # Масштабируем изображение
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        
        # Создаем PhotoImage
        photo = ImageTk.PhotoImage(resized_image)
        self.loaded_images[image_key]["photo"] = photo  # Сохраняем ссылку, чтобы изображение не удалилось сборщиком мусора
        
        # Центрируем изображение на Canvas
        x_offset = (canvas_width - new_width) // 2
        y_offset = (canvas_height - new_height) // 2
        
        # Отображаем изображение на Canvas
        canvas.create_image(x_offset, y_offset, anchor="nw", image=photo)
        
        # Отображаем существующие точки для этого изображения
        self.draw_existing_points(image_key)
        
    def on_canvas_configure(self, image_key):
        """
        Обработчик события изменения размера Canvas.
        
        Args:
            image_key (str): Ключ изображения ("main_menu" или "character_creation").
        """
        # Перерисовываем изображение при изменении размера Canvas
        self.display_image(image_key)
        
    def on_canvas_click(self, event, image_key):
        """
        Обработчик клика по Canvas.
        
        Args:
            event: Событие клика.
            image_key (str): Ключ изображения ("main_menu" или "character_creation").
        """
        # Если в режиме разметки
        if self.marking_mode:
            # Получаем Canvas
            canvas = getattr(self, f"canvas_{image_key}")
            
            # Получаем координаты клика
            x = event.x
            y = event.y
            
            # Получаем размеры Canvas
            canvas_width = canvas.winfo_width()
            canvas_height = canvas.winfo_height()
            
            # Получаем изображение и его размеры
            image = self.loaded_images[image_key]["image"]
            if image is None:
                return
            img_width, img_height = image.size
            
            # Получаем коэффициент масштабирования
            scale = self.loaded_images[image_key]["scale"]
            
            # Рассчитываем смещение из-за центрирования
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            x_offset = (canvas_width - new_width) // 2
            y_offset = (canvas_height - new_height) // 2
            
            # Проверяем, попал ли клик в область изображения
            if x < x_offset or x > x_offset + new_width or y < y_offset or y > y_offset + new_height:
                # Клик вне области изображения
                return
            
            # Преобразуем координаты Canvas в координаты исходного изображения
            original_x = int((x - x_offset) / scale)
            original_y = int((y - y_offset) / scale)
            
            # Получаем размеры экрана
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            
            # Рассчитываем коэффициенты масштабирования от изображения к экрану
            scale_x = screen_width / img_width
            scale_y = screen_height / img_height
            
            # Преобразуем координаты изображения в координаты экрана
            screen_x = int(original_x * scale_x)
            screen_y = int(original_y * scale_y)
            
            # Получаем текущий элемент для разметки
            element = self.combo_element.get()
            if not element:
                messagebox.showwarning("Предупреждение", "Пожалуйста, выберите элемент для разметки.")
                return
                
            # Ограничиваем количество точек для каждого элемента до одной
            # Удаляем старую точку, если она существует
            if image_key in self.coordinates and element in self.coordinates[image_key]:
                # Удаляем старую точку с Canvas
                canvas.delete(f"point_{element}")
                
                # Удаляем запись из списка точек
                # Найдем индекс записи в списке точек
                for i in range(self.listbox_points.size()):
                    point_text = self.listbox_points.get(i)
                    if point_text.startswith(f"{image_key} - {element}:"):
                        self.listbox_points.delete(i)
                        break
                
                # Удаляем старые координаты
                del self.coordinates[image_key][element]
            
            # Сохраняем координаты экрана
            if image_key not in self.coordinates:
                self.coordinates[image_key] = {}
            if element not in self.coordinates[image_key]:
                self.coordinates[image_key][element] = []
            self.coordinates[image_key][element].append((screen_x, screen_y))
            
            # Рисуем точку на Canvas с учетом смещения
            self.draw_point(canvas, x, y, element)
            
            # Добавляем запись в список точек
            self.listbox_points.insert("end", f"{image_key} - {element}: ({screen_x}, {screen_y})")
            
            # Выходим из режима разметки
            self.deactivate_marking_mode()
            
        # Если в режиме удаления
        elif self.deleting_mode:
            # Получаем Canvas
            canvas = getattr(self, f"canvas_{image_key}")
            
            # Получаем координаты клика
            x = event.x
            y = event.y
            
            # Получаем размеры Canvas
            canvas_width = canvas.winfo_width()
            canvas_height = canvas.winfo_height()
            
            # Получаем изображение и его размеры
            image = self.loaded_images[image_key]["image"]
            if image is None:
                return
            img_width, img_height = image.size
            
            # Получаем коэффициент масштабирования
            scale = self.loaded_images[image_key]["scale"]
            
            # Рассчитываем смещение из-за центрирования
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            x_offset = (canvas_width - new_width) // 2
            y_offset = (canvas_height - new_height) // 2
            
            # Проверяем, попал ли клик в область изображения
            if x < x_offset or x > x_offset + new_width or y < y_offset or y > y_offset + new_height:
                # Клик вне области изображения
                return
            
            # Преобразуем координаты Canvas в координаты исходного изображения
            original_x = int((x - x_offset) / scale)
            original_y = int((y - y_offset) / scale)
            
            # Получаем размеры экрана
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            
            # Рассчитываем коэффициенты масштабирования от экрана к изображению
            scale_x = img_width / screen_width
            scale_y = img_height / screen_height
            
            # Получаем текущий элемент для удаления
            element = self.combo_element.get()
            if not element:
                messagebox.showwarning("Предупреждение", "Пожалуйста, выберите элемент для удаления точки.")
                return
                
            # Проверяем, есть ли точка для этого элемента
            if image_key in self.coordinates and element in self.coordinates[image_key]:
                # Удаляем точку с Canvas
                canvas.delete(f"point_{element}")
                
                # Удаляем запись из списка точек
                # Найдем индекс записи в списке точек
                for i in range(self.listbox_points.size()):
                    point_text = self.listbox_points.get(i)
                    if point_text.startswith(f"{image_key} - {element}:"):
                        self.listbox_points.delete(i)
                        break
                
                # Удаляем координаты
                del self.coordinates[image_key][element]
                
                # Выходим из режима удаления
                self.deactivate_delete_mode()
            else:
                messagebox.showinfo("Информация", f"Для элемента '{element}' нет точки на изображении '{image_key}'.")
        
    def draw_point(self, canvas, x, y, element):
        """
        Рисует точку на Canvas.
        
        Args:
            canvas: Canvas для рисования.
            x (float): Координата X на Canvas.
            y (float): Координата Y на Canvas.
            element (str): Название элемента.
        """
        # Рисуем крестик
        canvas.create_line(x - 5, y, x + 5, y, fill="red", width=2, tags=f"point_{element}")
        canvas.create_line(x, y - 5, x, y + 5, fill="red", width=2, tags=f"point_{element}")
        
    def draw_existing_points(self, image_key):
        """
        Отображает существующие точки на Canvas.
        
        Args:
            image_key (str): Ключ изображения ("main_menu" или "character_creation").
        """
        # Получаем Canvas
        canvas = getattr(self, f"canvas_{image_key}")
        
        # Получаем размеры Canvas
        canvas_width = canvas.winfo_width()
        canvas_height = canvas.winfo_height()
        
        # Получаем изображение и его размеры
        image = self.loaded_images[image_key]["image"]
        if image is None:
            return
        img_width, img_height = image.size
        
        # Получаем коэффициент масштабирования
        scale = self.loaded_images[image_key]["scale"]
        
        # Рассчитываем смещение из-за центрирования
        new_width = int(img_width * scale)
        new_height = int(img_height * scale)
        x_offset = (canvas_width - new_width) // 2
        y_offset = (canvas_height - new_height) // 2
        
        # Получаем размеры экрана
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        # Рассчитываем коэффициенты масштабирования от экрана к изображению
        scale_x = img_width / screen_width
        scale_y = img_height / screen_height
        
        # Получаем координаты для этого изображения
        image_coords = self.coordinates.get(image_key, {})
        
        # Отображаем точки
        for element, points in image_coords.items():
            for screen_x, screen_y in points:
                # Преобразуем координаты экрана в координаты исходного изображения
                original_x = int(screen_x * scale_x)
                original_y = int(screen_y * scale_y)
                
                # Преобразуем координаты изображения в координаты Canvas с учетом смещения
                canvas_x = original_x * scale + x_offset
                canvas_y = original_y * scale + y_offset
                
                # Рисуем точку
                self.draw_point(canvas, canvas_x, canvas_y, element)
                
    def activate_marking_mode(self):
        """Активирует режим разметки."""
        element = self.combo_element.get()
        if not element:
            messagebox.showwarning("Предупреждение", "Пожалуйста, выберите элемент для разметки.")
            return
            
        self.marking_mode = True
        self.current_element = element
        self.btn_add_point.config(text="Режим разметки...", state="disabled")
        
        # Получаем текущую вкладку
        current_tab = self.notebook.index(self.notebook.select())
        image_key = "main_menu" if current_tab == 0 else "character_creation"
        
        # Меняем курсор на Canvas
        canvas = getattr(self, f"canvas_{image_key}")
        canvas.config(cursor="crosshair")
        
    def deactivate_marking_mode(self):
        """Деактивирует режим разметки."""
        self.marking_mode = False
        self.current_element = None
        self.btn_add_point.config(text="Добавить точку", state="normal")
        
        # Возвращаем обычный курсор на всех Canvas
        for image_key in ["main_menu", "character_creation"]:
            canvas = getattr(self, f"canvas_{image_key}")
            canvas.config(cursor="")
            
    def activate_delete_mode(self):
        """Активирует режим удаления точек."""
        element = self.combo_element.get()
        if not element:
            messagebox.showwarning("Предупреждение", "Пожалуйста, выберите элемент для удаления точки.")
            return
            
        self.deleting_mode = True
        self.current_element = element
        self.btn_delete_point_from_image.config(text="Режим удаления...", state="disabled")
        
        # Получаем текущую вкладку
        current_tab = self.notebook.index(self.notebook.select())
        image_key = "main_menu" if current_tab == 0 else "character_creation"
        
        # Меняем курсор на Canvas
        canvas = getattr(self, f"canvas_{image_key}")
        canvas.config(cursor="target")
        
    def deactivate_delete_mode(self):
        """Деактивирует режим удаления точек."""
        self.deleting_mode = False
        self.current_element = None
        self.btn_delete_point_from_image.config(text="Удалить точку (с изображения)", state="normal")
        
        # Возвращаем обычный курсор на всех Canvas
        for image_key in ["main_menu", "character_creation"]:
            canvas = getattr(self, f"canvas_{image_key}")
            canvas.config(cursor="")
            
    def delete_point(self):
        """Удаляет выбранную точку."""
        # Получаем индекс выбранной точки
        selection = self.listbox_points.curselection()
        if not selection:
            messagebox.showwarning("Предупреждение", "Пожалуйста, выберите точку для удаления.")
            return
            
        index = selection[0]
        
        # Получаем текст выбранной точки
        point_text = self.listbox_points.get(index)
        
        # Парсим текст, чтобы получить image_key, element и координаты
        try:
            # Формат: "image_key - element: (x, y)"
            parts = point_text.split(" - ")
            image_key = parts[0]
            element_and_coords = parts[1]
            element, coords_str = element_and_coords.split(": ")
            coords = coords_str.strip("()").split(", ")
            screen_x, screen_y = int(coords[0]), int(coords[1])
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось разобрать запись точки: {e}")
            return
            
        # Удаляем координаты из словаря
        if image_key in self.coordinates and element in self.coordinates[image_key]:
            try:
                self.coordinates[image_key][element].remove((screen_x, screen_y))
                # Если список точек для элемента пуст, удаляем его
                if not self.coordinates[image_key][element]:
                    del self.coordinates[image_key][element]
                # Если словарь точек для изображения пуст, удаляем его
                if not self.coordinates[image_key]:
                    del self.coordinates[image_key]
            except ValueError:
                pass  # Точка не найдена в списке
                
        # Удаляем запись из списка
        self.listbox_points.delete(index)
        
        # Перерисовываем изображение, чтобы удалить точку с Canvas
        self.display_image(image_key)
        
    def clear_all_points(self):
        """Очищает все точки."""
        # Очищаем словарь координат
        self.coordinates.clear()
        
        # Очищаем список точек
        self.listbox_points.delete(0, "end")
        
        # Перерисовываем изображения
        for image_key in ["main_menu", "character_creation"]:
            self.display_image(image_key)
            
    def save_coordinates(self):
        """Сохраняет координаты в конфигурацию."""
        try:
            # Обновляем конфигурацию
            self.config["ui_coordinates"] = self.coordinates
            
            # Сохраняем конфигурацию
            self.config_manager.save_config(self.config)
            
            messagebox.showinfo("Успех", "Координаты успешно сохранены.")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить координаты: {e}")
            
    def populate_points_list(self):
        """Заполняет список точек из конфигурации при инициализации."""
        # Очищаем список точек
        self.listbox_points.delete(0, "end")
        
        # Заполняем список точек из конфигурации
        for image_key, elements in self.coordinates.items():
            for element, points in elements.items():
                for point in points:
                    self.listbox_points.insert("end", f"{image_key} - {element}: {point}")
        
        # Не отображаем точки на Canvas здесь, так как изображения еще не загружены
        # Отображение точек на Canvas будет происходить при загрузке изображений
    def load_saved_images(self):
        """Загружает сохраненные изображения при открытии окна."""
        # Проверяем, есть ли сохраненные пути к изображениям в конфигурации
        if "screenshot_paths" in self.config:
            screenshot_paths = self.config["screenshot_paths"]
            
            # Загружаем изображения для каждого ключа
            for image_key, file_path in screenshot_paths.items():
                if image_key in self.loaded_images and file_path and os.path.exists(file_path):
                    try:
                        # Открываем изображение с помощью PIL
                        image = Image.open(file_path)
                        
                        # Сохраняем путь к файлу
                        self.loaded_images[image_key]["path"] = file_path
                        
                        # Сохраняем изображение
                        self.loaded_images[image_key]["image"] = image
                        
                        # Обновляем Entry
                        entry = getattr(self, f"entry_{image_key}")
                        entry.config(state="normal")
                        entry.delete(0, "end")
                        entry.insert(0, file_path)
                        entry.config(state="readonly")
                        
                        # Отображаем изображение на Canvas
                        self.display_image(image_key)
                        
                    except Exception as e:
                        print(f"Не удалось загрузить сохраненное изображение {file_path}: {e}")