import logging
import sys


def setup_logging() -> None:
    """Настраивает базовое логирование в stdout с форматом: дата [уровень] имя: сообщение."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stdout,
    )
