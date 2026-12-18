"""Проверки языка, XML и запуска программы."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from lark.exceptions import UnexpectedInput

from src.config_parser import parse_config
from src.converter import to_xml


class ConfigTests(unittest.TestCase):
    """Проверяет допустимые конструкции и ошибки варианта 8."""

    def test_numbers(self):
        """Сохраняется точная запись десятичного числа."""
        for text in (".5", "0.0", "125.300"):
            self.assertEqual(parse_config(text), text)

    def test_comments(self):
        """Комментарии между значениями не меняют результат."""
        text = "[1.0, -- число\n <# строка\nстрока #> 2.0 <# ещё #>]"
        self.assertEqual(parse_config(text), ["1.0", "2.0"])

    def test_arrays(self):
        """Массивы могут содержать один элемент и вложенные массивы."""
        result = parse_config("[1.0, [[2.0], 3.0]]")
        self.assertEqual(result, ["1.0", [["2.0"], "3.0"]])

    def test_constants(self):
        """Ссылки работают в объявлениях и вложенных массивах."""
        text = "var _x1 5.0; var A [!{_x1}]; var Copy !{A}; [!{Copy}, !{A}]"
        self.assertEqual(parse_config(text), [["5.0"], ["5.0"]])

    def test_invalid_syntax(self):
        """Некорректные числа, имена и разделители отвергаются."""
        cases = (
            "5", "5.", "-5.0", "5,7", "var a 1.0; 2.0", "var 1A .2; .3",
            "var A-B .1; .2", "var A 1.0 !{A}", "!{A", "[1.0,]", "[1.0",
            "[1.0 2.0]", "<# текст", "[]", "", "1.0 2.0", "var A 1.0;",
        )
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(UnexpectedInput):
                    parse_config(text)

    def test_unknown_name(self):
        """Константу нужно объявить до использования."""
        with self.assertRaisesRegex(ValueError, "Неизвестная константа A"):
            parse_config("[!{A}]")

    def test_duplicate_name(self):
        """Повторное объявление константы вызывает ошибку."""
        with self.assertRaisesRegex(ValueError, "Повторное имя A"):
            parse_config("var A .1; var A .2; !{A}")

    def test_xml(self):
        """Проверяет теги, вложенность и порядок значений."""
        self.assertEqual(to_xml(".5"), "<number>.5</number>")
        result = to_xml(parse_config("[1.0, [2.0]]"))
        expected = (
            "<array>\n"
            "    <number>1.0</number>\n"
            "    <array>\n"
            "        <number>2.0</number>\n"
            "    </array>\n"
            "</array>"
        )
        self.assertEqual(result, expected)


def run_program(text):
    """Запускает программу с временным входным файлом."""
    with TemporaryDirectory() as folder:
        path = Path(folder) / "input file.txt"
        path.write_text(text, encoding="utf-8")
        return subprocess.run(
            [sys.executable, "-X", "utf8", "src/main.py", "--input", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )


class CommandTests(unittest.TestCase):
    """Проверяет потоки вывода и коды завершения."""

    def test_success(self):
        """При успехе только XML попадает в стандартный вывод."""
        result = run_program("var A 2.0; !{A}")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "<number>2.0</number>")
        self.assertEqual(result.stderr, "")

    def test_error(self):
        """При ошибке программа сообщает номер строки и столбца."""
        result = run_program("-- комментарий\n[1.0, ]")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        message = "Синтаксическая ошибка: строка 2, столбец 7"
        self.assertIn(message, result.stderr)

    def test_var_separator(self):
        """После var нужен пробельный символ перед именем."""
        for text in ("varA .5; !{A}", "var_x1 .5; !{_x1}"):
            result = run_program(text)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Синтаксическая ошибка", result.stderr)
        self.assertEqual(parse_config("var\tA .5; !{A}"), ".5")
