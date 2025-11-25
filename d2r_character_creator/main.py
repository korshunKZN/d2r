import sys
import os

# Добавляем путь к корню проекта, чтобы можно было импортировать модули
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.'))

from src.core.config_manager import ConfigManager
from src.core.action_engine import ActionEngine
from src.gui.main_window import MainWindow


def main():
    """Точка входа в приложение."""
    # Создаем экземпляр менеджера конфигурации
    config_manager = ConfigManager()
    
    # Создаем экземпляр движка действий
    action_engine = ActionEngine(config_manager)
    
    # Создаем экземпляр главного окна, передав ему менеджер конфигурации и движок действий
    main_window = MainWindow(config_manager, action_engine)
    
    # Запускаем главный цикл приложения
    print("Запуск mainloop()")
    main_window.mainloop()
    print("mainloop() завершен")
    
    # В GUI exe без консоли input() недоступен, выходим чисто
    import sys
    sys.exit(0)

if __name__ == "__main__":
    main()