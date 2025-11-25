import pystray
from PIL import Image, ImageDraw
import sys
import os

# Добавляем путь к корню проекта, чтобы можно было импортировать модули
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


class TrayIcon:
    def __init__(self):
        """Инициализирует иконку в трее."""
        self.icon = None
        
    def create_image(self):
        """
        Создает простое изображение для иконки в трее.
        
        Returns:
            PIL.Image: Объект изображения.
        """
        # Создаем новое изображение с белым фоном
        width = 64
        height = 64
        image = Image.new('RGB', (width, height), (255, 255, 255))
        dc = ImageDraw.Draw(image)
        
        # Рисуем простой прямоугольник с синим цветом
        dc.rectangle(
            [(width // 4, height // 4), (3 * width // 4, 3 * height // 4)],
            fill=(0, 100, 255)
        )
        
        return image
        
    def create_tray_icon(self, show_window_callback, exit_app_callback):
        """
        Создает иконку в системном трее.
        
        Args:
            show_window_callback (callable): Функция для показа главного окна.
            exit_app_callback (callable): Функция для завершения приложения.
        """
        # Создаем изображение для иконки
        image = self.create_image()
        
        # Определяем функции для пунктов меню
        def show_window(icon, item):
            """Показывает главное окно."""
            show_window_callback()
            
        def exit_app(icon, item):
            """Завершает приложение."""
            exit_app_callback()
            
        # Создаем меню для иконки в трее
        menu = pystray.Menu(
            pystray.MenuItem("Открыть настройки", show_window),
            pystray.MenuItem("Статус: Активен", None, enabled=False),  # Неактивный пункт
            pystray.MenuItem("Выход", exit_app)
        )
        
        # Создаем иконку в трее
        self.icon = pystray.Icon("D2R Character Creator", image, menu=menu)
        
        # Запускаем иконку в трее (это блокирующий вызов, если не запускать в отдельном потоке)
        # Для интеграции с tkinter лучше запускать в отдельном потоке
        return self.icon