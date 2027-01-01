import json
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from windows_tweaks import cli
from windows_tweaks.service import (
    PREFERENCES,
    TweaksService,
    _protected_tweak,
    operation_has_failures,
    preference_from_answer,
    preference_to_answer,
)


@pytest.fixture(autouse=True)
def isolated_home(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")


class Packages:
    def __init__(self):
        self.removed = []
        self.packages = [
            {"name": "Microsoft.MicrosoftOfficeHub"},
            {"name": "Microsoft.BingNews"},
            {"name": "Microsoft.Todos"},
            {"name": "Microsoft.WindowsStore"},
        ]

    def list(self):
        return self.packages

    def remove(self, name):
        self.removed.append(name)


@pytest.mark.parametrize("key", PREFERENCES)
@pytest.mark.parametrize("answer", (True, False))
def test_preference_prompt_conversion_is_centralized(key, answer):
    preference = preference_from_answer(key, answer)
    assert preference_to_answer(key, preference) is answer
    if key != "use_windows_update":
        assert preference is answer
    else:
        assert preference is not answer


def test_operation_failure_detection_covers_result_and_manifest_errors():
    assert operation_has_failures({
        "registry": {"results": [{"status": "failed"}]},
    })
    assert operation_has_failures({
        "appx": {"results": [], "packages": [{"manifest_error": "unavailable"}]},
    })
    assert not operation_has_failures({
        "registry": {"results": [{"status": "pending"}]},
        "appx": {"packages": [{"manifest_error": ""}]},
    })


def test_choice_groups_reject_competing_tweaks(config, registry, tmp_path):
    definitions = yaml.safe_load(config.read_text())["tweaks"]
    for item in definitions:
        if item["id"] == "test":
            item.setdefault("choice_group", "example-choice")
    definitions.append({
        **definitions[0],
        "id": "other",
        "description": "Other choice",
        "choice_group": "example-choice",
    })
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    with pytest.raises(ValueError, match="Conflicting choices"):
        service.save_preferences(
            service.profile(selected_tweak_ids=["test", "other"])
        )


def test_new_review_tweaks_are_not_selected_by_setup_defaults(config, registry, tmp_path):
    definitions = yaml.safe_load(config.read_text())["tweaks"]
    definitions.append({
        **definitions[0],
        "id": "review_choice",
        "description": "Review-only choice",
        "default_selected": False,
        "risk": "caution",
        "confidence": "documented",
        "min_build": 22000,
        "requires_reboot": True,
    })
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    item = next(item for item in service.list_tweaks()["tweaks"] if item["id"] == "review_choice")
    assert item["risk"] == "caution"
    assert item["confidence"] == "documented"
    assert item["default_selected"] is False
    assert item["requires_reboot"] is True
    assert item["min_build"] == 22000


def test_build_gates_reject_unsupported_selected_tweak(
    config, registry, tmp_path, monkeypatch
):
    definitions = yaml.safe_load(config.read_text())["tweaks"]
    definitions[0]["min_build"] = 24000
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr("windows_tweaks.service.current_windows_build", lambda: 22000)
    with pytest.raises(ValueError, match="not supported"):
        service.query()


def test_tweak_compatibility_explains_user_preference(config, registry, tmp_path, monkeypatch):
    definitions = yaml.safe_load(config.read_text())["tweaks"]
    definitions[0].update({
        "id": "perf_search_service",
        "subkey": "SYSTEM\\CurrentControlSet\\Services\\WSearch",
    })
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr("windows_tweaks.service.current_windows_build", lambda: 26100)
    tweak = next(
        item for item in service.list_tweaks({
            **PREFERENCES,
            "use_windows_search": True,
        })["tweaks"]
        if item["id"] == "perf_search_service"
    )
    assert tweak["compatibility"]["state"] == "not_applicable"
    assert tweak["compatibility"]["source"] == "user_preference"
    assert "use_windows_search" in tweak["compatibility"]["conflicts"]


@pytest.mark.parametrize(
    ("field", "required", "probe", "detected", "state"),
    [
        (
            "requires_components",
            "Hyper-V",
            "get_windows_components",
            [],
            "component_absent",
        ),
        (
            "requires_services",
            "Spooler",
            "get_installed_services",
            [],
            "service_absent",
        ),
        (
            "requires_hardware",
            "hyper_v",
            "get_hardware_capabilities",
            {},
            "hardware_absent",
        ),
        (
            "requires_edition",
            "Enterprise",
            "get_windows_edition",
            "Windows 11 Pro",
            "not_applicable",
        ),
        (
            "requires_policy_keys",
            "Microsoft",
            "get_policy_keys",
            [],
            "policy_absent",
        ),
    ],
)
def test_tweak_compatibility_reports_missing_system_requirements(
    config, registry, tmp_path, monkeypatch, field, required, probe, detected, state
):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr(f"windows_tweaks.service.{probe}", lambda: detected)

    result = service._tweak_compatibility(
        {
            "id": "test",
            "subkey": "Software\\Example",
            "values": [],
            field: required if field == "requires_edition" else [required],
        },
        PREFERENCES,
        26100,
    )

    assert result["state"] == state
    assert required in result["reason"]


def test_tweak_compatibility_accepts_case_insensitive_system_requirements(
    config, registry, tmp_path, monkeypatch
):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr("windows_tweaks.service.get_windows_components", lambda: ["Hyper-V"])
    monkeypatch.setattr("windows_tweaks.service.get_installed_services", lambda: ["Spooler"])
    monkeypatch.setattr(
        "windows_tweaks.service.get_hardware_capabilities",
        lambda: {"hyper_v": True},
    )
    monkeypatch.setattr(
        "windows_tweaks.service.get_windows_edition",
        lambda: "Microsoft Windows 11 Pro",
    )
    monkeypatch.setattr("windows_tweaks.service.get_policy_keys", lambda: ["Microsoft"])

    result = service._tweak_compatibility(
        {
            "id": "test",
            "subkey": "Software\\Example",
            "values": [],
            "requires_components": ["hyper-v"],
            "requires_services": ["SPOOLER"],
            "requires_hardware": ["HYPER_V"],
            "requires_edition": "pro",
            "requires_policy_keys": ["microsoft"],
            "confidence": "verified",
        },
        PREFERENCES,
        26100,
    )

    assert result["state"] == "supported"


def test_tweak_compatibility_checks_requirements_before_review_warning(
    config, registry, tmp_path, monkeypatch
):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr("windows_tweaks.service.get_windows_components", lambda: [])

    result = service._tweak_compatibility(
        {
            "id": "test",
            "subkey": "Software\\Example",
            "values": [],
            "requires_components": ["Hyper-V"],
            "confidence": "review",
        },
        PREFERENCES,
        26100,
    )

    assert result["state"] == "component_absent"


def test_appx_decisions_are_persistent_exclusive_and_do_not_remove(config, registry, tmp_path, appx_patterns):
    backend = Packages()
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    service.save_preferences(service.profile())
    service.decide_appx(["Microsoft.BingNews"], "recommend")
    item = next(item for item in service.list_appx()["packages"] if item["name"] == "Microsoft.BingNews")
    assert item["classification"] == "recommended" and item["recommendation_sources"] == ["user"]
    assert not item["selected_for_removal"]
    service.decide_appx(["Microsoft.BingNews"], "select")
    choices = service.decide_appx(["microsoft.bingnews"], "protect")
    assert choices["selected_appx_names"] == [] and choices["appx_safe_to_remove_names"] == []
    assert choices["appx_protected_names"] == ["microsoft.bingnews"]
    with pytest.raises(ValueError, match="protected"):
        service.decide_appx(["Microsoft.BingNews", "Microsoft.Todos"], "select")
    assert service.preferences() == choices and not backend.removed
    with pytest.raises(ValueError, match="protected"):
        service.apply([], appx_names=["Microsoft.BingNews"])
    assert not backend.removed
    with pytest.raises(ValueError, match="protected"):
        service.decide_appx(["Microsoft.WindowsStore"], "recommend")
    with pytest.raises(ValueError, match="exact"):
        service.decide_appx(["Microsoft.*"], "protect")
    service.decide_appx(["MICROSOFT.BINGNEWS"], "unprotect")
    assert next(item for item in service.list_appx()["packages"]
                if item["name"] == "Microsoft.BingNews")["classification"] == "candidate"


def test_registry_decisions_validate_preview_apply_and_restore(config, registry, tmp_path):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    service.select_registry(["test"], True)
    service.set_registry_value("test", "Existing", 7)
    assert service.query()["registry"]["results"][0]["values"][0]["desired"] == 7
    assert not registry.writes
    with pytest.raises(ValueError, match="invalid data"):
        service.set_registry_value("test", "Existing", "not a number")
    with pytest.raises(ValueError, match="Unknown"):
        service.set_registry_value("test", "unknown", 1)
    result = service.apply()
    assert registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] == (7, 4)
    service.restore(Path(result["registry"]["backup_path"]))
    assert registry.store[("HKEY_CURRENT_USER", "Software\\Example", "Existing")] == (b"\x00\xff", 3)
    service.set_registry_value("test", "Existing", reset=True)
    assert service.query()["registry"]["results"][0]["values"][0]["desired"] == 1
    service.select_registry(["test"], False)
    assert service.query()["registry"]["results"] == []


