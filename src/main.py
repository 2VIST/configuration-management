"""Запуск эмулятора."""

from src.shell import Shell


def interactive(shell):
    """Читать команды до exit или конца ввода."""
    while True:
        try:
            if not shell.execute(input(shell.prompt())):
                break
        except (EOFError, KeyboardInterrupt):
            print()
            break
        except (ValueError, OSError) as error:
            print("Ошибка:", error)


if __name__ == "__main__":
    interactive(Shell())
