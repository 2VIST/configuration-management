"""Дерево каталогов в оперативной памяти."""

import getpass
import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Node:
    """Каталог содержит дочерние узлы, файл содержит байты."""

    data: bytes | None = None
    owner: str = field(default_factory=getpass.getuser)
    children: dict = field(default_factory=dict)

    def directory(self):
        """Проверить тип узла."""
        return self.data is None


def load(path):
    """Считать обычные файлы без перехода по ссылкам."""
    node = Node()
    for item in path.iterdir():
        if item.is_symlink() or item.is_mount():
            raise ValueError(f"Ссылка или точка монтирования: {item}")
        if item.is_dir():
            child = load(item)
        elif item.is_file():
            child = Node(item.read_bytes())
        else:
            raise ValueError(f"Недопустимый тип файла: {item}")
        node.children[item.name] = child
    return node


class Vfs:
    """Снимок выбранного каталога."""

    def __init__(self, path=None, allow_reset=False):
        """Загрузить каталог или создать пустой корень."""
        if path and path.is_symlink():
            raise ValueError("Корень VFS не должен быть ссылкой")
        self.path = path.resolve() if path else None
        self.allow_reset = allow_reset
        self.root = load(self.path) if self.path else Node()

    def reset(self):
        """Удалить содержимое выделенной папки и сбросить снимок."""
        if self.path:
            self.clear_disk()
        self.root = Node()

    def clear_disk(self):
        """Запретить очистку системных и рабочих каталогов."""
        path = self.path
        protected = (Path.home(), Path.cwd(), Path(__file__).resolve())
        if not self.allow_reset:
            raise ValueError("Для очистки папки нужен --allow-reset")
        if any(p == path or path in p.parents for p in protected):
            raise ValueError("Защищённый каталог")
        if path.is_mount() or path.is_symlink() or path.resolve() != path:
            raise ValueError("Небезопасный путь")
        load(path)
        for folder, dirs, files in os.walk(path, topdown=False):
            for name in files:
                (Path(folder) / name).unlink()
            for name in dirs:
                (Path(folder) / name).rmdir()
        if any(path.iterdir()):
            raise ValueError("Не удалось очистить каталог")

    def resolve(self, cwd, path):
        """Пройти путь от корня или текущего каталога."""
        stack = [("", self.root)]
        if path == "~" or path.startswith("~/"):
            path = "/" + path[1:]
        if not path.startswith("/"):
            path = cwd.rstrip("/") + "/" + path
        for part in path.split("/"):
            current = stack[-1][1]
            if not current.directory():
                raise ValueError(f"{path}: не каталог")
            if part == "..":
                if len(stack) > 1:
                    stack.pop()
            elif part and part != ".":
                if part not in current.children:
                    raise ValueError(f"{path}: путь не найден")
                stack.append((part, current.children[part]))
        name = "/".join(pair[0] for pair in stack)
        return name or "/", stack[-1][1]
