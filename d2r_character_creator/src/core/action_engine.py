import pyautogui
import pygetwindow as gw
import time
import random
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ActionEngine:
    def __init__(self, config_manager):
        """
        Инициализирует движок действий.
        
        Args:
            config_manager: Экземпляр менеджера конфигурации.
        """
        self.config_manager = config_manager
        # Не храним конфигурацию как атрибут, чтобы всегда получать актуальную версию
        
    def _get_config(self):
        """
        Получает актуальную конфигурацию из менеджера конфигурации.
        
        Returns:
            dict: Словарь с конфигурацией.
        """
        return self.config_manager.load_config()
        
    def create_character(self):
        """
        Выполняет последовательность действий для создания персонажа.
        """
        try:
            # Получаем актуальную конфигурацию
            config = self._get_config()
            logger.info(f"Загруженная конфигурация: character_creation_screen_delay={config.get('character_creation_screen_delay', 3.0)}")
            
            # Проверяем, включен ли тестовый режим
            test_mode = config.get("test_mode", False)
            
            if test_mode:
                logger.info("Запущен тестовый режим. Действия будут только логироваться.")
            
            # Активация окна игры
            if not self._activate_game_window(test_mode):
                logger.error("Не удалось активировать окно игры Diablo II")
                return False
                
            # Выбор режима (Online/Offline)
            if not self._select_game_mode(test_mode, config):
                logger.error("Не удалось выбрать режим игры")
                return False
                
            # Клик по кнопке "Create New"
            if not self._click_create_button(test_mode, config):
                logger.error("Не удалось нажать кнопку создания персонажа")
                return False
                
            # Задержка для загрузки экрана создания персонажа
            cc_delay = config.get("character_creation_screen_delay", 3.0)
            logger.info(f"Ожидание загрузки экрана создания персонажа ({cc_delay}с)...")
            time.sleep(cc_delay)
            logger.info("Экран создания персонажа загружен.")
            
            # Выбор класса персонажа
            if not self._select_character_class(test_mode, config):
                logger.error("Не удалось выбрать класс персонажа")
                return False
                
            # Установка чекбоксов
            if not self._set_checkboxes(test_mode, config):
                logger.error("Не удалось установить чекбоксы")
                return False
                
            # Ввод имени персонажа
            if not self._enter_character_name(test_mode, config):
                logger.error("Не удалось ввести имя персонажа")
                return False
                
            # Клик по кнопке "Create" для завершения процесса
            if not self._click_final_create_button(test_mode, config):
                logger.error("Не удалось нажать финальную кнопку создания персонажа")
                return False
                
            logger.info("Персонаж успешно создан!")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при создании персонажа: {e}")
            return False
    
    def _activate_game_window(self, test_mode=False):
        """
        Активирует окно игры Diablo II.
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            if test_mode:
                logger.info("Тестовый режим: Активация окна игры Diablo II")
                return True
                
            # Поиск окна игры
            windows = gw.getWindowsWithTitle("Diablo II")
            if not windows:
                logger.error("Окно игры Diablo II не найдено")
                return False
                
            # Активация первого найденного окна
            window = windows[0]
            window.activate()
            logger.info(f"Окно игры активировано: {window.title}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при активации окна игры: {e}")
            return False
    
    def _select_game_mode(self, test_mode=False, config=None):
        """
        Выбирает режим игры (Online/Offline).
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            # Получаем настройку режима из конфига
            is_online = config.get("is_online", True)
            element_name = "Online Tab" if is_online else "Offline Tab"
            
            if test_mode:
                logger.info(f"Тестовый режим: Клик по вкладке {element_name}")
                return True
                
            # Получаем координаты из конфига
            coordinates = config.get("ui_coordinates", {}).get("main_menu", {}).get(element_name)
            if not coordinates or not coordinates:
                logger.error(f"Координаты для элемента {element_name} не найдены в конфигурации")
                return False
                
            # Берем первую точку (обычно координаты кнопки)
            x, y = coordinates[0]
            
            pyautogui.moveTo(x, y)
            
            # Кликаем
            pyautogui.click()
            
            logger.info(f"Выбран режим игры: {'Online' if is_online else 'Offline'}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при выборе режима игры: {e}")
            return False
    
    def _click_create_button(self, test_mode=False, config=None):
        """
        Кликает по кнопке "Create New".
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            element_name = "Create Button"
            
            if test_mode:
                logger.info(f"Тестовый режим: Клик по кнопке {element_name}")
                return True
                
            # Получаем координаты из конфига
            coordinates = config.get("ui_coordinates", {}).get("main_menu", {}).get(element_name)
            if not coordinates or not coordinates:
                logger.error(f"Координаты для элемента {element_name} не найдены в конфигурации")
                return False
                
            # Берем первую точку
            x, y = coordinates[0]
            
            pyautogui.moveTo(x, y)
            
            # Кликаем
            pyautogui.click()
            
            logger.info("Кнопка создания персонажа нажата")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при нажатии кнопки создания персонажа: {e}")
            return False
    
    def _select_character_class(self, test_mode=False, config=None):
        """
        Выбирает класс персонажа.
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            # Получаем класс из конфига
            character_class = config.get("character_class", "Amazon")
            
            if test_mode:
                logger.info(f"Тестовый режим: Выбор класса персонажа {character_class}")
                return True
                
            # Получаем координаты из конфига
            coordinates = config.get("ui_coordinates", {}).get("character_creation", {}).get(character_class)
            if not coordinates or not coordinates:
                logger.error(f"Координаты для класса {character_class} не найдены в конфигурации")
                return False
                
            # Берем первую точку
            x, y = coordinates[0]
            
            pyautogui.moveTo(x, y)
            
            # Кликаем
            pyautogui.click()
            
            logger.info(f"Выбран класс персонажа: {character_class}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при выборе класса персонажа: {e}")
            return False
    
    def _set_checkboxes(self, test_mode=False, config=None):
        """
        Устанавливает чекбоксы Hardcore и Classic.
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            # Hardcore чекбокс
            is_hardcore = config.get("is_hardcore", False)
            if is_hardcore:
                if not self._click_checkbox("Hardcore Checkbox", test_mode, config):
                    return False
                    
            # Classic чекбокс
            is_classic = config.get("is_classic", False)
            if is_classic:
                if not self._click_checkbox("Classic Checkbox", test_mode, config):
                    return False
                    
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при установке чекбоксов: {e}")
            return False
    
    def _click_checkbox(self, checkbox_name, test_mode=False, config=None):
        """
        Кликает по чекбоксу.
        
        Args:
            checkbox_name (str): Название чекбокса.
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            if test_mode:
                logger.info(f"Тестовый режим: Клик по чекбоксу {checkbox_name}")
                return True
                
            # Получаем координаты из конфига
            coordinates = config.get("ui_coordinates", {}).get("character_creation", {}).get(checkbox_name)
            if not coordinates or not coordinates:
                logger.error(f"Координаты для чекбокса {checkbox_name} не найдены в конфигурации")
                return False
                
            # Берем первую точку
            x, y = coordinates[0]
            
            pyautogui.moveTo(x, y)
            
            # Кликаем
            pyautogui.click()
            
            logger.info(f"Чекбокс {checkbox_name} установлен")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при клике по чекбоксу {checkbox_name}: {e}")
            return False
    
    def _enter_character_name(self, test_mode=False, config=None):
        """
        Вводит имя персонажа.
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            element_name = "Name Field"
            
            if test_mode:
                logger.info(f"Тестовый режим: Ввод имени персонажа в поле {element_name}")
                return True
                
            # Генерируем имя
            name = self._generate_character_name(config)
            logger.info(f"Сгенерировано имя: {name}")
            
            pyautogui.write(name)
            logger.info("Имя введено с помощью pyautogui.write()")
            logger.info(f"Имя персонажа введено: {name}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при вводе имени персонажа: {e}")
            return False
    
    def _generate_character_name(self, config=None):
        """
        Генерирует имя персонажа по схеме: префикс + случайное имя из списка.
        
        Args:
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            str: Сгенерированное имя персонажа.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            prefix = config.get("name_prefix", "D2R_")
            name_list = config.get("name_list", ["Hero", "Warrior", "Mage"])
            
            # Выбираем случайное имя из списка
            random_name = random.choice(name_list)
            
            # Формируем полное имя
            full_name = prefix + random_name
            
            # Убедимся, что имя не превышает 15 символов (ограничение D2R)
            if len(full_name) > 15:
                full_name = full_name[:15]
                
            return full_name
            
        except Exception as e:
            logger.error(f"Ошибка при генерации имени персонажа: {e}")
            # Возвращаем имя по умолчанию
            return "D2R_Hero"
    
    def _click_final_create_button(self, test_mode=False, config=None):
        """
        Кликает по финальной кнопке создания персонажа.
        
        Args:
            test_mode (bool): Если True, то выполняется в тестовом режиме.
            config (dict): Конфигурация. Если None, то загружается актуальная.
            
        Returns:
            bool: True если успешно, False если ошибка.
        """
        try:
            # Если конфигурация не передана, загружаем актуальную
            if config is None:
                config = self._get_config()
                
            element_name = "Final Create Button"
            
            if test_mode:
                logger.info(f"Тестовый режим: Клик по кнопке {element_name}")
                return True
                
            # Получаем координаты из конфига
            coordinates = config.get("ui_coordinates", {}).get("character_creation", {}).get(element_name)
            if not coordinates or not coordinates:
                logger.error(f"Координаты для элемента {element_name} не найдены в конфигурации")
                return False
                
            # Берем первую точку
            x, y = coordinates[0]
            
            pyautogui.moveTo(x, y)
            
            # Кликаем
            pyautogui.click()
            
            time.sleep(1.5)  # Фиксированная задержка для полной загрузки окна выбора персонажа
            logger.info("Финальная кнопка создания персонажа нажата")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка при нажатии финальной кнопки создания персонажа: {e}")
            return False
    