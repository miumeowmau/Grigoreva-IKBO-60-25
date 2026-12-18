"""Преобразование значений в XML."""

import xml.etree.ElementTree as ET


def make_element(value):
    """Строит XML-элемент для одного числа или массива."""
    if isinstance(value, list):
        element = ET.Element("array")
        for item in value:
            element.append(make_element(item))
    else:
        element = ET.Element("number")
        element.text = value
    return element


def to_xml(value):
    """Возвращает XML с отступами в виде строки."""
    root = make_element(value)
    ET.indent(root, space="    ")
    return ET.tostring(root, encoding="unicode")
