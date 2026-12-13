"""Запуск эмулятора."""

import argparse
import sys
import shutil
from tempfile import TemporaryDirectory
from pathlib import Path

from src.shell import Shell
from src.vfs import Vfs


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
    parser.add_argument("--allow-reset", action="store_true",
                        help="разрешить удаление содержимого папки VFS")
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
    print("VFS:", args.vfs or "временная копия", "Сценарий:", args.script)
    print("Очистка разрешена:", args.allow_reset or not args.vfs)
    try:
        if args.vfs:
            vfs = Vfs(args.vfs, args.allow_reset)
            return session(Shell(vfs), args.script)
        with TemporaryDirectory() as folder:
            source = Path(__file__).resolve().parents[1] / "examples/deep"
            target = Path(folder) / "demo"
            shutil.copytree(source, target, symlinks=True)
            return session(Shell(Vfs(target, True)), args.script)
    except (OSError, ValueError) as error:
        print("Ошибка:", error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
