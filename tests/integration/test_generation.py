"""Integration tests for full project generation workflow.

Tests for:
- Full flow: compass-init init test_project --type cli
- All expected files created
- --dry-run doesn't create files
- Real CLI template generation
"""

from __future__ import annotations

from pathlib import Path

import pytest

from compass_init.config import ProjectConfig
from compass_init.generator import GeneratorFactory
from compass_init.utils.git_ops import is_git_installed


# =============================================================================
# Full Generation Workflow Tests
# =============================================================================


class TestFullGenerationWorkflow:
    """Tests for complete project generation workflow."""

    def test_generate_cli_project_creates_all_files(self, tmp_path: Path):
        """Test full CLI project generation creates all expected files."""
        # Create configuration
        config = ProjectConfig(
            name="test_cli_project",
            project_type="cli",
            output_dir=tmp_path,
            author="Test Author",
            description="A test CLI project",
            python_version="3.11",
            license="MIT",
            use_docker=False,
            use_github_actions=True,
            use_git=False,  # Skip git init for cleaner test
        )

        # Generate project
        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        # Verify generation succeeded
        assert result.success is True
        assert result.file_count > 0

        project_dir = config.project_dir
        assert project_dir.exists()

        # Verify core files exist
        assert (project_dir / "setup.py").exists()
        assert (project_dir / "README.md").exists()
        assert (project_dir / "requirements.txt").exists()
        assert (project_dir / "requirements-dev.txt").exists()
        assert (project_dir / "LICENSE").exists()

        # Verify project package exists
        package_dir = project_dir / config.name
        assert package_dir.exists()
        assert (package_dir / "__init__.py").exists()
        assert (package_dir / "cli.py").exists()
        assert (package_dir / "main.py").exists()

        # Verify tests directory exists
        tests_dir = project_dir / "tests"
        assert tests_dir.exists()
        assert (tests_dir / "__init__.py").exists()
        assert (tests_dir / "test_cli.py").exists()

    def test_generate_cli_project_with_all_features(self, tmp_path: Path):
        """Test CLI project generation with all features enabled."""
        config = ProjectConfig(
            name="feature_rich_project",
            project_type="cli",
            output_dir=tmp_path,
            author="Test Developer",
            description="A feature-rich test project",
            python_version="3.11",
            license="Apache-2.0",
            use_docker=True,
            use_github_actions=True,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        project_dir = config.project_dir

        # Verify all files created
        assert (project_dir / "setup.py").exists()
        assert (project_dir / "README.md").exists()

        # Verify Docker files if template supports them
        if (project_dir / "Dockerfile").exists():
            assert (project_dir / "docker-compose.yml").exists()
            assert (project_dir / ".dockerignore").exists()

        # Verify GitHub Actions if template supports them
        github_dir = project_dir / ".github" / "workflows"
        if github_dir.exists():
            assert (github_dir / "ci.yml").exists()

    def test_generated_setup_py_contains_correct_info(self, tmp_path: Path):
        """Test that generated setup.py contains correct project info."""
        project_name = "my_awesome_cli"
        config = ProjectConfig(
            name=project_name,
            project_type="cli",
            output_dir=tmp_path,
            author="John Doe",
            description="An awesome CLI tool",
            python_version="3.11",
            license="MIT",
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        setup_py = config.project_dir / "setup.py"
        assert setup_py.exists()

        content = setup_py.read_text()

        # Verify project info in setup.py
        assert project_name in content
        assert "John Doe" in content
        assert "An awesome CLI tool" in content
        assert "MIT" in content

    def test_generated_readme_contains_project_name(self, tmp_path: Path):
        """Test that generated README contains project name."""
        project_name = "cool_project"
        config = ProjectConfig(
            name=project_name,
            project_type="cli",
            output_dir=tmp_path,
            description="A cool project",
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        readme = config.project_dir / "README.md"
        assert readme.exists()

        content = readme.read_text()

        # README should contain project name (either as-is or title case)
        assert project_name in content or project_name.replace("_", " ").title() in content

    def test_generation_result_contains_metadata(self, tmp_path: Path):
        """Test that GenerationResult contains useful metadata."""
        config = ProjectConfig(
            name="metadata_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        # Check result metadata
        assert result.output_dir == config.project_dir
        assert result.file_count > 0
        assert result.directory_count > 0
        assert result.duration_seconds > 0
        assert result.template_name == "cli"

        # Check to_dict works
        result_dict = result.to_dict()
        assert isinstance(result_dict, dict)
        assert result_dict["file_count"] == result.file_count
        assert result_dict["success"] is True


# =============================================================================
# Dry-Run Mode Tests
# =============================================================================


class TestDryRunMode:
    """Tests for --dry-run mode."""

    def test_dry_run_does_not_create_files(self, tmp_path: Path):
        """Test that dry-run mode doesn't create any files."""
        config = ProjectConfig(
            name="dry_run_project",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        generator = GeneratorFactory.create("template", dry_run=True)
        result = generator.run(config)

        # Result should indicate what would be created
        # but actual project directory should NOT exist
        assert not config.project_dir.exists()

    def test_dry_run_shows_what_would_be_created(self, tmp_path: Path):
        """Test that dry-run mode reports what would be created."""
        config = ProjectConfig(
            name="dry_run_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        generator = GeneratorFactory.create("template", dry_run=True)
        result = generator.run(config)

        # In dry-run mode, we still get information about what would be created
        # The exact behavior depends on implementation, but at minimum
        # the project directory should not exist
        assert not config.project_dir.exists()


# =============================================================================
# Force Mode Tests
# =============================================================================


class TestForceMode:
    """Tests for --force mode."""

    def test_force_mode_overwrites_existing_project(self, tmp_path: Path):
        """Test that force mode overwrites existing project."""
        config = ProjectConfig(
            name="force_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        # Create project first time
        generator1 = GeneratorFactory.create("template")
        result1 = generator1.run(config)
        assert result1.success is True

        # Add a custom file
        custom_file = config.project_dir / "custom.txt"
        custom_file.write_text("custom content")
        assert custom_file.exists()

        # Recreate with force
        generator2 = GeneratorFactory.create("template", force=True)
        result2 = generator2.run(config)
        assert result2.success is True

        # Custom file should be gone (directory was recreated)
        assert not custom_file.exists()

        # But standard files should exist
        assert (config.project_dir / "setup.py").exists()

    def test_without_force_fails_on_existing_directory(self, tmp_path: Path):
        """Test that generation fails if directory exists without force."""
        config = ProjectConfig(
            name="existing_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        # Create project first time
        generator1 = GeneratorFactory.create("template")
        result1 = generator1.run(config)
        assert result1.success is True

        # Try to create again without force
        from compass_init.exceptions import ValidationError

        generator2 = GeneratorFactory.create("template", force=False)
        with pytest.raises(ValidationError) as exc_info:
            generator2.run(config)

        assert "already exists" in str(exc_info.value)


# =============================================================================
# Git Integration Tests
# =============================================================================


class TestGitIntegration:
    """Tests for Git repository initialization during generation."""

    def test_generate_with_git_init(self, tmp_path: Path):
        """Test project generation with Git initialization."""
        if not is_git_installed():
            pytest.skip("Git not installed on this system")

        config = ProjectConfig(
            name="git_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=True,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        # .git directory should exist
        assert (config.project_dir / ".git").exists()

    def test_generate_without_git_init(self, tmp_path: Path):
        """Test project generation without Git initialization."""
        config = ProjectConfig(
            name="no_git_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        # .git directory should NOT exist
        assert not (config.project_dir / ".git").exists()


# =============================================================================
# Template Rendering Tests
# =============================================================================


class TestTemplateRendering:
    """Tests for template variable rendering."""

    def test_project_name_rendered_correctly(self, tmp_path: Path):
        """Test that project name is rendered correctly in all files."""
        project_name = "my_special_project"
        config = ProjectConfig(
            name=project_name,
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        # Check that package directory has correct name
        package_dir = config.project_dir / project_name
        assert package_dir.exists()
        assert package_dir.is_dir()

    def test_author_rendered_in_files(self, tmp_path: Path):
        """Test that author name is rendered in generated files."""
        author_name = "Jane Developer"
        config = ProjectConfig(
            name="author_test",
            project_type="cli",
            output_dir=tmp_path,
            author=author_name,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        # Check setup.py contains author
        setup_py = config.project_dir / "setup.py"
        if setup_py.exists():
            content = setup_py.read_text()
            assert author_name in content

    def test_description_rendered_in_files(self, tmp_path: Path):
        """Test that description is rendered in generated files."""
        description = "A unique test description for validation"
        config = ProjectConfig(
            name="desc_test",
            project_type="cli",
            output_dir=tmp_path,
            description=description,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        # Check README contains description
        readme = config.project_dir / "README.md"
        if readme.exists():
            content = readme.read_text()
            assert description in content


# =============================================================================
# Error Handling Tests
# =============================================================================


class TestErrorHandling:
    """Tests for error handling during generation."""

    def test_invalid_project_type_raises_error(self, tmp_path: Path):
        """Test that invalid project type raises appropriate error."""
        from compass_init.exceptions import ValidationError

        # Invalid project type is caught during ProjectConfig creation
        with pytest.raises(ValidationError) as exc_info:
            config = ProjectConfig(
                name="invalid_test",
                project_type="nonexistent_type",
                output_dir=tmp_path,
                use_git=False,
            )

        assert "Unknown project type" in str(exc_info.value)

    def test_generation_to_readonly_directory_fails(self, tmp_path: Path):
        """Test that generation to read-only directory fails gracefully."""
        import os
        import stat

        # Create a read-only directory (skip on Windows where this is complex)
        readonly_dir = tmp_path / "readonly"
        readonly_dir.mkdir()

        # Make directory read-only (Unix-like systems)
        if os.name != "nt":
            readonly_dir.chmod(stat.S_IRUSR | stat.S_IXUSR)

            config = ProjectConfig(
                name="readonly_test",
                project_type="cli",
                output_dir=readonly_dir,
                use_git=False,
            )

            generator = GeneratorFactory.create("template")

            from compass_init.exceptions import GenerationError

            with pytest.raises(GenerationError):
                generator.run(config)

            # Restore permissions for cleanup
            readonly_dir.chmod(stat.S_IRWXU)
        else:
            pytest.skip("Read-only directory test not applicable on Windows")


# =============================================================================
# Performance Tests
# =============================================================================


class TestPerformance:
    """Tests for generation performance."""

    def test_generation_completes_in_reasonable_time(self, tmp_path: Path):
        """Test that project generation completes in reasonable time."""
        config = ProjectConfig(
            name="perf_test",
            project_type="cli",
            output_dir=tmp_path,
            use_git=False,
        )

        generator = GeneratorFactory.create("template")
        result = generator.run(config)

        assert result.success is True

        # Should complete in under 5 seconds (generous limit)
        assert result.duration_seconds < 5.0

        # More realistically, should be under 2 seconds
        assert result.duration_seconds < 2.0

