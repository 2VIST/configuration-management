"""Проверки диалога."""

import unittest

from src.shell import Shell


class DialogTests(unittest.TestCase):
    """Базовые команды."""

    def test_exit(self):
        """Проверить пустой ввод и завершение."""
        shell = Shell()
        self.assertTrue(shell.execute("   "))
        self.assertFalse(shell.execute(" exit "))

    def test_errors(self):
        """Отклонить неверные команды."""
        for line in ("unknown", "exit x", "cd a b"):
            with self.assertRaises(ValueError):
                Shell().execute(line)