def test_registry_inspection_exposes_sourced_choices_and_overrides(registry, tmp_path):
    service = TweaksService(state_dir=tmp_path, registry=registry)
    service.save_preferences(service.profile({"use_windows_update": False}))
    item = next(item for item in service.query(all_registry=True)["registry"]["results"]
                if item["id"] == "perf_update_autodownload")
    value = item["values"][0]
    assert value["source"].startswith("https://learn.microsoft.com/")
    assert {option["value"] for option in value["options"]} == {2, 3, 4}
    service.set_registry_value("perf_update_autodownload", "AUOptions", 2)
    value = next(item for item in service.query(all_registry=True)["registry"]["results"]
                 if item["id"] == "perf_update_autodownload")["values"][0]
    assert value["desired"] == 2 and not registry.writes


def test_rerunning_cli_setup_preserves_personal_decisions(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry, appx=Packages())
    service.save_preferences(service.profile())
    service.set_registry_value("test", "Existing", 8)
    service.decide_appx(["Microsoft.BingNews"], "protect")
    service.decide_appx(["Microsoft.Todos"], "recommend")
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["setup"], input="\n" * len(PREFERENCES) + "n\ny\n")
    assert result.exit_code == 0, result.output
    choices = service.preferences()
    assert choices["registry_overrides"] == [{"tweak_id": "test", "name": "Existing", "value": 8}]
    assert choices["appx_protected_names"] == ["Microsoft.BingNews"]
    assert choices["appx_safe_to_remove_names"] == ["Microsoft.Todos"]
    assert not registry.writes


