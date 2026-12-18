import os
import subprocess
import json
import xml.etree.ElementTree as ET

import pytest

from json_tools import json_to_xml, load_json_files, xml_to_json


def test_scan(tmp_path, capsys):
    (tmp_path / "archive").mkdir()
    (tmp_path / "archive" / "data.json").write_text("[42]", encoding="utf-8")
    (tmp_path / "data.json").write_text("null", encoding="utf-8")
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("42", encoding="utf-8")
    assert load_json_files(tmp_path) == {"archive/data.json": [42], "data.json": None}
    assert "bad.json" in capsys.readouterr().out


def test_empty(tmp_path):
    assert load_json_files(tmp_path) == {}


@pytest.mark.skipif(os.name != "nt", reason="Junction относится к Windows")
def test_skip_windows_junction(tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    # В отличие от symlink, junction обычно не требует прав администратора.
    subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "cycle"), str(root)],
                   check=True, capture_output=True)
    assert load_json_files(root) == {}
    assert load_json_files(root / "cycle") == {}


def test_skip_links(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "outside.json"
    target.write_text("42", encoding="utf-8")
    try:
        (root / "link.json").symlink_to(target)
        (root / "cycle").symlink_to(root, target_is_directory=True)
    except OSError:
        pytest.skip("ОС не разрешает создавать символические ссылки")
    assert load_json_files(root) == {}
    assert load_json_files(root / "cycle") == {}


@pytest.mark.parametrize("data", [
    {"name": "Анна", "scores": [5, 4], "active": True}, None, False, 0, -2.5,
    "", "  ", "<&>\r\n", [], {}, [{"": []}, {}, [1, False, None]], {"<&\"": "Ёж"}, {"\x00": "\x01"},
])
def test_round_trip(data):
    xml = json_to_xml(json.dumps(data, ensure_ascii=False))
    result = json.loads(xml_to_json(xml))
    assert result == data
    assert type(result) is type(data)


def test_format():
    root = ET.fromstring(json_to_xml('{"scores": [true, 5, "5", null]}'))
    assert root.tag == "value" and root.get("type") == "object"
    array = root.find("./entry[@key='scores']/value[@type='array']")
    assert [n.get("type") for n in array.findall("item/value")] == ["boolean", "number", "string", "null"]


@pytest.mark.parametrize("text", ["{", "NaN", "Infinity"])
def test_bad_json(text):
    with pytest.raises(ValueError, match="Некорректный JSON"):
        json_to_xml(text)


@pytest.mark.parametrize("xml", [
    "<", "<wrong/>", '<value type="array"><item/></value>',
    '<value type="boolean">да</value>', '<value type="number">true</value>',
])
def test_bad_xml(xml):
    with pytest.raises(ValueError, match="Некорректный XML"):
        xml_to_json(xml)
