"""Разбор учебного языка варианта 8."""

from pathlib import Path

from lark import Lark

GRAMMAR = Path(__file__).with_name("grammar.lark")
PARSER = Lark(GRAMMAR.read_text(encoding="utf-8"), parser="lalr")


def get_value(node, constants):
    """Возвращает запись числа или список с подставленными значениями."""
    if node.data == "number":
        return str(node.children[0])

    if node.data == "reference":
        name = node.children[0]
        if name not in constants:
            message = f"Неизвестная константа {name}, строка {name.line}"
            raise ValueError(message)
        return constants[name]

    values = []
    for child in node.children:
        values.append(get_value(child, constants))
    return values


def parse_config(text):
    """Разбирает объявления по порядку и возвращает итоговое значение."""
    tree = PARSER.parse(text)
    constants = {}
    for declaration in tree.children[:-1]:
        name, value = declaration.children
        if name in constants:
            raise ValueError(f"Повторное имя {name}, строка {name.line}")
        constants[name] = get_value(value, constants)

    return get_value(tree.children[-1], constants)
