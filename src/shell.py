"""Диалог с пользователем."""

import getpass
import socket


class Shell:
    """Состояние сеанса."""

    def __init__(self):
        """Получить имя пользователя и компьютера."""
        self.host = f"{getpass.getuser()}@{socket.gethostname()}"
        self.cwd = "/"
        self.commands = {"ls": self.ls, "cd": self.cd}

    def prompt(self):
        """Составить приглашение."""
        path = "~" if self.cwd == "/" else self.cwd
        return f"{self.host}:{path}$ "

    def execute(self, line):
        """Вернуть False при выходе, иначе продолжить диалог."""
        parts = line.split()
        if not parts:
            return True
        name, *args = parts
        if name == "exit":
            if args:
                raise ValueError("Использование: exit")
            return False
        if name not in self.commands:
            raise ValueError(f"{name}: неизвестная команда")
        self.commands[name](args)
        return True

    def ls(self, args):
        """Показать аргументы ls."""
        print("ls", *args)

    def cd(self, args):
        """Показать аргумент cd."""
        if len(args) > 1:
            raise ValueError("Использование: cd [путь]")
        print("cd", *args)
