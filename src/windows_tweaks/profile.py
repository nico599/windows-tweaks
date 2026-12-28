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
                "aggressive_mode": self.preferences.aggressive_mode,
            },
            "selected_tweak_ids": self.selected_tweak_ids,
            "excluded_tweak_ids": self.excluded_tweak_ids,
        }


class ProfileGenerator:
    """Generates tailored profiles based on user preferences."""

    # Mapping of preferences to tweak IDs
    TELEMETRY_TWEAKS = [
        "privacy_telemetry_basic",
        "privacy_telemetry_full_disable",
        "privacy_insider_feedback",
        "privacy_edge_telemetry",
        "privacy_onedrive_backup",
        "privacy_tips_tricks",
        "privacy_store_telemetry",
        "privacy_update_telemetry",
    ]

    COPILOT_TWEAKS = [
        "privacy_copilot",
        "privacy_widgets",
        "privacy_search_suggestions",
    ]

    TEAMS_TWEAKS = [
        "privacy_teams_autostart",
    ]

    OFFICE_TWEAKS = [
        "privacy_office_autoupdate",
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

        # Telemetry settings
        if self.preferences.disable_all_telemetry:
            self.selected_tweak_ids.extend(self.TELEMETRY_TWEAKS)
        else:
            self.selected_tweak_ids.append("privacy_telemetry_basic")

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

        # Office 365
        if not self.preferences.use_office_365:
            self.selected_tweak_ids.extend(self.OFFICE_TWEAKS)
        else:
            self.excluded_tweak_ids.extend(self.OFFICE_TWEAKS)

        # Windows Search
        if not self.preferences.use_windows_search:
            self.selected_tweak_ids.extend(self.SEARCH_TWEAKS)
        else:
            self.excluded_tweak_ids.extend(self.SEARCH_TWEAKS)

        # Bloatware removal
        if self.preferences.remove_bloatware:
            self.selected_tweak_ids.append("security_web_experience")

        # Performance tweaks
        if self.preferences.use_windows_update:
            self.selected_tweak_ids.append("perf_update_autodownload")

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
        self.preferences.use_copilot = click.confirm("(Y/n)", default=True)

        # Use Teams?
        click.echo("\n2. Do you use Microsoft Teams?")
        self.preferences.use_teams = click.confirm("(Y/n)", default=True)

        # Use OneDrive?
        click.echo("\n3. Do you use OneDrive for file backup?")
        self.preferences.use_onedrive = click.confirm("(Y/n)", default=True)

        # Use Office 365?
        click.echo("\n4. Do you use Office 365 (Word, Excel, etc.)?")
        self.preferences.use_office_365 = click.confirm("(Y/n)", default=True)

        # Use Xbox?
        click.echo("\n5. Do you use Xbox/Game Bar features?")
        click.echo("   (We recommend keeping these for Game Mode support)")
        self.preferences.use_xbox = click.confirm("(Y/n)", default=True)

        # Use Windows Search?
        click.echo("\n6. Do you rely on Windows Search indexing?")
        self.preferences.use_windows_search = click.confirm("(Y/n)", default=False)

        # Use Windows Update?
        click.echo("\n7. Do you want automatic Windows Update downloads?")
        self.preferences.use_windows_update = click.confirm("(Y/n)", default=True)

        # Disable all telemetry?
        click.echo("\n8. Do you want to disable ALL telemetry (not just Basic/Security)?")
        self.preferences.disable_all_telemetry = click.confirm("(Y/n)", default=False)

        # Remove bloatware?
        click.echo("\n9. Do you want to remove unnecessary bloatware?")
        click.echo("   (Xbox/Game Bar will be preserved)")
        self.preferences.remove_bloatware = click.confirm("(Y/n)", default=True)

        # Aggressive mode
        click.echo("\n10. Enable aggressive hardening mode?")
        click.echo("    This applies additional security measures that may impact compatibility.")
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