def test_decision_cli_supports_bulk_and_json(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path / "state", registry=registry, appx=Packages())
    instance.save_preferences(instance.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    runner = CliRunner()
    result = runner.invoke(cli.main, ["decisions", "registry", "select", "test", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["selected_tweak_ids"] == ["test"]
    result = runner.invoke(cli.main, ["decisions", "value", "test", "Existing", "--value", "8", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["registry_overrides"][0]["value"] == 8
    result = runner.invoke(cli.main, ["decisions", "appx", "protect", "Microsoft.BingNews", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["appx_protected_names"] == ["Microsoft.BingNews"]
    assert not registry.writes


def test_scoped_apply_only_changes_requested_items(config, registry, tmp_path, monkeypatch):
    backend = Packages()
    instance = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    runner = CliRunner()
    preview = runner.invoke(cli.main, ["apply", "--app", "Microsoft.Todos", "--dry-run", "--output", "json"])
    assert preview.exit_code == 0, preview.output
    data = json.loads(preview.output)
    assert data["registry"]["results"] == []
    assert [item["name"] for item in data["appx"]["results"]] == ["Microsoft.Todos"]
    result = runner.invoke(cli.main, ["apply", "--app", "Microsoft.Todos", "--yes", "--output", "json"])
    assert result.exit_code == 0, result.output
    assert backend.removed == ["Microsoft.Todos"] and not registry.writes
    assert instance.preferences()["selected_appx_names"] == ["Microsoft.BingNews"]


def test_unconfigured_mutations_fail_before_writes(config, registry, tmp_path):
    packages = Packages()
    service = TweaksService(config, tmp_path, registry=registry, appx=packages)
    with pytest.raises(ValueError, match="First-run setup"):
        service.apply(["test"])
    with pytest.raises(ValueError, match="First-run setup"):
        service.query()
    assert not registry.writes
    assert not packages.removed
    assert service.preferences() is None


def test_default_choices_preserve_everything_and_persist(config, registry, tmp_path):
    service = TweaksService(config, tmp_path, registry=registry, appx=Packages())
    choices = service.profile()
    assert all(choices["preferences"].values())
    assert choices["selected_tweak_ids"] == []
    assert choices["selected_appx_names"] == []
    service.save_preferences(choices)

    reloaded = TweaksService(config, tmp_path, registry=registry, appx=Packages())
    assert reloaded.preferences() == choices
    assert reloaded.query()["registry"]["results"] == []
    assert reloaded.apply()["registry"]["backup_path"] is None
    assert reloaded.apply()["appx"]["results"] == []
    assert not registry.writes


@pytest.mark.parametrize("tweak", [
    "privacy_onedrive_backup", "privacy_search_indexing", "perf_search_service",
    "perf_update_autodownload", "privacy_teams_autostart", "privacy_copilot",
])
def test_preferences_block_conflicting_registry_changes(tweak, registry, tmp_path):
    service = TweaksService(state_dir=tmp_path, registry=registry)
    service.save_preferences(service.profile())
    with pytest.raises(ValueError, match="conflicts with preferences"):
        service.apply([tweak])
    assert not registry.writes
    assert service.list_backups()["backups"] == []


def test_office_and_onedrive_are_protected_until_user_changes_preferences(tmp_path, registry):
    backend = Packages()
    backend.packages.append({"name": "Microsoft.OneDriveSync"})
    service = TweaksService(state_dir=tmp_path, registry=registry, appx=backend)
    service.save_preferences(service.profile())
    listed = {item["name"]: item for item in service.list_appx()["packages"]}
    assert listed["Microsoft.MicrosoftOfficeHub"]["protected_by"] == "preference"
    assert listed["Microsoft.OneDriveSync"]["protected_by"] == "preference"
    with pytest.raises(ValueError, match="protected"):
        service.profile(selected_appx_names=["Microsoft.MicrosoftOfficeHub"])
    assert not backend.removed

    choices = service.profile(
        {"use_office_365": False, "use_onedrive": False},
        ["privacy_onedrive_backup"], ["Microsoft.MicrosoftOfficeHub"],
    )
    service.save_preferences(choices)
    assert service.query()["registry"]["results"][0]["id"] == "privacy_onedrive_backup"
    result = service.apply()
    assert result["appx"]["results"] == [{"name": "Microsoft.MicrosoftOfficeHub", "status": "removed"}]
    assert backend.removed == ["Microsoft.MicrosoftOfficeHub"]


@pytest.mark.parametrize(("subkey", "preference"), [
    ("Software\\Microsoft\\OneDrive", "use_onedrive"),
    ("Software\\Policies\\Microsoft\\Office\\16.0", "use_office_365"),
    ("System\\CurrentControlSet\\Services\\WSearch", "use_windows_search"),
    ("Software\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU", "use_windows_update"),
])
def test_custom_registry_path_cannot_bypass_keep_preference(config, definitions, registry, tmp_path,
                                                           subkey, preference):
    definitions[0]["subkey"] = subkey
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path, registry=registry)
    service.save_preferences(service.profile())
    with pytest.raises(ValueError, match=preference):
        service.apply(["test"])
    assert not registry.writes


def test_invalid_or_conflicting_preferences_fail_closed(tmp_path, registry):
    service = TweaksService(state_dir=tmp_path, registry=registry)
    service.save_preferences(service.profile({"use_office_365": False},
                                             selected_appx_names=["Microsoft.MicrosoftOfficeHub"]))
    previous = service.preferences()
    conflicting = {**previous, "preferences": {**previous["preferences"], "use_office_365": True}}
    with pytest.raises(ValueError, match="protected"):
        service.save_preferences(conflicting)
    assert service.preferences() == previous

    (tmp_path / "preferences.json").write_text(json.dumps({"version": 1}), encoding="utf-8")
    with pytest.raises(ValueError, match="incomplete"):
        service.apply()
    assert not registry.writes


def test_first_run_setup_selects_registry_defaults_and_approved_apps(config, registry, tmp_path, monkeypatch, appx_patterns):
    backend = Packages()
    instance = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    answers = "\n" * len(PREFERENCES) + "y\ny\ny\nn\ny\n"
    result = CliRunner().invoke(cli.main, ["setup"], input=answers)
    assert result.exit_code == 0, result.output
    assert "Microsoft 365 / Office" in result.output and "OneDrive" in result.output
    assert "Review individual registry changes now?" not in result.output
    assert "Registry defaults selected: 1" in result.output
    assert "No registry settings or apps were changed" in result.output
    choices = instance.preferences()
    assert choices["selected_tweak_ids"] == ["test"]
    assert choices["selected_appx_names"] == ["Microsoft.BingNews"]
    assert choices["preferences"]["use_office_365"]
    assert not registry.writes and not backend.removed


@pytest.mark.parametrize(("answer", "selected"), [("", False), ("n", True)])
def test_setup_registry_defaults_respect_preferences_and_disabled_tweaks(
    config, definitions, registry, tmp_path, monkeypatch, answer, selected
):
    definitions.append({
        "id": "privacy_onedrive_backup", "description": "OneDrive", "category": "privacy",
        "hive": "HKEY_CURRENT_USER", "subkey": "Software\\OneDrive",
        "values": [{"name": "Enabled", "type": "REG_DWORD", "value": 0}],
    })
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    instance = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    answers = "\n" + answer + "\n" + "\n" * (len(PREFERENCES) - 2) + "n\ny\n"
    result = CliRunner().invoke(cli.main, ["setup"], input=answers)
    assert result.exit_code == 0, result.output
    choices = instance.preferences()
    assert "test" in choices["selected_tweak_ids"]
    assert ("privacy_onedrive_backup" in choices["selected_tweak_ids"]) is selected
    assert "disabled" not in choices["selected_tweak_ids"]
    assert choices["selected_appx_names"] == []
    assert not registry.writes


def test_declining_setup_preserves_existing_choices(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    previous = service.profile()
    service.save_preferences(previous)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["setup"], input="\n" * len(PREFERENCES) + "n\nn\n")
    assert result.exit_code != 0
    assert service.preferences() == previous and not registry.writes


def test_rerunning_setup_replaces_registry_selection_only_after_confirmation(
    config, definitions, registry, tmp_path, monkeypatch
):
    definitions.append({**definitions[0], "id": "other", "subkey": "Software\\Other"})
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    service = TweaksService(config, tmp_path / "state", registry=registry)
    service.save_preferences(service.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    result = CliRunner().invoke(cli.main, ["setup"], input="\n" * len(PREFERENCES) + "n\ny\n")
    assert result.exit_code == 0, result.output
    assert "replaces your previous registry selections" in result.output
    assert service.preferences()["selected_tweak_ids"] == ["test", "other"]
    assert not registry.writes


def test_registry_defaults_require_apply_confirmation_and_backup(config, registry, tmp_path, monkeypatch):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    setup = runner.invoke(cli.main, ["setup"], input="\n" * len(PREFERENCES) + "n\ny\n")
    assert setup.exit_code == 0 and not registry.writes
    json_preview = runner.invoke(cli.main, ["apply", "--dry-run", "--output", "json"])
    yaml_preview = runner.invoke(cli.main, ["apply", "--dry-run", "--output", "yaml"])
    assert json_preview.exit_code == yaml_preview.exit_code == 0
    assert json.loads(json_preview.output) == yaml.safe_load(yaml_preview.output) == {
        **service.query(), "dry_run": True
    }
    rejected = runner.invoke(cli.main, ["apply", "--output", "yaml"])
    assert rejected.exit_code != 0 and "--execute" in rejected.output
    assert not registry.writes and service.list_backups()["backups"] == []
    applied = runner.invoke(cli.main, ["apply", "--execute", "--output", "yaml"])
    assert applied.exit_code == 0, applied.output
    assert yaml.safe_load(applied.output)["registry"]["backup_path"]
    assert registry.writes and service.list_backups()["backups"][0]["complete"]


def test_interrupted_setup_does_not_save_partial_choices(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    result = CliRunner().invoke(cli.main, ["setup"], input="")
    assert result.exit_code != 0
    assert instance.preferences() is None


def test_setup_explains_when_no_changes_are_selected(config, definitions, registry, tmp_path, monkeypatch):
    definitions[0]["disabled"] = True
    config.write_text(yaml.safe_dump({"tweaks": definitions}), encoding="utf-8")
    backend = Packages()
    backend.packages = []
    instance = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    answers = "\n" * len(PREFERENCES) + "y\nn\ny\n"
    result = CliRunner().invoke(cli.main, ["setup"], input=answers)
    assert result.exit_code == 0, result.output
    assert "No changes are selected" in result.output
    assert "These answers" in result.output and "wintweaks setup" in result.output
    assert "wintweaks setup" in result.output
    assert "selected_tweak_ids:" not in result.output
    assert not registry.writes and not backend.removed


@pytest.mark.parametrize(("previous", "answer", "expected"), [
    (True, "", True), (False, "", False), (True, "y", False), (False, "n", True),
])
def test_setup_explains_windows_update_choice_and_preserves_its_meaning(
    registry, tmp_path, monkeypatch, previous, answer, expected,
):
    service = TweaksService(state_dir=tmp_path / "state", registry=registry)
    service.save_preferences(service.profile({"use_windows_update": previous}))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    answers = "\n" * 4 + answer + "\n" + "\n" * 2 + "n\ny\n"
    result = CliRunner().invoke(cli.main, ["setup"], input=answers)
    assert result.exit_code == 0, result.output
    question = "Should Windows download updates automatically but notify you before installing them?"
    assert f"{question} {'No' if expected else 'Yes'}" in result.output
    assert "selects this tool's Windows Update registry tweaks" in result.output
    assert "No changes are applied during setup" in result.output
    choices = service.preferences()
    assert choices["preferences"]["use_windows_update"] is expected
    assert ("perf_update_autodownload" in choices["selected_tweak_ids"]) is not expected
    update = next(item for item in service.list_tweaks()["tweaks"] if item["id"] == "perf_update_autodownload")
    assert ("use_windows_update" in update["protected_by"]) is expected
    assert not registry.writes


def test_update_reboot_prevention_does_not_conflict_with_update_preference():
    service = TweaksService()
    tweak = next(
        item
        for item in service._selected(None)[0]
        if item["id"] == "perf_update_auto_reboot"
    )

    assert "use_windows_update" not in _protected_tweak(
        tweak,
        {**PREFERENCES, "use_windows_update": True},
    )


def test_first_run_apply_requires_setup_without_changes(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    result = CliRunner().invoke(cli.main, ["apply"])
    assert result.exit_code != 0
    assert "wintweaks setup" in result.output
    assert instance.preferences() is None
    assert not registry.writes
    assert instance.list_backups()["backups"] == []


def test_recommendations_only_match_installed_apps_and_respect_protection(tmp_path, appx_patterns):
    backend = Packages()
    backend.packages.extend([
        {"name": "king.com.CandyCrushSaga"},
        {"name": "KING.COM.CANDYCRUSHSODASAGA"},
        {"name": "king.com.OtherApp"},
    ])
    service = TweaksService(state_dir=tmp_path, appx=backend)
    recommended = service.list_appx("recommended")["packages"]
    assert [item["name"] for item in recommended] == [
        "king.com.CandyCrushSaga", "KING.COM.CANDYCRUSHSODASAGA",
    ]
    assert all(not item["selected_for_removal"] for item in recommended)
    assert service.list_appx("protected")["packages"][0]["name"] == "Microsoft.MicrosoftOfficeHub"
    assert not backend.removed

    local = Path.home() / ".config" / "windows-tweaks" / "appx-protected.yaml"
    local.parent.mkdir(parents=True)
    local.write_text("patterns: ['king.com.CandyCrush*']", encoding="utf-8")
    assert service.list_appx("recommended")["packages"] == []
    with pytest.raises(ValueError, match="protected"):
        service.profile(selected_appx_names=["king.com.CandyCrushSaga"])


def test_setup_selects_only_installed_recommendations_after_consent(config, registry, tmp_path, monkeypatch,
                                                                  appx_patterns):
    backend = Packages()
    backend.packages.append({"name": "king.com.CandyCrushSaga"})
    instance = TweaksService(config, tmp_path / "state", registry=registry, appx=backend)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: instance)
    answers = "\n" * len(PREFERENCES) + "y\ny\nn\ny\n"
    result = CliRunner().invoke(cli.main, ["setup"], input=answers)
    assert result.exit_code == 0, result.output
    assert "king.com.CandyCrushSaga" in result.output
    assert instance.preferences()["selected_appx_names"] == ["king.com.CandyCrushSaga"]
    assert not backend.removed
    instance.apply()
    assert backend.removed == ["king.com.CandyCrushSaga"]


@pytest.mark.parametrize(("section", "pattern"), [
    ("recommendations", "*"), ("review", "*"), ("recommendations", "Microsoft.*"),
])
def test_wildcard_app_names_and_overbroad_patterns_fail_closed(tmp_path, monkeypatch, section, pattern):
    service = TweaksService(state_dir=tmp_path, appx=Packages())
    with pytest.raises(ValueError, match="exact names"):
        service.profile(selected_appx_names=["king.com.CandyCrush*"])
    from windows_tweaks import service as module
    original = module._data_file
    invalid = tmp_path / "patterns.yaml"
    invalid.write_text(yaml.safe_dump({
        "recommendations": [], "review": [], section: [{"pattern": pattern, "description": "Everything"}],
    }), encoding="utf-8")
    monkeypatch.setattr(module, "_data_file",
                        lambda name: invalid if name == "appx-safe-removal.yaml" else original(name))
    with pytest.raises(ValueError, match="too broad"):
        service.list_appx()


def test_office_preference_overrides_matching_recommendation(tmp_path, monkeypatch):
    from windows_tweaks import service as module
    original = module._data_file
    recommendations = tmp_path / "patterns.yaml"
    recommendations.write_text(
        "recommendations: [{pattern: 'Microsoft.MicrosoftOffice*', description: Office}]\nreview: []",
        encoding="utf-8"
    )
    monkeypatch.setattr(module, "_data_file",
                        lambda name: recommendations if name == "appx-safe-removal.yaml" else original(name))
    backend = Packages()
    service = TweaksService(state_dir=tmp_path, appx=backend)
    assert service.list_appx("recommended")["packages"] == []
    office = service.list_appx("protected")["packages"][0]
    assert office["name"] == "Microsoft.MicrosoftOfficeHub"
    assert office["protected_by"] == "preference"
    assert not backend.removed


def test_review_patterns_only_match_installed_apps_without_recommending(tmp_path, monkeypatch):
    from windows_tweaks import service as module
    original = module._data_file
    patterns = tmp_path / "patterns.yaml"
    patterns.write_text(
        "recommendations: []\nreview: [{pattern: 'Microsoft.*', description: Microsoft app}]",
        encoding="utf-8",
    )
    monkeypatch.setattr(module, "_data_file",
                        lambda name: patterns if name == "appx-safe-removal.yaml" else original(name))
    backend = Packages()
    service = TweaksService(state_dir=tmp_path, appx=backend)
    candidates = service.list_appx("candidate")["packages"]
    assert {item["name"] for item in candidates} == {"Microsoft.BingNews", "Microsoft.Todos"}
    assert service.list_appx("recommended")["packages"] == []
    assert {item["name"] for item in service.list_appx("protected")["packages"]} == {
        "Microsoft.MicrosoftOfficeHub", "Microsoft.WindowsStore",
    }
    assert not backend.removed


def test_publisher_and_name_patterns_match_installed_apps_without_bypassing_protection(tmp_path, monkeypatch):
    from windows_tweaks import service as module
    original = module._data_file
    patterns = tmp_path / "patterns.yaml"
    patterns.write_text(yaml.safe_dump({
        "recommendations": [
            {"pattern": "king.com.*", "description": "King"},
            {"pattern": "Clipchamp.*", "description": "Clipchamp"},
            {"pattern": "Microsoft.*Solitaire*", "description": "Solitaire"},
            {"pattern": "Microsoft.*Store*", "description": "Store"},
        ],
        "review": [{"pattern": "Microsoft.Todos*", "description": "To Do"}],
    }), encoding="utf-8")
    monkeypatch.setattr(module, "_data_file",
                        lambda name: patterns if name == "appx-safe-removal.yaml" else original(name))
    backend = Packages()
    backend.packages.extend([
        {"name": "king.com.CandyCrushSaga"}, {"name": "king.com.BubbleWitch3Saga"},
        {"name": "Clipchamp.Clipchamp"}, {"name": "Microsoft.MicrosoftSolitaireCollection"},
        {"name": "Microsoft.TodosPlus"},
    ])
    service = TweaksService(state_dir=tmp_path, appx=backend)
    assert {item["name"] for item in service.list_appx("recommended")["packages"]} == {
        "king.com.CandyCrushSaga", "king.com.BubbleWitch3Saga", "Clipchamp.Clipchamp",
        "Microsoft.MicrosoftSolitaireCollection",
    }
    assert "Microsoft.TodosPlus" in {item["name"] for item in service.list_appx("candidate")["packages"]}
    assert "Microsoft.WindowsStore" in {item["name"] for item in service.list_appx("protected")["packages"]}
    assert not backend.removed


def test_bing_family_pattern_only_offers_installed_apps_for_review(tmp_path, appx_patterns):
    backend = Packages()
    backend.packages.extend([{"name": "microsoft.bingFinance"}, {"name": "Microsoft.Other"}])
    service = TweaksService(state_dir=tmp_path, appx=backend)
    candidates = service.list_appx("candidate")["packages"]
    assert {item["name"] for item in candidates} >= {"Microsoft.BingNews", "microsoft.bingFinance"}
    assert all(not item["selected_for_removal"] for item in candidates)
    assert service.list_appx("recommended")["packages"] == []
    assert not backend.removed


def test_setup_can_clear_previous_choices_without_querying_windows(tmp_path, monkeypatch):
    service = TweaksService(state_dir=tmp_path, appx=Packages())
    service.save_preferences(service.profile({"use_office_365": False},
                                             selected_appx_names=["Microsoft.MicrosoftOfficeHub"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    answers = "y\n" + "\n" * (len(PREFERENCES) - 1) + "y\nn\ny\n"
    result = CliRunner().invoke(cli.main, ["setup"], input=answers)
    assert result.exit_code == 0, result.output
    assert service.preferences()["preferences"]["use_office_365"] is True
    assert service.preferences()["selected_appx_names"] == []


def test_new_appx_protection_blocks_removal_but_allows_reconfiguration(tmp_path):
    backend = Packages()
    service = TweaksService(state_dir=tmp_path / "state", appx=backend)
    service.save_preferences(service.profile(selected_appx_names=["Microsoft.BingNews"]))
    local = Path.home() / ".config" / "windows-tweaks" / "appx-protected.yaml"
    local.parent.mkdir(parents=True)
    local.write_text("patterns: ['Microsoft.BingNews']", encoding="utf-8")

    assert service.preferences()["selected_appx_names"] == ["Microsoft.BingNews"]
    result = service.apply()
    assert result["appx"]["results"][0]["status"] == "failed"
    assert not backend.removed
    service.save_preferences(service.profile())
    assert service.preferences()["selected_appx_names"] == []


@pytest.mark.parametrize(("output_format", "decode"), [("json", json.loads), ("yaml", yaml.safe_load)])
def test_noninteractive_setup_requires_complete_explicit_choices(
    config, registry, tmp_path, monkeypatch, output_format, decode
):
    service = TweaksService(config, tmp_path / "state", registry=registry)
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    choices_file = tmp_path / "choices.json"
    choices_file.write_text(json.dumps({"version": 1, "preferences": {}}), encoding="utf-8")
    runner = CliRunner()
    no_file = runner.invoke(cli.main, ["setup", "--output", output_format])
    assert no_file.exit_code != 0 and "--from" in no_file.output and service.preferences() is None
    invalid = runner.invoke(cli.main, ["setup", "--from", str(choices_file), "--output", output_format])
    assert invalid.exit_code != 0 and service.preferences() is None

    choices = service.profile(selected_tweak_ids=["test"])
    choices_file.write_text(json.dumps(choices), encoding="utf-8")
    saved = runner.invoke(cli.main, ["setup", "--from", str(choices_file), "--output", output_format])
    assert saved.exit_code == 0, saved.output
    assert decode(saved.output) == choices == service.preferences()
    assert not registry.writes


def test_explicit_cli_profile_cannot_override_keep_preference(tmp_path, registry, monkeypatch):
    service = TweaksService(state_dir=tmp_path / "state", registry=registry)
    service.save_preferences(service.profile())
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    path = tmp_path / "profile.json"
    path.write_text(json.dumps({"selected_tweak_ids": ["privacy_onedrive_backup"]}), encoding="utf-8")
    result = CliRunner().invoke(cli.main, ["apply", "--profile", str(path), "--dry-run", "--output", "json"])
    assert result.exit_code != 0 and "use_onedrive" in result.output
    assert not registry.writes
