"""Command-line interface for Compass-Init.

This module provides the main CLI entry point using Click.
Integrates with interactive wizard and configuration management.

Example:
    Basic usage::

        $ compass-init init my-project
        $ compass-init init --type api my-api-project
        $ compass-init init --interactive
        $ compass-init --version
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import click

from compass_init import __version__
from compass_init.config import ProjectConfig, get_author_from_git
from compass_init.exceptions import CompassError, ConfigError, ValidationError
from compass_init.generator import GeneratorFactory
from compass_init.interactive import (
    run_interactive_wizard,
    show_error,
    show_summary,
    show_success,
    console,
)


def handle_error(error: CompassError) -> None:
    """Display an error message and exit.

    Args:
        error: The CompassError to display.
    """
    show_error(error.message, error.suggestion)
    sys.exit(1)


@click.group(invoke_without_command=True)
@click.option(
    "--version",
    "-V",
    is_flag=True,
    help="Show version and exit.",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Enable verbose output.",
)
@click.pass_context
def cli(ctx: click.Context, version: bool, verbose: bool) -> None:
    """Compass-Init: Smart project initialization for AI-assisted development.

    Initialize AI-optimized projects in under 5 minutes with sensible defaults,
    proper project structures, and AI-ready configurations.

    \b
    Examples:
        compass-init init my-project
        compass-init init --type api my-api
        compass-init init --interactive
    """
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose

    if version:
        click.echo(f"compass-init {__version__}")
        ctx.exit(0)

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command()
@click.argument("project_name", required=False)
@click.option(
    "--type",
    "-t",
    "project_type",
    default=None,
    help="Project type (cli, api, lib, fullstack).",
)
@click.option(
    "--output",
    "-o",
    "output_dir",
    type=click.Path(),
    default=None,
    help="Output directory (default: current directory).",
)
@click.option(
    "--config",
    "-c",
    "config_file",
    type=click.Path(exists=True),
    default=None,
    help="Configuration file (YAML).",
)
@click.option(
    "--interactive/--no-interactive",
    "interactive",
    default=None,
    help="Force interactive/non-interactive mode.",
)
@click.option(
    "--author",
    "-a",
    default=None,
    help="Author name (default: from git config).",
)
@click.option(
    "--description",
    "-d",
    default=None,
    help="Project description.",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Preview configuration without creating files.",
)
@click.pass_context
def init(
    ctx: click.Context,
    project_name: Optional[str],
    project_type: Optional[str],
    output_dir: Optional[str],
    config_file: Optional[str],
    interactive: Optional[bool],
    author: Optional[str],
    description: Optional[str],
    dry_run: bool,
) -> None:
    """Initialize a new project.

    Creates a new project with the specified configuration.
    If PROJECT_NAME is not provided, enters interactive mode automatically.

    \b
    Examples:
        compass-init init my-project
        compass-init init --type api my-api-project
        compass-init init --config compass.yaml
        compass-init init --interactive
    """
    try:
        config: Optional[ProjectConfig] = None

        # Determine if we should run interactive mode
        # Interactive if: explicitly requested, OR no project name and not explicitly disabled
        should_be_interactive = (
            interactive is True
            or (interactive is None and project_name is None and config_file is None)
        )

        if should_be_interactive:
            # Run interactive wizard
            config = run_interactive_wizard(
                default_name=project_name,
                default_type=project_type,
                output_dir=Path(output_dir) if output_dir else None,
            )

            if config is None:
                # User cancelled
                sys.exit(0)

        elif config_file:
            # Load from config file
            config = ProjectConfig.from_yaml(config_file)

            # Merge CLI overrides
            config = config.merge(
                name=project_name,
                project_type=project_type,
                output_dir=Path(output_dir) if output_dir else None,
                author=author,
                description=description,
            )

        else:
            # Non-interactive mode with CLI arguments
            if not project_name:
                raise ValidationError(
                    "Project name is required in non-interactive mode",
                    suggestion="Provide a name: compass-init init my-project\n"
                    "         Or use interactive mode: compass-init init --interactive",
                )

            # Build config from CLI arguments
            config = ProjectConfig(
                name=project_name,
                project_type=project_type or "cli",
                output_dir=Path(output_dir) if output_dir else Path.cwd(),
                author=author or get_author_from_git(),
                description=description or "",
            )

        verbose = ctx.obj.get("verbose", False)

        # Show summary in dry-run mode
        if dry_run:
            console.print("[yellow][DRY RUN][/yellow] No files will be created.\n")
            show_summary(config)

            # Still run generator in dry-run mode to show what would be created
            generator = GeneratorFactory.create(
                "template",
                dry_run=True,
                verbose=verbose,
            )
            result = generator.run(config)

            console.print("\n[bold]Files that would be created:[/bold]")
            for file_path in result.files_created:
                console.print(f"  [green]+ {file_path}[/green]")

            console.print("\n[dim]Run without --dry-run to create the project.[/dim]")
            sys.exit(0)

        # Show what we're about to create
        if verbose:
            show_summary(config)

        # Generate the project
        console.print(f"[bold blue]Compass-Init[/bold blue] - Creating project: [cyan]{config.name}[/cyan]")
        console.print()

        generator = GeneratorFactory.create(
            "template",
            dry_run=False,
            verbose=verbose,
        )

        from rich.progress import Progress, SpinnerColumn, TextColumn

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True,
        ) as progress:
            progress.add_task("Generating project...", total=None)
            result = generator.run(config)

        # Show results
        console.print(f"[green]OK[/green] Created [bold]{len(result.files_created)}[/bold] files")
        console.print(f"  Location: [cyan]{result.output_dir}[/cyan]")

        if result.files_skipped:
            console.print(f"  [yellow]Skipped: {len(result.files_skipped)} existing files[/yellow]")

        if result.warnings:
            console.print()
            for warning in result.warnings:
                console.print(f"  [yellow]⚠ {warning}[/yellow]")

        console.print()

        # Show next steps
        show_success(config, files_created=[str(f) for f in result.files_created])

    except CompassError as e:
        handle_error(e)
    except KeyboardInterrupt:
        console.print("\n[yellow]Cancelled.[/yellow]")
        sys.exit(130)


@cli.command()
def doctor() -> None:
    """Check system requirements and configuration.

    Verifies that all required tools and dependencies are available
    for compass-init to function properly.
    """
    from rich.table import Table

    console.print()
    console.print("[bold blue]Compass-Init Doctor[/bold blue]")
    console.print()

    table = Table(show_header=True, header_style="bold")
    table.add_column("Check", style="bold")
    table.add_column("Status")
    table.add_column("Details", style="dim")

    # Check Python version
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if sys.version_info >= (3, 9):
        table.add_row("Python", "[green]OK[/green]", f"v{python_version}")
    else:
        table.add_row("Python", "[yellow]WARN[/yellow]", f"v{python_version} (3.9+ recommended)")

    # Check dependencies
    deps = {
        "click": "CLI framework",
        "rich": "Terminal UI",
        "jinja2": "Template engine",
        "yaml": "YAML parsing",
    }

    for dep, desc in deps.items():
        try:
            module = __import__(dep)
            try:
                from importlib.metadata import version as get_version
                version = get_version(dep)
            except Exception:
                version = getattr(module, "__version__", "installed")
            table.add_row(dep, "[green]OK[/green]", f"v{version} - {desc}")
        except ImportError:
            table.add_row(dep, "[red]MISSING[/red]", desc)

    # Check git
    import subprocess

    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            git_version = result.stdout.strip().replace("git version ", "")
            table.add_row("git", "[green]OK[/green]", f"v{git_version}")
        else:
            table.add_row("git", "[yellow]WARN[/yellow]", "Not working properly")
    except (FileNotFoundError, subprocess.TimeoutExpired):
        table.add_row("git", "[yellow]WARN[/yellow]", "Not found (optional)")

    # Check git user config
    git_author = get_author_from_git()
    if git_author:
        table.add_row("git user.name", "[green]OK[/green]", git_author)
    else:
        table.add_row("git user.name", "[yellow]WARN[/yellow]", "Not configured")

    console.print(table)
    console.print()
    console.print("[dim]All checks passed! Compass-Init is ready to use.[/dim]")
    console.print()


@cli.command()
def types() -> None:
    """List available project types.

    Shows all supported project types with descriptions.
    """
    from rich.table import Table

    console.print()
    console.print("[bold blue]Available Project Types[/bold blue]")
    console.print()

    table = Table(show_header=True, header_style="bold")
    table.add_column("Type", style="cyan")
    table.add_column("Description")
    table.add_column("Features", style="dim")

    types_info = {
        "cli": (
            "Command-line application",
            "Click, Rich, pytest, Black, mypy",
        ),
        "api": (
            "REST API with FastAPI",
            "FastAPI, uvicorn, pydantic, pytest",
        ),
        "lib": (
            "Python library/package",
            "pytest, Black, mypy, setuptools",
        ),
        "fullstack": (
            "Full-stack application",
            "FastAPI backend + frontend scaffold",
        ),
    }

    for type_name, (desc, features) in types_info.items():
        table.add_row(type_name, desc, features)

    console.print(table)
    console.print()
    console.print("[dim]Use: compass-init init --type <type> <project-name>[/dim]")
    console.print()


def main() -> None:
    """Main entry point for the CLI."""
    cli(obj={})


if __name__ == "__main__":
    main()
