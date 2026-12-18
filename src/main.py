"""Запуск преобразования из командной строки."""

import argparse
import sys
from pathlib import Path

from lark.exceptions import UnexpectedInput

from config_parser import parse_config
from converter import to_xml


def main():
    """Читает файл и выводит XML либо сообщение об ошибке."""
    parser = argparse.ArgumentParser(description="Перевод конфигурации в XML")
    parser.add_argument("--input", type=Path, required=True, help="Файл UTF-8")
    args = parser.parse_args()

    try:
        text = args.input.read_text(encoding="utf-8-sig")
        value = parse_config(text)
    except UnexpectedInput as error:
        print(
            f"Синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}",
            file=sys.stderr,
        )
        return 1
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1

    print(to_xml(value))
    return 0


if __name__ == "__main__":
    sys.exit(main())
