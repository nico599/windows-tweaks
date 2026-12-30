"""Smart profile generator for Windows Tweaks.

This module provides an interactive wizard that asks the user about their
usage patterns and generates a tailored configuration of privacy and security
tweaks. It makes broad decisions based on usage to disable associated cruft.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class UserPreferences:
    """User preferences collected during profile generation."""
    use_copilot: bool = False
    use_teams: bool = False
    use_onedrive: bool = False
    use_office_365: bool = False
    use_xbox: bool = True  # Default True - preserves Game Mode
    use_windows_search: bool = False
    use_windows_update: bool = True
    disable_all_telemetry: bool = False
    remove_bloatware: bool = True
    domain_joined: bool = False
    aggressive_mode: bool = False


@dataclass
class GeneratedProfile:
    """A generated profile containing selected tweaks."""
    name: str
    description: str
    preferences: UserPreferences
    selected_tweak_ids: List[str] = field(default_factory=list)
    excluded_tweak_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert profile to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "preferences": {
                "use_copilot": self.preferences.use_copilot,
                "use_teams": self.preferences.use_teams,
                "use_onedrive": self.preferences.use_onedrive,
                "use_office_365": self.preferences.use_office_365,
                "use_xbox": self.preferences.use_xbox,
                "use_windows_search": self.preferences.use_windows_search,
                "use_windows_update": self.preferences.use_windows_update,
                "disable_all_telemetry": self.preferences.disable_all_telemetry,
                "remove_bloatware": self.preferences.remove_bloatware,
                "domain_joined": self.preferences.domain_joined,
                "aggressive_mode": self.preferences.aggressive_mode,
            },
            "selected_tweak_ids": self.selected_tweak_ids,
            "excluded_tweak_ids": self.excluded_tweak_ids,
        }


class ProfileGenerator:
    """Generates tailored profiles based on user preferences."""

    # Mapping of preferences to tweak IDs
    TELEMETRY_TWEAKS = [
        "telemetry_disable_core",
        "telemetry_insider_feedback",
        "privacy_edge_telemetry",
        "privacy_onedrive_backup",
        "privacy_tips_tricks",
        "privacy_store_telemetry",
        "privacy_update_telemetry",
    ]

    ONEDRIVE_TWEAKS = [
        "privacy_onedrive_backup",
    ]

    COPILOT_TWEAKS = [
        "privacy_copilot",
        "privacy_widgets",
        "privacy_search_suggestions",
    ]

    TEAMS_TWEAKS = [
        "privacy_teams_autostart",
    ]

    SEARCH_TWEAKS = [
        "privacy_cortana",
        "privacy_search_indexing",
    ]

    SECURITY_TWEAKS = [
        "security_smbv1",
        "security_powershell_execution",
        "security_secure_boot",
        "security_store_app_telemetry",
        "security_store_publish_telemetry",
        "security_registry_protection",
    ]

    PERFORMANCE_TWEAKS = [
        "perf_virtual_memory",
        "perf_hibernate",
        "perf_network",
        "perf_update_autodownload",
    ]

    AGGRESSIVE_SECURITY_TWEAKS = [
        "security_no_autorun",
        "security_no_drive_type_autorun",
        "security_remote_assistance_help",
        "security_solicited_remote_assistance",
        "security_http_printing_disabled",
        "security_no_web_services",
        "security_msa_optional_disabled",
        "security_appcompat_inventory",
        "privacy_camera_access",
        "privacy_autoplay_all_drives",
    ]

    DOMAIN_SECURITY_TWEAKS = [
        "security_wdigest_disabled",
        "security_kerberos_pkinit",
        "security_kerberos_encryption_types",
        "security_netlogon_sign_seal",
        "security_netlogon_disable_pwd_change",
        "security_netlogon_max_pwd_age",
        "security_netlogon_strong_key",
        "security_lanman_ws_signature",
        "security_lanman_ws_no_plaintext",
        "security_lanman_server_signature",
        "security_restrict_anonymous_sam",
        "security_restrict_anonymous",
    ]

    def __init__(self):
        self.preferences = UserPreferences()
        self.selected_tweak_ids: List[str] = []
        self.excluded_tweak_ids: List[str] = []

    def generate_profile(
        self,
        name: str = "Custom Profile",
        description: str = "User-defined privacy and security profile",
    ) -> GeneratedProfile:
        """Generate a profile based on user preferences.

        Args:
            name: Name for the profile.
            description: Description of the profile.

        Returns:
            GeneratedProfile with selected tweaks.
        """
        # Start with all security tweaks (always enabled)
        self.selected_tweak_ids = list(self.SECURITY_TWEAKS)
        self.excluded_tweak_ids = []

        # Telemetry settings
        if self.preferences.disable_all_telemetry:
            self.selected_tweak_ids.extend(self.TELEMETRY_TWEAKS)
        else:
            self.selected_tweak_ids.append("privacy_telemetry")

        if not self.preferences.use_onedrive:
            self.selected_tweak_ids.extend(self.ONEDRIVE_TWEAKS)
        else:
            self.excluded_tweak_ids.extend(self.ONEDRIVE_TWEAKS)

        # Copilot and related features
        if not self.preferences.use_copilot:
            self.selected_tweak_ids.extend(self.COPILOT_TWEAKS)
        else:
            self.excluded_tweak_ids.extend(self.COPILOT_TWEAKS)

        # Teams
        if not self.preferences.use_teams:
            self.selected_tweak_ids.extend(self.TEAMS_TWEAKS)
        else:
            self.excluded_tweak_ids.extend(self.TEAMS_TWEAKS)

        # Windows Search
        if not self.preferences.use_windows_search:
            self.selected_tweak_ids.extend(self.SEARCH_TWEAKS)
        else:
            self.excluded_tweak_ids.extend(self.SEARCH_TWEAKS)

        # Performance tweaks
        if self.preferences.use_windows_update:
            self.selected_tweak_ids.append("perf_update_autodownload")

        if self.preferences.domain_joined:
            self.selected_tweak_ids.extend(self.DOMAIN_SECURITY_TWEAKS)

        if self.preferences.aggressive_mode:
            self.selected_tweak_ids.extend(self.AGGRESSIVE_SECURITY_TWEAKS)

        self.selected_tweak_ids = list(dict.fromkeys(self.selected_tweak_ids))
        self.excluded_tweak_ids = list(dict.fromkeys(self.excluded_tweak_ids))

        return GeneratedProfile(
            name=name,
            description=description,
            preferences=self.preferences,
            selected_tweak_ids=self.selected_tweak_ids,
            excluded_tweak_ids=self.excluded_tweak_ids,
        )

    def interactive_generate(self) -> GeneratedProfile:
        """Run an interactive wizard to generate a profile.

        Returns:
            GeneratedProfile with user-selected preferences.
        """
        import click

        self.preferences = UserPreferences()

        click.echo("\n=== Windows Tweaks Profile Generator ===\n")
        click.echo("This wizard will help you create a tailored privacy and security profile.")
        click.echo("Answer the following questions to customize your settings.\n")

        # Use Copilot?
        click.echo("1. Do you use Windows Copilot?")
        click.echo("   If no, Copilot, Widgets, and search suggestions are selected for disabling.")
        self.preferences.use_copilot = click.confirm("(Y/n)", default=True)

        # Use Teams?
        click.echo("\n2. Do you use Microsoft Teams?")
        self.preferences.use_teams = click.confirm("(Y/n)", default=True)

        # Use OneDrive?
        click.echo("\n3. Do you use OneDrive for file backup?")
        click.echo("   If no, OneDrive folder backup and related telemetry settings are selected.")
        self.preferences.use_onedrive = click.confirm("(Y/n)", default=True)

        # Use Windows Search?
        click.echo("\n4. Do you rely on Windows Search indexing?")
        self.preferences.use_windows_search = click.confirm("(Y/n)", default=False)

        # Use Windows Update?
        click.echo("\n5. Do you want automatic Windows Update downloads?")
        self.preferences.use_windows_update = click.confirm("(Y/n)", default=True)

        # Telemetry
        click.echo("\n6. What telemetry level do you want?")
        click.echo("   No: keep the standard Security/Basic diagnostic level.")
        click.echo("   Yes: add the full-disable telemetry policy selections.")
        self.preferences.disable_all_telemetry = click.confirm("(Y/n)", default=False)

        click.echo("\n7. Is this PC joined to an Active Directory/domain environment?")
        click.echo("    Choose no for a standalone or workgroup PC.")
        self.preferences.domain_joined = click.confirm("(Y/n)", default=False)

        # Aggressive mode
        click.echo("\n8. Enable aggressive hardening?")
        click.echo("    Adds restrictions that may affect remote access, printing, removable media,")
        click.echo("    app compatibility, or camera/privacy features.")
        self.preferences.aggressive_mode = click.confirm("(Y/n)", default=False)

        # Generate profile
        profile = self.generate_profile(
            name="Custom Profile",
            description="Generated from interactive wizard",
        )

        click.echo("\n=== Profile Summary ===")
        click.echo(f"Name: {profile.name}")
        click.echo(f"Selected tweaks: {len(profile.selected_tweak_ids)}")
        click.echo(f"Excluded tweaks: {len(profile.excluded_tweak_ids)}")

        return profile


def main():
    """CLI entry point for profile generation."""
    import click

    @click.command()
    @click.option("--name", default="Custom Profile", help="Profile name")
    @click.option(
        "--description",
        default="User-defined privacy and security profile",
        help="Profile description",
    )
    def generate(name: str, description: str):
        """Generate a tailored profile based on user preferences."""
        generator = ProfileGenerator()

        # Non-interactive mode: use defaults
        profile = generator.generate_profile(name=name, description=description)

        click.echo(f"\nGenerated profile: {profile.name}")
        click.echo(f"Selected tweaks ({len(profile.selected_tweak_ids)}):")
        for tweak_id in profile.selected_tweak_ids:
            click.echo(f"  - {tweak_id}")

        if profile.excluded_tweak_ids:
            click.echo(f"\nExcluded tweaks ({len(profile.excluded_tweak_ids)}):")
            for tweak_id in profile.excluded_tweak_ids:
                click.echo(f"  - {tweak_id}")

    @click.command()
    def interactive():
        """Run the interactive profile wizard."""
        generator = ProfileGenerator()
        profile = generator.interactive_generate()

        click.echo("\nProfile generated successfully!")
        click.echo(f"Name: {profile.name}")
        click.echo(f"Selected tweaks: {len(profile.selected_tweak_ids)}")
        click.echo(f"Excluded tweaks: {len(profile.excluded_tweak_ids)}")


if __name__ == "__main__":
    main()
