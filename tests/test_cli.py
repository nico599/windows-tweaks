import json

from click.testing import CliRunner

from windows_tweaks import cli
from windows_tweaks.service import TweaksService


def test_query_json_and_human_output(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path, registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    runner = CliRunner()
    result = runner.invoke(cli.main, ["query", "--config", str(config), "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["registry"]["results"][0]["values"][1]["exists"] is False
    result = runner.invoke(cli.main, ["query", "--config", str(config)])
    assert result.exit_code == 0, result.output
    assert "test" in result.output and "pending" in result.output and "Existing" in result.output


def test_cli_confirmation_and_failure_exit(config, registry, monkeypatch, tmp_path):
    class Apps:
        def list(self):
            return [{"name": "Microsoft.BingNews"}]

        def remove(self, name):
            raise AssertionError("App removal should not run")

    service = TweaksService(config, tmp_path, registry=registry, appx=Apps())
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    declined = runner.invoke(cli.main, ["apply"], input="n\n")
    assert declined.exit_code != 0
    assert "not backed up" in declined.output
    assert "Microsoft.BingNews" in declined.output and "test" in declined.output
    assert not registry.writes
    no_confirmation = runner.invoke(cli.main, ["apply", "--json"])
    assert no_confirmation.exit_code != 0 and "--yes" in no_confirmation.output
    registry.write_error = "access denied"
    failed = runner.invoke(cli.main, ["apply", "--yes", "--json"])
    assert failed.exit_code != 0 and "access denied" in failed.output
    assert json.loads(failed.output)["appx"]["results"][0]["status"] == "skipped"


def test_combined_apply_json_and_dry_run(config, registry, monkeypatch, tmp_path):
    class Apps:
        def __init__(self):
            self.removed = []

        def list(self):
            return [{"name": "Microsoft.BingNews"}]

        def remove(self, name):
            assert registry.writes
            self.removed.append(name)

    backend = Apps()
    service = TweaksService(config, tmp_path, registry=registry, appx=backend)
    service.save_preferences(service.profile(selected_tweak_ids=["test"], selected_appx_names=["Microsoft.BingNews"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: service)
    runner = CliRunner()
    preview = runner.invoke(cli.main, ["apply", "--dry-run", "--json"])
    assert preview.exit_code == 0, preview.output
    data = json.loads(preview.output)
    assert data["dry_run"] and data["registry"]["results"][0]["status"] == "pending"
    assert data["appx"]["results"][0]["status"] == "pending"
    assert not registry.writes and not backend.removed

    applied = runner.invoke(cli.main, ["apply", "--yes", "--json"])
    assert applied.exit_code == 0, applied.output
    data = json.loads(applied.output)
    assert data["registry"]["backup_path"] and data["appx"]["results"][0]["status"] == "removed"
    assert backend.removed == ["Microsoft.BingNews"]


def test_profile_file_and_invalid_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("WT_STATE_DIR", str(tmp_path / "state"))
    service = TweaksService()
    service.save_preferences(service.profile())
    runner = CliRunner()
    path = tmp_path / "profile.json"
    result = runner.invoke(cli.main, ["profile", "--output", str(path), "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output)["selected_tweak_ids"] == json.loads(path.read_text())["selected_tweak_ids"]
    path.write_text(json.dumps({"selected_tweak_ids": ["unknown"]}), encoding="utf-8")
    result = runner.invoke(cli.main, ["apply", "--dry-run", "--profile", str(path), "--json"])
    assert result.exit_code != 0 and "Unknown tweak" in result.output


def test_dry_run_does_not_need_admin(config, registry, tmp_path, monkeypatch):
    instance = TweaksService(config, tmp_path, registry=registry)
    instance.save_preferences(instance.profile(selected_tweak_ids=["test"]))
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    monkeypatch.setattr(cli, "_require_admin", lambda: (_ for _ in ()).throw(AssertionError("unexpected admin check")))
    result = CliRunner().invoke(cli.main, ["apply", "--dry-run", "--config", str(config), "--json"])
    assert result.exit_code == 0, result.output
    assert not registry.writes


def test_noninteractive_apply_requires_setup_without_changes(config, registry, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "TweaksService", lambda path=None: TweaksService(path, tmp_path, registry=registry))
    result = CliRunner().invoke(cli.main, ["apply", "--json"])
    assert result.exit_code != 0 and "wintweaks setup" in result.output
    assert not registry.writes


def test_appx_table_includes_description(monkeypatch):
    class Service:
        def list_appx(self, category):
            return {"packages": [{"name": "Example.App", "description": "Example application",
                                  "classification": "candidate"}]}
    monkeypatch.setattr(cli, "TweaksService", Service)
    result = CliRunner().invoke(cli.main, ["appx", "list"])
    assert result.exit_code == 0, result.output
    assert "Example application" in result.output
