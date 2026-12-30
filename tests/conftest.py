import pytest
import yaml


@pytest.fixture
def definitions():
    return [
        {"id": "test", "description": "Test", "category": "privacy", "hive": "HKEY_CURRENT_USER",
         "subkey": "Software\\Example", "values": [
             {"name": "Existing", "value": 1, "type": "REG_DWORD"},
             {"name": "New", "value": "new", "type": "REG_SZ"},
         ]},
        {"id": "disabled", "description": "Disabled", "category": "privacy",
         "hive": "HKEY_CURRENT_USER", "subkey": "Software\\Example", "disabled": True,
         "values": [{"name": "Invalid", "value": "invalid", "type": "REG_MULTI_SZ"}]},
    ]


@pytest.fixture
def config(tmp_path, definitions):
    path = tmp_path / "tweaks.yaml"
    path.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    return path


@pytest.fixture
def appx_patterns(tmp_path, monkeypatch):
    from windows_tweaks import service

    original = service._data_file
    path = tmp_path / "appx-patterns.yaml"
    path.write_text(yaml.safe_dump({
        "recommendations": [{"pattern": "king.com.CandyCrush*", "description": "Candy Crush"}],
        "review": [
            {"pattern": "Microsoft.Bing*", "description": "Bing"},
            {"pattern": "Microsoft.Todos*", "description": "To Do"},
            {"pattern": "Microsoft.MicrosoftOfficeHub*", "description": "Office Hub"},
        ],
    }), encoding="utf-8")
    monkeypatch.setattr(service, "_data_file",
                        lambda name: path if name == "appx-safe-removal.yaml" else original(name))


class FakeRegistry:
    def __init__(self):
        self.store = {("HKEY_CURRENT_USER", "Software\\Example", "Existing"): (b"\x00\xff", 3)}
        self.writes = []
        self.read_error = None
        self.write_error = None

    def read(self, hive, subkey, name):
        if self.read_error:
            raise OSError(self.read_error)
        item = self.store.get((hive, subkey, name))
        return (True, *item) if item else (False, None, None)

    def write(self, hive, subkey, name, data, kind):
        if self.write_error:
            raise OSError(self.write_error)
        self.writes.append((hive, subkey, name, data, kind))
        self.store[(hive, subkey, name)] = (data, kind)

    def delete(self, hive, subkey, name):
        self.writes.append((hive, subkey, name, None, None))
        self.store.pop((hive, subkey, name), None)


@pytest.fixture
def registry():
    return FakeRegistry()
