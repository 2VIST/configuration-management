"""Проверки на одноразовых данных."""

import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from src.main import script
from src.shell import Shell
from src.vfs import Vfs


class VfsTests(unittest.TestCase):
    """Каждый тест получает отдельное дерево."""

    def setUp(self):
        """Создать трёхуровневый каталог и файл с повторами."""
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "a/b/c"
        self.folder.mkdir(parents=True)
        self.file = self.folder / "f"
        self.file.write_bytes(b"x\nx\ny\nx\n")
        self.shell = Shell(Vfs(self.root))

    def output(self, command):
        """Перехватить текст команды."""
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.shell.execute(command)
        return stream.getvalue()

    def test_paths(self):
        """Проверить переходы и границы корня."""
        self.output("cd /a/b/./c")
        self.assertEqual(self.output("ls"), "f\n")
        self.output("cd ../../../../..")
        self.assertEqual(self.shell.cwd, "/")
        self.assertEqual(self.output("ls ~/a"), "b\n")

    def test_text(self):
        """Сравнить строки и количество повторов."""
        self.output("cd a/b/c")
        self.assertEqual(self.output("tail -n 2 f"), "y\nx\n")
        self.assertEqual(self.output("tail -n 0 f"), "")
        self.assertEqual(self.output("uniq f"), "x\ny\nx\n")
        self.assertEqual(self.output("uniq -d f"), "x\n")
        self.assertEqual(self.output("uniq -u f"), "y\nx\n")
        expected = "2 x 1 y 1 x".split()
        self.assertEqual(self.output("uniq -c f").split(), expected)

    def test_calendar(self):
        """В феврале високосного года есть 29 число."""
        self.assertIn("29", self.output("cal 2 2024").split())
        self.assertNotIn("29", self.output("cal 2 2025").split())

    def test_copy(self):
        """Изменения не попадают на диск и в исходное дерево."""
        original = self.output("ls -l a/b/c")
        self.output("cp -r a other")
        self.output("chown -R alice other")
        self.assertIn("alice", self.output("ls -l other/b/c"))
        self.assertEqual(original, self.output("ls -l a/b/c"))
        self.output("cp a/b/c/f /")
        self.assertEqual(self.output("tail f"), self.output("tail a/b/c/f"))
        self.assertEqual(list(self.root.iterdir()), [self.root / "a"])
        self.assertEqual(self.file.read_bytes(), b"x\nx\ny\nx\n")

    def test_reset(self):
        """Сначала проверить запрет, затем очистку временной папки."""
        with self.assertRaises(ValueError):
            self.output("vfs-init")
        self.assertTrue(self.file.exists())
        self.shell = Shell(Vfs(self.root, True))
        self.output("cd a")
        self.output("vfs-init")
        self.assertEqual(self.shell.cwd, "/")
        self.assertEqual(self.output("ls"), "")
        self.assertFalse(list(self.root.iterdir()))

    def test_script(self):
        """Проверить комментарии, нумерацию и ранний выход."""
        path = self.root / "start"
        path.write_text("# test\nbad\nls # hi\nexit\nlate", encoding="utf-8")
        stream = io.StringIO()
        with redirect_stdout(stream):
            self.assertEqual(script(self.shell, path), (False, True))
        self.assertIn(":2:", stream.getvalue())
        self.assertIn("$ ls\na\n", stream.getvalue())
        self.assertNotIn("late", stream.getvalue())

    def test_invalid(self):
        """Отклонить ошибки путей и параметров."""
        commands = ["cp -r a a/b", "cp a b", "cal 13 2020", "cd a/b/c/f",
                    "ls -x", "tail a", "uniq lost", "chown user lost"]
        for command in commands:
            with self.subTest(command=command), self.assertRaises(ValueError):
                self.output(command)

    def test_bad_count(self):
        """Отрицательная длина и текст вместо числа недопустимы."""
        for count in ("-1", "abc"):
            with self.assertRaisesRegex(ValueError, "число строк"):
                self.output(f"tail -n {count} a/b/c/f")

    def test_copy_into_directory(self):
        """При копировании в каталог сохраняется имя файла."""
        self.output("cp /a/b/c/f /a/")
        self.output("chown student /a/f")
        self.assertIn("student", self.output("ls -l /a/f"))
        self.assertEqual(self.output("tail /a/f"), "x\nx\ny\nx\n")

    def test_same_file(self):
        """Нельзя копировать файл в себя через другой путь."""
        with self.assertRaises(ValueError):
            self.output("cp a/b/c/f a/b/./c/")
