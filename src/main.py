"""Запуск эмулятора."""

import argparse
import sys
from pathlib import Path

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


def script(shell, path):
    """Вернуть признаки продолжения сеанса и наличия ошибок."""
    failed = False
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    for number, line in enumerate(lines, 1):
        command = line.partition("#")[0].strip()
        if not command:
            continue
        print(shell.prompt() + command)
        try:
            if not shell.execute(command):
                return False, failed
        except (ValueError, OSError) as error:
            print(f"{path}:{number}: ошибка: {error}")
            failed = True
    return True, failed


def options():
    """Прочитать настройки запуска."""
    parser = argparse.ArgumentParser(description="Эмулятор UNIX")
    parser.add_argument("--vfs", type=Path, help="каталог VFS")
    parser.add_argument("--script", type=Path, help="стартовый сценарий")
    return parser.parse_args()


def session(shell, path):
    """После сценария без exit перейти в интерактивный режим."""
    proceed, failed = script(shell, path) if path else (True, False)
    if proceed:
        interactive(shell)
    return int(failed)


def main():
    """Вывести настройки и запустить сеанс."""
    args = options()
    print("VFS:", args.vfs, "Сценарий:", args.script)
    try:
        return session(Shell(), args.script)
    except (OSError, ValueError) as error:
        print("Ошибка:", error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
