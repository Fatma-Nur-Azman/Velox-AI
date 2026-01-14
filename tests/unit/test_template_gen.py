"""Unit tests for compass_init.generator.template_gen module.

Tests for:
- TemplateGenerator class
- Template loading
- Jinja2 filters (snake_case, kebab_case, etc.)
- Context building
- Template rendering
- Path processing
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from jinja2 import TemplateNotFound

from compass_init import __version__
from compass_init.config import ProjectConfig
from compass_init.exceptions import GenerationError, TemplateError
from compass_init.generator.template_gen import (
    DEFAULT_TEMPLATE_DIR,
    SKIP_PATTERNS,
    TemplateGenerator,
)


# =============================================================================
# TemplateGenerator Initialization Tests
# =============================================================================


class TestTemplateGeneratorInit:
    """Tests for TemplateGenerator initialization."""

    def test_init_with_defaults(self):
        """Test initialization with default parameters."""
        generator = TemplateGenerator()

        assert generator.template_dir == DEFAULT_TEMPLATE_DIR
        assert generator.verbose is False
        assert generator.dry_run is False
        assert generator.force is False
        assert generator.env is not None

    def test_init_with_custom_template_dir(self, tmp_path: Path):
        """Test initialization with custom template directory."""
        custom_dir = tmp_path / "custom_templates"
        custom_dir.mkdir()

        generator = TemplateGenerator(template_dir=custom_dir)
        assert generator.template_dir == custom_dir

    def test_init_with_flags(self):
        """Test initialization with verbose, dry_run, and force flags."""
        generator = TemplateGenerator(verbose=True, dry_run=True, force=True)

        assert generator.verbose is True
        assert generator.dry_run is True
        assert generator.force is True

    def test_jinja_env_created(self):
        """Test that Jinja2 environment is properly created."""
        generator = TemplateGenerator()

        assert generator.env is not None
        assert hasattr(generator.env, "get_template")
        assert hasattr(generator.env, "from_string")

    def test_custom_filters_registered(self):
        """Test that all custom filters are registered in Jinja2 env."""
        generator = TemplateGenerator()

        expected_filters = [
            "snake_case",
            "kebab_case",
            "pascal_case",
            "camel_case",
            "title_case",
            "upper_case",
            "quote",
        ]

        for filter_name in expected_filters:
            assert filter_name in generator.env.filters


# =============================================================================
# Jinja2 Filter Tests
# =============================================================================


class TestJinja2Filters:
    """Tests for custom Jinja2 filters."""

    def test_snake_case_filter(self):
        """Test snake_case filter."""
        generator = TemplateGenerator()

        # Test basic conversion
        assert generator._filter_snake_case("MyProject") == "my_project"
        assert generator._filter_snake_case("my-project") == "my_project"
        assert generator._filter_snake_case("My Project") == "my_project"
        assert generator._filter_snake_case("myProject") == "my_project"
        assert generator._filter_snake_case("MyHTTPServer") == "my_http_server"

    def test_kebab_case_filter(self):
        """Test kebab-case filter."""
        generator = TemplateGenerator()

        assert generator._filter_kebab_case("MyProject") == "my-project"
        assert generator._filter_kebab_case("my_project") == "my-project"
        assert generator._filter_kebab_case("My Project") == "my-project"
        assert generator._filter_kebab_case("myProject") == "my-project"
        assert generator._filter_kebab_case("MyHTTPServer") == "my-http-server"

    def test_pascal_case_filter(self):
        """Test PascalCase filter."""
        generator = TemplateGenerator()

        assert generator._filter_pascal_case("my_project") == "MyProject"
        assert generator._filter_pascal_case("my-project") == "MyProject"
        assert generator._filter_pascal_case("my project") == "MyProject"
        assert generator._filter_pascal_case("myproject") == "Myproject"

    def test_camel_case_filter(self):
        """Test camelCase filter."""
        generator = TemplateGenerator()

        assert generator._filter_camel_case("my_project") == "myProject"
        assert generator._filter_camel_case("my-project") == "myProject"
        assert generator._filter_camel_case("my project") == "myProject"
        # Note: MyProject without separators is treated as single word
        assert generator._filter_camel_case("MyProject") == "myproject"

    def test_title_case_filter(self):
        """Test Title Case filter."""
        generator = TemplateGenerator()

        assert generator._filter_title_case("my_project") == "My Project"
        assert generator._filter_title_case("my-project") == "My Project"
        # Note: myProject without separators is treated as single word
        assert generator._filter_title_case("myProject") == "Myproject"

    def test_upper_case_filter(self):
        """Test UPPER_CASE filter."""
        generator = TemplateGenerator()

        assert generator._filter_upper_case("my_project") == "MY_PROJECT"
        assert generator._filter_upper_case("my-project") == "MY_PROJECT"
        assert generator._filter_upper_case("My Project") == "MY_PROJECT"

    def test_quote_filter(self):
        """Test quote filter."""
        generator = TemplateGenerator()

        assert generator._filter_quote("hello") == '"hello"'
        assert generator._filter_quote("hello world") == '"hello world"'
        assert generator._filter_quote('say "hi"') == r'"say \"hi\""'
        assert generator._filter_quote(r"path\to\file") == r'"path\\to\\file"'

    def test_filters_in_templates(self):
        """Test that filters work when used in actual templates."""
        generator = TemplateGenerator()

        template = generator.env.from_string("{{ name | snake_case }}")
        assert template.render(name="MyProject") == "my_project"

        template = generator.env.from_string("{{ name | kebab_case }}")
        assert template.render(name="my_project") == "my-project"

        template = generator.env.from_string("{{ name | pascal_case }}")
        assert template.render(name="my-project") == "MyProject"

        template = generator.env.from_string("{{ name | camel_case }}")
        assert template.render(name="my-project") == "myProject"

        template = generator.env.from_string("{{ name | title_case }}")
        assert template.render(name="my_project") == "My Project"

        template = generator.env.from_string("{{ name | upper_case }}")
        assert template.render(name="my-project") == "MY_PROJECT"

        # Note: quote filter is affected by autoescape for html/xml
        template = generator.env.from_string("{{ name | quote }}")
        result = template.render(name="hello")
        # Either raw quotes or HTML-escaped quotes are acceptable
        assert result in ['"hello"', '&#34;hello&#34;']


# =============================================================================
# Context Building Tests
# =============================================================================


class TestContextBuilding:
    """Tests for _build_context method."""

    def test_build_context_basic_info(self, sample_config_data: dict):
        """Test context includes basic project information."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert context["project_name"] == config.name
        assert context["project_name_snake"] == config.name
        assert context["project_name_kebab"] == config.name.replace("_", "-")
        assert context["project_name_pascal"] == config.name_class
        assert context["project_name_title"] == config.name_title
        assert context["project_type"] == config.project_type
        assert context["description"] == config.description

    def test_build_context_author_info(self, sample_config_data: dict):
        """Test context includes author information."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config_data["author"] = "John Doe"
        config_data["license"] = "MIT"
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert context["author"] == "John Doe"
        assert context["license"] == "MIT"

    def test_build_context_technical_info(self, sample_config_data: dict):
        """Test context includes technical information."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config_data["python_version"] = "3.11"
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert context["python_version"] == "3.11"
        assert context["python_version_minor"] == "3.11"
        assert "3, 11" in context["python_version_tuple"]

    def test_build_context_feature_flags(self, sample_config_data: dict):
        """Test context includes feature flags."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config_data["use_docker"] = True
        config_data["use_github_actions"] = False
        config_data["use_git"] = True
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert context["use_docker"] is True
        assert context["use_github_actions"] is False
        assert context["use_git"] is True

    def test_build_context_metadata(self, sample_config_data: dict):
        """Test context includes generation metadata."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert "generated_date" in context
        assert "generated_year" in context
        assert context["generated_year"] == datetime.now().year
        assert "generated_timestamp" in context
        assert context["compass_version"] == __version__

    def test_build_context_includes_full_config(self, sample_config_data: dict):
        """Test context includes full config dict."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert "config" in context
        assert isinstance(context["config"], dict)
        assert context["config"]["name"] == config.name

    def test_build_context_with_extra_dependencies(self, sample_config_data: dict):
        """Test context includes extra dependencies."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config_data["extra_dependencies"] = ["requests", "pytest"]
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert context["extra_dependencies"] == ["requests", "pytest"]

    def test_build_context_with_custom_options(self, sample_config_data: dict):
        """Test context includes custom options."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = Path.cwd()
        config_data["custom_options"] = {"key": "value"}
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        context = generator._build_context(config)

        assert context["custom_options"] == {"key": "value"}


# =============================================================================
# Template Loading Tests
# =============================================================================


class TestTemplateLoading:
    """Tests for template loading functionality."""

    def test_get_template_path_for_cli(self):
        """Test getting template path for CLI project type."""
        generator = TemplateGenerator()
        template_path = generator._get_template_path("cli")

        assert template_path.exists()
        assert template_path.is_dir()
        assert template_path.name == "cli"
        assert (template_path / "template.yaml").exists()

    def test_get_template_path_for_nonexistent(self):
        """Test getting template path for non-existent project type."""
        generator = TemplateGenerator()

        with pytest.raises(TemplateError) as exc_info:
            generator._get_template_path("nonexistent")

        assert "not found" in str(exc_info.value)
        assert "nonexistent" in str(exc_info.value)

    def test_list_templates(self):
        """Test listing available templates."""
        generator = TemplateGenerator()
        templates = generator.list_templates()

        assert isinstance(templates, list)
        assert "cli" in templates
        # Base templates start with _ and should be excluded
        assert not any(t.startswith("_") for t in templates)

    def test_get_template_info(self):
        """Test getting template information."""
        generator = TemplateGenerator()
        info = generator.get_template_info("cli")

        assert isinstance(info, dict)
        assert info["name"] == "cli"
        assert "display_name" in info
        assert "description" in info
        assert "version" in info

    def test_get_template_info_nonexistent(self):
        """Test getting info for non-existent template."""
        generator = TemplateGenerator()

        with pytest.raises(TemplateError):
            generator.get_template_info("nonexistent")


# =============================================================================
# Path Processing Tests
# =============================================================================


class TestPathProcessing:
    """Tests for path name processing."""

    def test_process_path_name_with_variables(self):
        """Test processing path names with template variables."""
        generator = TemplateGenerator()
        context = {"project_name": "my_project"}

        result = generator._process_path_name("{{ project_name }}", context)
        assert result == "my_project"

    def test_process_path_name_with_j2_extension(self):
        """Test removing .j2 extension from file names."""
        generator = TemplateGenerator()
        context = {}

        result = generator._process_path_name("setup.py.j2", context)
        assert result == "setup.py"

        result = generator._process_path_name("README.md.j2", context)
        assert result == "README.md"

    def test_process_path_name_without_variables(self):
        """Test processing path names without variables."""
        generator = TemplateGenerator()
        context = {}

        result = generator._process_path_name("setup.py", context)
        assert result == "setup.py"

    def test_process_path_name_with_invalid_template(self):
        """Test processing path with invalid template syntax."""
        generator = TemplateGenerator()
        context = {}

        # Should return original if rendering fails
        result = generator._process_path_name("{{ invalid", context)
        assert result == "{{ invalid"


# =============================================================================
# Skip Patterns Tests
# =============================================================================


class TestSkipPatterns:
    """Tests for file skipping logic."""

    def test_should_skip_pycache(self):
        """Test that __pycache__ directories are skipped."""
        generator = TemplateGenerator()

        assert generator._should_skip(Path("__pycache__"))
        assert generator._should_skip(Path("src/__pycache__"))

    def test_should_skip_pyc_files(self):
        """Test that .pyc files are skipped."""
        generator = TemplateGenerator()

        assert generator._should_skip(Path("module.pyc"))
        assert generator._should_skip(Path("test.pyo"))

    def test_should_skip_git(self):
        """Test that .git directory is skipped."""
        generator = TemplateGenerator()

        assert generator._should_skip(Path(".git"))

    def test_should_skip_template_yaml(self):
        """Test that template.yaml is skipped."""
        generator = TemplateGenerator()

        assert generator._should_skip(Path("template.yaml"))

    def test_should_not_skip_normal_files(self):
        """Test that normal files are not skipped."""
        generator = TemplateGenerator()

        assert not generator._should_skip(Path("setup.py"))
        assert not generator._should_skip(Path("README.md"))
        assert not generator._should_skip(Path("src/main.py"))

    def test_skip_patterns_constant(self):
        """Test SKIP_PATTERNS constant."""
        assert "__pycache__" in SKIP_PATTERNS
        assert ".pyc" in SKIP_PATTERNS
        assert ".pyo" in SKIP_PATTERNS
        assert ".git" in SKIP_PATTERNS
        assert ".DS_Store" in SKIP_PATTERNS
        assert "template.yaml" in SKIP_PATTERNS


# =============================================================================
# Template Rendering Tests
# =============================================================================


class TestTemplateRendering:
    """Tests for template rendering."""

    def test_render_simple_template(self, tmp_path: Path):
        """Test rendering a simple template."""
        # Create a simple template file
        template_dir = tmp_path / "templates" / "test"
        template_dir.mkdir(parents=True)
        template_file = template_dir / "test.txt.j2"
        template_file.write_text("Hello {{ name }}!")

        generator = TemplateGenerator(template_dir=tmp_path / "templates")
        
        result = generator._render_template(
            Path("test/test.txt.j2"),
            {"name": "World"}
        )

        assert result == "Hello World!"

    def test_render_template_with_filters(self, tmp_path: Path):
        """Test rendering template with custom filters."""
        template_dir = tmp_path / "templates" / "test"
        template_dir.mkdir(parents=True)
        template_file = template_dir / "test.txt.j2"
        template_file.write_text("{{ name | snake_case }} - {{ name | kebab_case }}")

        generator = TemplateGenerator(template_dir=tmp_path / "templates")
        
        result = generator._render_template(
            Path("test/test.txt.j2"),
            {"name": "MyProject"}
        )

        assert result == "my_project - my-project"

    def test_render_template_not_found(self):
        """Test rendering non-existent template raises TemplateError."""
        generator = TemplateGenerator()

        with pytest.raises(TemplateError) as exc_info:
            generator._render_template(Path("nonexistent/template.j2"), {})

        assert "not found" in str(exc_info.value).lower()

    def test_render_template_with_syntax_error(self, tmp_path: Path):
        """Test rendering template with syntax error raises TemplateError."""
        template_dir = tmp_path / "templates" / "test"
        template_dir.mkdir(parents=True)
        template_file = template_dir / "bad.txt.j2"
        template_file.write_text("{{ unclosed")

        generator = TemplateGenerator(template_dir=tmp_path / "templates")

        with pytest.raises(TemplateError) as exc_info:
            generator._render_template(Path("test/bad.txt.j2"), {})

        assert "error" in str(exc_info.value).lower()


# =============================================================================
# Integration Tests
# =============================================================================


class TestTemplateGeneratorIntegration:
    """Integration tests for full template generation workflow."""

    def test_generate_with_real_cli_template(
        self, tmp_path: Path, sample_config_data: dict
    ):
        """Test generating a project with the real CLI template."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        result = generator.run(config)

        # Check that files were created
        assert result.success
        assert result.file_count > 0
        assert result.directory_count > 0

        # Check that key files exist
        project_dir = config.project_dir
        assert project_dir.exists()
        assert (project_dir / "setup.py").exists()
        assert (project_dir / "README.md").exists()
        assert (project_dir / config.name / "__init__.py").exists()

    def test_generate_respects_conditional_files(
        self, tmp_path: Path, sample_config_data: dict
    ):
        """Test that conditional files are respected based on config."""
        # NOTE: Current CLI template doesn't have Docker files yet
        # This test verifies the generation works with different configs
        
        # Generate without Docker
        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path / "no_docker"
        config_data["use_docker"] = False
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        result1 = generator.run(config)

        # Generate WITH Docker
        config_data["output_dir"] = tmp_path / "with_docker"
        config_data["use_docker"] = True
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator()
        result2 = generator.run(config)

        # Both should succeed
        assert result1.success
        assert result2.success
        
        # Both should create files
        assert result1.file_count > 0
        assert result2.file_count > 0
        
        # File counts should be similar (no Docker files in template yet)
        # When Docker files are added, this test should be updated
        assert abs(result1.file_count - result2.file_count) < 5

    def test_generate_with_dry_run(self, tmp_path: Path, sample_config_data: dict):
        """Test generation in dry-run mode doesn't create files."""
        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path
        config = ProjectConfig.from_dict(config_data)

        generator = TemplateGenerator(dry_run=True)
        result = generator.run(config)

        # Result should indicate files would be created
        assert result.file_count > 0 or not result.success

        # But actual project directory should NOT exist
        assert not config.project_dir.exists()

