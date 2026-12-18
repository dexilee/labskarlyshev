import json
import os
from pathlib import Path
import xml.etree.ElementTree as ET


def load_json_files(folder):
    root = Path(folder)
    result = {}

    def visit(directory):
        for path in sorted(directory.iterdir()):
            if path.is_symlink() or (os.name == "nt" and path.is_junction()):
                continue
            if path.is_dir():
                visit(path)
            elif path.is_file() and path.suffix.lower() == ".json":
                key = path.relative_to(root).as_posix()
                try:
                    with path.open(encoding="utf-8-sig") as file:
                        result[key] = json.load(file)
                except (ValueError, OSError) as error:
                    print(f"Не удалось прочитать {key}: {error}")

    if not root.is_symlink() and not (os.name == "nt" and root.is_junction()):
        visit(root)
    return result


def xml_safe(text):
    return all(c in "\t\r\n" or 32 <= ord(c) <= 0xD7FF or 0xE000 <= ord(c) <= 0xFFFD
               or 0x10000 <= ord(c) <= 0x10FFFF for c in text)


def make_value(data):
    node = ET.Element("value")
    if isinstance(data, dict):
        node.set("type", "object")
        for key, value in data.items():
            entry = ET.SubElement(node, "entry", key=key)
            if not xml_safe(key):
                entry.set("key", json.dumps(key, ensure_ascii=True))
                entry.set("key-format", "json")
            entry.append(make_value(value))
    elif isinstance(data, list):
        node.set("type", "array")
        for value in data:
            ET.SubElement(node, "item").append(make_value(value))
    elif data is None:
        node.set("type", "null")
    elif isinstance(data, bool):
        node.set("type", "boolean")
        node.text = "true" if data else "false"
    elif isinstance(data, str):
        node.set("type", "string")
        if xml_safe(data):
            node.text = data
        else:
            # Управляющий символ вроде U+0000 нельзя вставить даже XML-ссылкой.
            node.set("format", "json")
            node.text = json.dumps(data, ensure_ascii=True)
    else:
        node.set("type", "number")
        node.text = json.dumps(data, allow_nan=False)
    return node


def json_to_xml(json_text):
    try:
        data = json.loads(json_text)
        root = make_value(data)
    except ValueError as error:
        raise ValueError(f"Некорректный JSON: {error}") from error
    return ET.tostring(root, encoding="unicode").replace("\r", "&#13;")


def read_value(node):
    if node.tag != "value" or "type" not in node.attrib:
        raise ValueError("Ожидался элемент value с атрибутом type.")
    kind = node.get("type")
    text = node.text or ""
    if kind == "string" and node.attrib == {"type": "string", "format": "json"} and not len(node):
        decoded = json.loads(text)
        if isinstance(decoded, str):
            return decoded
        raise ValueError("Ожидалась строка JSON.")
    if set(node.attrib) != {"type"}:
        raise ValueError("Неизвестный атрибут value.")
    if kind in ("object", "array"):
        if text.strip():
            raise ValueError("Лишний текст внутри контейнера.")
        result = {} if kind == "object" else []
        for child in node:
            if len(child) != 1 or any((s or "").strip() for s in (child.text, child.tail, child[0].tail)):
                raise ValueError("В entry/item должен быть один элемент value.")
            if kind == "object" and child.tag == "entry" and set(child.attrib) in ({"key"}, {"key", "key-format"}):
                key = child.attrib["key"]
                if "key-format" in child.attrib and child.get("key-format") != "json":
                    raise ValueError("Неверный формат ключа.")
                if child.get("key-format") == "json":
                    key = json.loads(key)
                    if not isinstance(key, str):
                        raise ValueError("Ключ объекта должен быть строкой.")
                if key in result:
                    raise ValueError(f"Повторяется ключ: {key}.")
                result[key] = read_value(child[0])
            elif kind == "array" and child.tag == "item" and not child.attrib:
                result.append(read_value(child[0]))
            else:
                raise ValueError("Неверная обёртка entry/item.")
        return result
    if len(node):
        raise ValueError("У простого значения не должно быть вложенных элементов.")
    if kind == "null" and not text.strip():
        return None
    if kind == "string":
        return text
    if kind == "boolean" and text in ("true", "false"):
        return text == "true"
    if kind == "number":
        value = json.loads(text)
        if type(value) in (int, float):
            return value
    raise ValueError(f"Неизвестный тип или неверное значение для {kind!r}.")


def xml_to_json(xml_text):
    try:
        root = ET.fromstring(xml_text)
        return json.dumps(read_value(root), ensure_ascii=False, allow_nan=False)
    except (ET.ParseError, ValueError) as error:
        raise ValueError(f"Некорректный XML: {error}") from error


def main():
    command = input("Режим (scan / json / xml): ").strip().lower()
    try:
        if command == "scan":
            data = load_json_files(input("Папка: ").strip())
            print(json.dumps(data, ensure_ascii=False, indent=2))
        elif command == "json":
            print(json_to_xml(input("JSON: ")))
        elif command == "xml":
            print(xml_to_json(input("XML: ")))
        else:
            print("Нет такого режима.")
    except (OSError, ValueError) as error:
        print(error)


if __name__ == "__main__":
    main()
