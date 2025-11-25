import threading
import keyboard
import time
from datetime import datetime, timedelta


class HotkeyListener:
    def __init__(self, config_manager, callback):
        """
        Инициализирует слушатель горячих клавиш.
        
        Args:
            config_manager: Экземпляр менеджера конфигурации.
            callback (callable): Функция, которая будет вызвана при нажатии горячей клавиши.
        """
        self.config_manager = config_manager
        self.callback = callback
        self.hotkey = None
        self.listener_thread = None
        self.is_listening = False
        self.stop_event = threading.Event()
        self.last_trigger_time = None
        self.trigger_delay = 5.0  # Минимальная задержка между срабатываниями в секундах
        
        # Загружаем горячую клавишу из конфига
        config = self.config_manager.load_config()
        self.hotkey = config.get("hotkey", "F3")
        
    def start_listening(self):
        """Запускает фоновый поток для прослушивания горячей клавиши."""
        if self.is_listening:
            return
            
        if not self.hotkey:
            print("Горячая клавиша не задана.")
            return
            
        self.is_listening = True
        self.stop_event.clear()
        
        # Запускаем поток для прослушивания
        self.listener_thread = threading.Thread(target=self._listen_hotkey, daemon=True)
        self.listener_thread.start()
        print(f"Слушатель горячих клавиш запущен для клавиши: {self.hotkey}")
        
    def stop_listening(self):
        """Останавливает слушатель и фоновый поток."""
        if not self.is_listening:
            return
            
        self.is_listening = False
        self.stop_event.set()
        
        # Отменяем регистрацию горячей клавиши
        if self.hotkey:
            try:
                keyboard.remove_hotkey(self.hotkey)
            except Exception as e:
                print(f"Ошибка при отмене регистрации горячей клавиши: {e}")
                
        # Ждем завершения потока
        if self.listener_thread and self.listener_thread.is_alive():
            self.listener_thread.join(timeout=2)  # Ждем максимум 2 секунды
            
        print("Слушатель горячих клавиш остановлен.")
        
    def set_hotkey(self, new_hotkey):
        """
        Позволяет сменить горячую клавишу.
        
        Args:
            new_hotkey (str): Новая горячая клавиша.
        """
        # Останавливаем текущий слушатель
        self.stop_listening()
        
        # Устанавливаем новую горячую клавишу
        self.hotkey = new_hotkey
        
        # Запускаем слушатель с новой клавишей
        self.start_listening()
        
    def _listen_hotkey(self):
        """Фоновый метод для прослушивания горячей клавиши."""
        # Проверяем, что горячая клавиша задана
        if not self.hotkey:
            print("Горячая клавиша не задана.")
            self.is_listening = False
            return
            
        try:
            # Регистрируем горячую клавишу
            keyboard.add_hotkey(self.hotkey, self._on_hotkey_pressed)
        except Exception as e:
            print(f"Ошибка при регистрации горячей клавиши '{self.hotkey}': {e}")
            self.is_listening = False
            return
            
        # Цикл ожидания остановки
        try:
            while not self.stop_event.is_set():
                time.sleep(0.1)
        except KeyboardInterrupt:
            pass
        finally:
            # Отменяем регистрацию при выходе из цикла
            try:
                if self.hotkey:
                    keyboard.remove_hotkey(self.hotkey)
            except Exception as e:
                print(f"Ошибка при отмене регистрации горячей клавиши '{self.hotkey}': {e}")
                
    def _on_hotkey_pressed(self):
        """Вызывается при нажатии горячей клавиши."""
        current_time = datetime.now()
        
        # Проверяем, прошло ли достаточно времени с последнего срабатывания
        if self.last_trigger_time is not None:
            time_diff = (current_time - self.last_trigger_time).total_seconds()
            if time_diff < self.trigger_delay:
                # Слишком рано для следующего срабатывания, игнорируем
                return
                
        # Обновляем время последнего срабатывания
        self.last_trigger_time = current_time
        
        print(f"Горячая клавиша '{self.hotkey}' нажата!")
        if self.callback:
            try:
                self.callback()
            except Exception as e:
                print(f"Ошибка в callback-функции: {e}")