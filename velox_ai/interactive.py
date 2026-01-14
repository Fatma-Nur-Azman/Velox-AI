"""Interactive wizard for Compass-Init.

This module provides a Rich-based interactive wizard for collecting
project configuration from the user with beautiful terminal UI.

Example:
    Running the interactive wizard::

        from compass_init.interactive import run_interactive_wizard

        config = run_interactive_wizard()
        if config:
            print(f"Creating project: {config.name}")
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from compass_init import __version__
from compass_init.config import ProjectConfig, get_author_from_git
from compass_init.exceptions import ValidationError
from compass_init.utils.validators import (
    validate_project_name,
    validate_project_type,
    validate_description,
    SUPPORTED_PROJECT_TYPES,
)

# Shared console instance
console = Console()


def show_welcome() -> None:
    """Display the welcome panel with project info.

    Shows a styled welcome message with version and instructions.
    """
    welcome_text = Text()
    welcome_text.append("Compass-Init", style="bold blue")
    welcome_text.append(f" v{__version__}\n\n", style="dim")
    welcome_text.append(
        "Smart project initialization for AI-assisted development\n\n",
        style="italic"
    )
    welcome_text.append("This wizard will guide you through creating a new project.\n", style="dim")
    welcome_text.append("Press ", style="dim")
    welcome_text.append("Ctrl+C", style="bold yellow")
    welcome_text.append(" to cancel at any time.", style="dim")

    console.print(Panel(
        welcome_text,
        title="Welcome",
        border_style="blue",
        padding=(1, 2),
    ))
    console.print()


def prompt_project_name(default: Optional[str] = None) -> str:
    """Prompt for project name with validation.

    Keeps asking until a valid name is provided.

    Args:
        default: Default value to suggest.

    Returns:
        Validated and normalized project name.
    """
    while True:
        name = Prompt.ask(
            "[bold]Project name[/bold]",
            default=default or "",
            console=console,
        )

        try:
            validated = validate_project_name(name)
            return validated
        except ValidationError as e:
            console.print(f"[red]Error:[/red] {e.message}")
            if e.suggestion:
                console.print(f"[yellow]Suggestion:[/yellow] {e.suggestion}")
            console.print()


def prompt_project_type(default: str = "cli") -> str:
    """Prompt for project type selection.

    Shows available options and validates selection.

    Args:
        default: Default project type.

    Returns:
        Selected and validated project type.
    """
    console.print("[bold]Project type[/bold]")
    console.print()

    # Show options as a table
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Key", style="bold cyan")
    table.add_column("Type", style="bold")
    table.add_column("Description", style="dim")

    type_descriptions = {
        "cli": "Command-line application (Click-based)",
        "api": "REST API (FastAPI with async support)",
        "lib": "Python library/package for PyPI",
        "fullstack": "Full-stack app (FastAPI + frontend)",
    }

    for i, type_ in enumerate(SUPPORTED_PROJECT_TYPES, 1):
        table.add_row(f"[{i}]", type_, type_descriptions.get(type_, ""))

    console.print(table)
    console.print()

    # Get default index
    default_idx = "1"
    if default in SUPPORTED_PROJECT_TYPES:
        default_idx = str(SUPPORTED_PROJECT_TYPES.index(default) + 1)

    while True:
        choice = Prompt.ask(
            "Select type (number or name)",
            default=default_idx,
            console=console,
        )

        # Handle numeric choice
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(SUPPORTED_PROJECT_TYPES):
                return SUPPORTED_PROJECT_TYPES[idx]
            console.print(f"[red]Error:[/red] Invalid selection '{choice}'")
            console.print(f"[yellow]Suggestion:[/yellow] Enter 1-{len(SUPPORTED_PROJECT_TYPES)}")
            continue

        # Handle direct type name
        try:
            return validate_project_type(choice)
        except ValidationError as e:
            console.print(f"[red]Error:[/red] {e.message}")
            if e.suggestion:
                console.print(f"[yellow]Suggestion:[/yellow] {e.suggestion}")
            console.print()


def prompt_description() -> str:
    """Prompt for project description (optional).

    Returns:
        Project description or empty string.
    """
    description = Prompt.ask(
        "[bold]Description[/bold] [dim](optional, press Enter to skip)[/dim]",
        default="",
        console=console,
    )

    try:
        return validate_description(description)
    except ValidationError as e:
        console.print(f"[yellow]Warning:[/yellow] {e.message}")
        return ""


def prompt_author() -> str:
    """Prompt for author name with git config default.

    Tries to detect author from git config.

    Returns:
        Author name or empty string.
    """
    # Try to get default from git
    git_author = get_author_from_git()

    if git_author:
        prompt_text = f"[bold]Author[/bold] [dim](detected: {git_author})[/dim]"
    else:
        prompt_text = "[bold]Author[/bold] [dim](optional, press Enter to skip)[/dim]"

    author = Prompt.ask(
        prompt_text,
        default=git_author,
        console=console,
    )

    return author.strip()


def prompt_output_dir(default: Optional[Path] = None) -> Path:
    """Prompt for output directory.

    Args:
        default: Default directory (defaults to current directory).

    Returns:
        Path to output directory.
    """
    if default is None:
        default = Path.cwd()

    output = Prompt.ask(
        "[bold]Output directory[/bold]",
        default=str(default),
        console=console,
    )

    return Path(output).resolve()


def prompt_options() -> dict:
    """Prompt for additional project options.

    Asks yes/no questions for various features.

    Returns:
        Dictionary with option values.
    """
    console.print()
    console.print("[bold]Additional options[/bold]")
    console.print()

    options = {}

    # Docker support
    options["use_docker"] = Confirm.ask(
        "  Include Docker support?",
        default=False,
        console=console,
    )

    # GitHub Actions
    options["use_github_actions"] = Confirm.ask(
        "  Include GitHub Actions CI?",
        default=True,
        console=console,
    )

    # Git init
    options["use_git"] = Confirm.ask(
        "  Initialize git repository?",
        default=True,
        console=console,
    )

    return options


def show_summary(config: ProjectConfig) -> None:
    """Display configuration summary in a panel.

    Args:
        config: The project configuration to display.
    """
    console.print()

    # Build summary table
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Setting", style="bold")
    table.add_column("Value", style="cyan")

    table.add_row("Project name", config.name)
    table.add_row("Project type", config.project_type)
    table.add_row("Output directory", str(config.output_dir))
    table.add_row("Project path", str(config.project_dir))

    if config.author:
        table.add_row("Author", config.author)
    if config.description:
        table.add_row("Description", config.description)

    table.add_row("Python version", f">= {config.python_version}")
    table.add_row("License", config.license)

    # Features
    features = []
    if config.use_docker:
        features.append("Docker")
    if config.use_github_actions:
        features.append("GitHub Actions")
    if config.use_git:
        features.append("Git init")

    if features:
        table.add_row("Features", ", ".join(features))

    console.print(Panel(
        table,
        title="Configuration Summary",
        border_style="green",
        padding=(1, 2),
    ))
    console.print()


def confirm_proceed() -> bool:
    """Ask user to confirm before creating project.

    Returns:
        True if user confirms, False otherwise.
    """
    return Confirm.ask(
        "[bold]Create project with these settings?[/bold]",
        default=True,
        console=console,
    )


def run_interactive_wizard(
    *,
    default_name: Optional[str] = None,
    default_type: Optional[str] = None,
    output_dir: Optional[Path] = None,
) -> Optional[ProjectConfig]:
    """Run the full interactive configuration wizard.

    Guides the user through all configuration options with a
    beautiful Rich-based terminal interface.

    Args:
        default_name: Default project name to suggest.
        default_type: Default project type to suggest.
        output_dir: Default output directory.

    Returns:
        ProjectConfig if user confirms, None if cancelled.

    Raises:
        KeyboardInterrupt: If user presses Ctrl+C (caught internally).

    Example:
        >>> config = run_interactive_wizard()
        >>> if config:
        ...     print(f"Creating: {config.name}")
        ... else:
        ...     print("Cancelled")
    """
    try:
        # 1. Show welcome panel
        show_welcome()

        # 2. Prompt: project name
        name = prompt_project_name(default_name)
        console.print()

        # 3. Prompt: project type
        project_type = prompt_project_type(default_type or "cli")
        console.print()

        # 4. Prompt: description
        description = prompt_description()
        console.print()

        # 5. Prompt: author
        author = prompt_author()
        console.print()

        # Output directory (if not provided)
        if output_dir is None:
            output_dir = prompt_output_dir()
            console.print()

        # 6. Prompt: options (checkboxes simulation)
        options = prompt_options()

        # Create config object
        config = ProjectConfig(
            name=name,
            project_type=project_type,
            output_dir=output_dir,
            author=author,
            description=description,
            use_docker=options["use_docker"],
            use_github_actions=options["use_github_actions"],
            use_git=options["use_git"],
        )

        # 7. Show summary panel
        show_summary(config)

        # 8. Confirm and return
        if confirm_proceed():
            return config
        else:
            console.print("[yellow]Cancelled by user.[/yellow]")
            return None

    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled by user (Ctrl+C).[/yellow]")
        return None


def show_success(config: ProjectConfig, files_created: Optional[List[str]] = None) -> None:
    """Display success message after project creation.

    Args:
        config: The project configuration.
        files_created: Optional list of created file paths.
    """
    console.print()

    success_text = Text()
    success_text.append("Project created successfully!\n\n", style="bold green")
    success_text.append("Location: ", style="bold")
    success_text.append(str(config.project_dir), style="cyan")

    console.print(Panel(
        success_text,
        title="Success",
        border_style="green",
        padding=(1, 2),
    ))

    # Next steps
    console.print()
    console.print("[bold]Next steps:[/bold]")
    console.print()
    console.print(f"  [cyan]cd {config.name}[/cyan]")

    if config.project_type in ("cli", "lib"):
        console.print("  [cyan]pip install -e '.[dev]'[/cyan]")
        console.print("  [cyan]pytest[/cyan]")
    elif config.project_type == "api":
        console.print("  [cyan]pip install -e '.[dev]'[/cyan]")
        console.print("  [cyan]uvicorn app:app --reload[/cyan]")
    elif config.project_type == "fullstack":
        console.print("  [cyan]pip install -e '.[dev]'[/cyan]")
        console.print("  [cyan]npm install[/cyan]")
        console.print("  [cyan]npm run dev[/cyan]")

    console.print()
    console.print("[dim]Happy coding![/dim]")
    console.print()


def show_error(message: str, suggestion: Optional[str] = None) -> None:
    """Display an error message with optional suggestion.

    Args:
        message: The error message.
        suggestion: Optional suggestion for fixing the error.
    """
    console.print()
    console.print(f"[red bold]Error:[/red bold] {message}")

    if suggestion:
        console.print(f"[yellow]Suggestion:[/yellow] {suggestion}")

    console.print()


def show_warning(message: str) -> None:
    """Display a warning message.

    Args:
        message: The warning message.
    """
    console.print(f"[yellow]Warning:[/yellow] {message}")
