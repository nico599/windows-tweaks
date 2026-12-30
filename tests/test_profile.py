"""Tests for profile preference routing."""

from windows_tweaks.profile import ProfileGenerator


def test_profile_routes_onedrive_preference():
    generator = ProfileGenerator()
    generator.preferences.use_onedrive = False

    profile = generator.generate_profile()

    assert "privacy_onedrive_backup" in profile.selected_tweak_ids


def test_profile_routes_domain_and_aggressive_preferences():
    generator = ProfileGenerator()
    generator.preferences.domain_joined = True
    generator.preferences.aggressive_mode = True

    profile = generator.generate_profile()

    assert "security_kerberos_encryption_types" in profile.selected_tweak_ids
    assert "security_no_autorun" in profile.selected_tweak_ids


def test_profile_deduplicates_selected_tweaks():
    generator = ProfileGenerator()
    generator.preferences.use_copilot = False

    profile = generator.generate_profile()

    assert len(profile.selected_tweak_ids) == len(set(profile.selected_tweak_ids))
