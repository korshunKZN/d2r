import os
import json
import sys

# Определяем путь к default_config.json относительно этого файла
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.path.join(CURRENT_DIR, '..', 'data', 'default_config.json')

class ConfigManager:
    def __init__(self):
        """
        Инициализирует менеджер конфигурации.
        Определяет путь к файлу конфигурации в папке пользователя.
        """
        # Определяем путь к папке AppData
        if sys.platform == "win32":
            appdata_path = os.getenv('APPDATA')
        else:
            # Для других ОС (Linux, macOS) используем домашнюю директорию
            appdata_path = os.path.expanduser("~")
        
        if not appdata_path:
            raise EnvironmentError("Не удалось определить путь к пользовательским данным.")
        
        # Создаем путь к папке приложения и файлу конфигурации
        self.app_dir = os.path.join(appdata_path, "D2R Character Creator")
        self.config_file_path = os.path.join(self.app_dir, "config.json")
        
        # Создаем директорию, если она не существует
        os.makedirs(self.app_dir, exist_ok=True)

    def load_config(self):
        """
        Загружает конфигурацию из JSON-файла.
        Если файла нет, возвращает конфигурацию по умолчанию.
        
        Returns:
            dict: Словарь с конфигурацией.
        """
        # Проверяем существование файла конфигурации пользователя
        if os.path.exists(self.config_file_path):
            try:
                with open(self.config_file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Ошибка при чтении файла конфигурации: {e}. Используется конфигурация по умолчанию.")
        
        # Если файла нет или ошибка чтения, загружаем дефолтную конфигурацию
        try:
            with open(DEFAULT_CONFIG_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Ошибка при чтении дефолтного файла конфигурации: {e}. Возвращается пустой словарь.")
            return {}

    def save_config(self, config):
        """
        Сохраняет переданную конфигурацию в JSON-файл.
        
        Args:
            config (dict): Словарь с конфигурацией для сохранения.
        """
        try:
            with open(self.config_file_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=4)
        except IOError as e:
            print(f"Ошибка при сохранении файла конфигурации: {e}")