"""Команды просмотра и навигации."""

import calendar
from copy import deepcopy
from datetime import date
from itertools import groupby

YEAR_MAX = 9999
MONTH_MAX = 12
MONTH_YEAR_ARGS = 2
PAIR = 2
TAIL_ARGS = 3
DEFAULT_LINES = 10


def cal(args):
    """Показать текущий месяц, год или указанный месяц года."""
    today = date.today()
    try:
        if not args:
            print(calendar.month(today.year, today.month), end="")
            return
        year = int(args[-1])
        if not 1 <= year <= YEAR_MAX:
            raise ValueError
        if len(args) == 1:
            print(calendar.calendar(year), end="")
            return
        month = int(args[0])
        if len(args) != MONTH_YEAR_ARGS or not 1 <= month <= MONTH_MAX:
            raise ValueError
        print(calendar.month(year, month), end="")
    except ValueError:
        raise ValueError("Использование: cal [[месяц] год]") from None


class Commands:
    """Работа с текущей VFS."""

    def node(self, path):
        """Найти объект без изменения рабочего каталога."""
        return self.vfs.resolve(self.cwd, path)[1]

    def cd(self, args):
        """Изменить текущий каталог."""
        if len(args) > 1:
            raise ValueError("Использование: cd [путь]")
        path, node = self.vfs.resolve(self.cwd, args[0] if args else "/")
        if not node.directory():
            raise ValueError(f"{path}: не каталог")
        self.cwd = path

    def ls(self, args):
        """Вывести имена, при -l добавить тип и владельца."""
        flags = set()
        paths = []
        for arg in args:
            if arg.startswith("-"):
                flags.update(arg[1:])
            else:
                paths.append(arg)
        if flags - {"a", "l"} or len(paths) > 1 or "-" in args:
            raise ValueError("Использование: ls [-al] [путь]")
        path = paths[0] if paths else "."
        node = self.node(path)
        items = node.children if node.directory() else {path: node}
        for name, child in sorted(items.items()):
            if node.directory() and name.startswith(".") and "a" not in flags:
                continue
            kind = "d" if child.directory() else "-"
            print(f"{kind} {child.owner} {name}" if "l" in flags else name)

    def lines(self, path):
        """Прочитать строки текстового файла."""
        node = self.node(path)
        if node.directory():
            raise ValueError(f"{path}: это каталог")
        return node.data.decode("utf-8").splitlines()

    def tail(self, args):
        """Вывести последние строки."""
        count = DEFAULT_LINES
        if len(args) == TAIL_ARGS and args[0] == "-n":
            if not args[1].isdecimal():
                raise ValueError("Ожидается целое число строк от нуля")
            count = int(args[1])
            args = args[2:]
        if len(args) != 1:
            raise ValueError("Использование: tail [-n N] файл")
        lines = self.lines(args[0])
        for line in lines[-count:] if count else []:
            print(line)

    def uniq(self, args):
        """Свернуть только соседние повторы."""
        mode = ""
        if args and args[0] in ("-c", "-d", "-u"):
            mode, *args = args
        if len(args) != 1:
            raise ValueError("Использование: uniq [-c|-d|-u] файл")
        for line, group in groupby(self.lines(args[0])):
            count = sum(1 for _ in group)
            if mode == "-d" and count == 1:
                continue
            if mode == "-u" and count > 1:
                continue
            print(f"{count:7} {line}" if mode == "-c" else line)

    def destination(self, source, target):
        """Определить каталог и имя копии."""
        if target in (".", "..", "~") or target.endswith(("/", "/.", "/..")):
            folder, parent = self.vfs.resolve(self.cwd, target)
            return folder, parent, source.rsplit("/", 1)[-1]
        prefix, sep, name = target.rpartition("/")
        base = (prefix or "/") if sep else "."
        folder, parent = self.vfs.resolve(self.cwd, base)
        if not parent.directory():
            raise ValueError(f"{base}: не каталог")
        existing = parent.children.get(name)
        if existing and existing.directory():
            return self.destination(source, target + "/")
        return folder, parent, name

    def cp(self, args):
        """Копировать файл или дерево каталогов в памяти."""
        recursive = args[:1] == ["-r"]
        if recursive:
            args = args[1:]
        if len(args) != PAIR:
            raise ValueError("Использование: cp [-r] источник назначение")
        source, node = self.vfs.resolve(self.cwd, args[0])
        if node.directory() and not recursive:
            raise ValueError("Для копирования каталога нужен -r")
        folder, parent, name = self.destination(source, args[1])
        dest = folder.rstrip("/") + "/" + name
        if source == "/" or dest == source or dest.startswith(source + "/"):
            raise ValueError("Нельзя копировать объект в себя")
        old = parent.children.get(name)
        if old and (old.directory() or node.directory()):
            raise ValueError("Конфликт имён при копировании каталога")
        parent.children[name] = deepcopy(node)

    def chown(self, args):
        """Изменить виртуального владельца объекта или дерева."""
        recursive = args[:1] == ["-R"]
        if recursive:
            args = args[1:]
        if (len(args) != PAIR or args[0].startswith("-")
                or "/" in args[0]):
            raise ValueError("Использование: chown [-R] владелец путь")
        pending = [self.node(args[1])]
        while pending:
            node = pending.pop()
            node.owner = args[0]
            if recursive:
                pending.extend(node.children.values())
