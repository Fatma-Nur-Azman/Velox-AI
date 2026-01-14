"""Unit tests for compass_init.generator module.

Tests for:
- GeneratorFactory
- GenerationResult dataclass
- BaseGenerator abstract class
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from compass_init.config import ProjectConfig
from compass_init.exceptions import GenerationError, ValidationError
from compass_init.generator import (
    BaseGenerator,
    GenerationResult,
    GeneratorFactory,
    TemplateGenerator,
)


# =============================================================================
# GeneratorFactory Tests
# =============================================================================


class TestGeneratorFactory:
    """Tests for GeneratorFactory class."""

    def test_create_template_generator(self):
        """Test creating a template generator."""
        generator = GeneratorFactory.create("template")
        assert isinstance(generator, TemplateGenerator)
        assert isinstance(generator, BaseGenerator)

    def test_create_with_custom_template_dir(self, tmp_path: Path):
        """Test creating generator with custom template directory."""
        custom_dir = tmp_path / "custom_templates"
        custom_dir.mkdir()

        generator = GeneratorFactory.create("template", template_dir=custom_dir)
        assert isinstance(generator, TemplateGenerator)
        assert generator.template_dir == custom_dir

    def test_create_with_verbose(self):
        """Test creating generator with verbose flag."""
        generator = GeneratorFactory.create("template", verbose=True)
        assert generator.verbose is True

    def test_create_with_dry_run(self):
        """Test creating generator with dry_run flag."""
        generator = GeneratorFactory.create("template", dry_run=True)
        assert generator.dry_run is True

    def test_create_with_force(self):
        """Test creating generator with force flag."""
        generator = GeneratorFactory.create("template", force=True)
        assert generator.force is True

    def test_create_with_all_options(self, tmp_path: Path):
        """Test creating generator with all options."""
        custom_dir = tmp_path / "templates"
        custom_dir.mkdir()

        generator = GeneratorFactory.create(
            "template",
            template_dir=custom_dir,
            verbose=True,
            dry_run=True,
            force=True,
        )

        assert isinstance(generator, TemplateGenerator)
        assert generator.template_dir == custom_dir
        assert generator.verbose is True
        assert generator.dry_run is True
        assert generator.force is True

    def test_create_unknown_generator_type(self):
        """Test creating generator with unknown type raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            GeneratorFactory.create("unknown_type")

        assert "Unknown generator" in str(exc_info.value)
        assert "unknown_type" in str(exc_info.value)

    def test_create_default_generator_type(self):
        """Test default generator type is 'template'."""
        generator = GeneratorFactory.create()
        assert isinstance(generator, TemplateGenerator)


# =============================================================================
# GenerationResult Tests
# =============================================================================


class TestGenerationResult:
    """Tests for GenerationResult dataclass."""

    def test_creation_with_minimal_args(self, tmp_path: Path):
        """Test creating GenerationResult with only required arguments."""
        result = GenerationResult(output_dir=tmp_path)

        assert result.output_dir == tmp_path
        assert result.files_created == []
        assert result.files_skipped == []
        assert result.directories_created == []
        assert result.warnings == []
        assert result.duration_seconds == 0.0
        assert result.template_name is None
        assert result.metadata == {}

    def test_creation_with_all_args(self, tmp_path: Path):
        """Test creating GenerationResult with all arguments."""
        files = [tmp_path / "file1.py", tmp_path / "file2.py"]
        dirs = [tmp_path / "dir1", tmp_path / "dir2"]
        skipped = [tmp_path / "existing.py"]
        warnings = ["Warning 1", "Warning 2"]
        metadata = {"key": "value"}

        result = GenerationResult(
            output_dir=tmp_path,
            files_created=files,
            files_skipped=skipped,
            directories_created=dirs,
            warnings=warnings,
            duration_seconds=1.5,
            template_name="cli",
            metadata=metadata,
        )

        assert result.output_dir == tmp_path
        assert result.files_created == files
        assert result.files_skipped == skipped
        assert result.directories_created == dirs
        assert result.warnings == warnings
        assert result.duration_seconds == 1.5
        assert result.template_name == "cli"
        assert result.metadata == metadata

    def test_file_count_property(self, tmp_path: Path):
        """Test file_count property."""
        result = GenerationResult(output_dir=tmp_path)
        assert result.file_count == 0

        result.files_created = [Path("file1.py"), Path("file2.py"), Path("file3.py")]
        assert result.file_count == 3

    def test_directory_count_property(self, tmp_path: Path):
        """Test directory_count property."""
        result = GenerationResult(output_dir=tmp_path)
        assert result.directory_count == 0

        result.directories_created = [Path("dir1"), Path("dir2")]
        assert result.directory_count == 2

    def test_skipped_count_property(self, tmp_path: Path):
        """Test skipped_count property."""
        result = GenerationResult(output_dir=tmp_path)
        assert result.skipped_count == 0

        result.files_skipped = [Path("skip1.py"), Path("skip2.py")]
        assert result.skipped_count == 2

    def test_has_warnings_property(self, tmp_path: Path):
        """Test has_warnings property."""
        result = GenerationResult(output_dir=tmp_path)
        assert result.has_warnings is False

        result.warnings = ["Warning 1"]
        assert result.has_warnings is True

    def test_success_property(self, tmp_path: Path):
        """Test success property."""
        result = GenerationResult(output_dir=tmp_path)
        assert result.success is False  # No files created

        result.files_created = [Path("file1.py")]
        assert result.success is True

    def test_add_file(self, tmp_path: Path):
        """Test add_file method."""
        result = GenerationResult(output_dir=tmp_path)
        assert len(result.files_created) == 0

        file_path = Path("test.py")
        result.add_file(file_path)

        assert len(result.files_created) == 1
        assert result.files_created[0] == file_path

    def test_add_multiple_files(self, tmp_path: Path):
        """Test adding multiple files."""
        result = GenerationResult(output_dir=tmp_path)

        for i in range(5):
            result.add_file(Path(f"file{i}.py"))

        assert result.file_count == 5

    def test_add_directory(self, tmp_path: Path):
        """Test add_directory method."""
        result = GenerationResult(output_dir=tmp_path)
        assert len(result.directories_created) == 0

        dir_path = Path("src")
        result.add_directory(dir_path)

        assert len(result.directories_created) == 1
        assert result.directories_created[0] == dir_path

    def test_add_warning(self, tmp_path: Path):
        """Test add_warning method."""
        result = GenerationResult(output_dir=tmp_path)
        assert len(result.warnings) == 0
        assert result.has_warnings is False

        result.add_warning("Test warning")

        assert len(result.warnings) == 1
        assert result.warnings[0] == "Test warning"
        assert result.has_warnings is True

    def test_add_skipped(self, tmp_path: Path):
        """Test add_skipped method."""
        result = GenerationResult(output_dir=tmp_path)
        assert len(result.files_skipped) == 0

        skip_path = Path("existing.py")
        result.add_skipped(skip_path)

        assert len(result.files_skipped) == 1
        assert result.files_skipped[0] == skip_path

    def test_to_dict(self, tmp_path: Path):
        """Test to_dict method."""
        result = GenerationResult(
            output_dir=tmp_path,
            files_created=[Path("file1.py"), Path("file2.py")],
            files_skipped=[Path("skip.py")],
            directories_created=[Path("src")],
            warnings=["Warning"],
            duration_seconds=1.5,
            template_name="cli",
            metadata={"key": "value"},
        )

        result_dict = result.to_dict()

        assert isinstance(result_dict, dict)
        assert result_dict["output_dir"] == str(tmp_path)
        assert result_dict["files_created"] == ["file1.py", "file2.py"]
        assert result_dict["files_skipped"] == ["skip.py"]
        assert result_dict["directories_created"] == ["src"]
        assert result_dict["warnings"] == ["Warning"]
        assert result_dict["duration_seconds"] == 1.5
        assert result_dict["template_name"] == "cli"
        assert result_dict["file_count"] == 2
        assert result_dict["directory_count"] == 1
        assert result_dict["success"] is True
        assert result_dict["metadata"] == {"key": "value"}

    def test_to_dict_with_empty_result(self, tmp_path: Path):
        """Test to_dict with empty result."""
        result = GenerationResult(output_dir=tmp_path)
        result_dict = result.to_dict()

        assert result_dict["file_count"] == 0
        assert result_dict["directory_count"] == 0
        assert result_dict["success"] is False
        assert result_dict["files_created"] == []
        assert result_dict["warnings"] == []


# =============================================================================
# BaseGenerator Tests
# =============================================================================


class TestBaseGenerator:
    """Tests for BaseGenerator abstract class."""

    def test_cannot_instantiate_abstract_class(self):
        """Test that BaseGenerator cannot be instantiated directly."""
        with pytest.raises(TypeError) as exc_info:
            BaseGenerator()  # type: ignore

        assert "Can't instantiate abstract class" in str(exc_info.value)

    def test_concrete_generator_initialization(self):
        """Test initializing a concrete generator."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        generator = ConcreteGenerator(verbose=True, dry_run=True, force=True)

        assert generator.verbose is True
        assert generator.dry_run is True
        assert generator.force is True

    def test_run_workflow(self, tmp_path: Path, sample_config_data: dict):
        """Test the full run() workflow calls all methods."""

        class MockGenerator(BaseGenerator):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.pre_generate_called = False
                self.generate_called = False
                self.post_generate_called = False

            def pre_generate(self, config: ProjectConfig) -> None:
                self.pre_generate_called = True
                super().pre_generate(config)

            def generate(self, config: ProjectConfig) -> GenerationResult:
                self.generate_called = True
                return GenerationResult(output_dir=config.project_dir)

            def post_generate(
                self, config: ProjectConfig, result: GenerationResult
            ) -> None:
                self.post_generate_called = True

        # Create config with non-existent directory
        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path / "new_project"
        config = ProjectConfig.from_dict(config_data)

        generator = MockGenerator()
        result = generator.run(config)

        assert generator.pre_generate_called is True
        assert generator.generate_called is True
        assert generator.post_generate_called is True
        assert isinstance(result, GenerationResult)
        assert result.duration_seconds > 0

    def test_pre_generate_creates_directory(self, tmp_path: Path, sample_config_data: dict):
        """Test pre_generate creates the output directory."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        config_data = sample_config_data.copy()
        project_dir = tmp_path / "new_project"
        config_data["output_dir"] = project_dir
        config = ProjectConfig.from_dict(config_data)

        generator = ConcreteGenerator()
        generator.pre_generate(config)

        assert project_dir.exists()
        assert project_dir.is_dir()

    def test_pre_generate_fails_if_directory_exists(
        self, tmp_path: Path, sample_config_data: dict
    ):
        """Test pre_generate fails if directory exists without force flag."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        # Create existing directory - project_dir is output_dir / name
        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path
        config = ProjectConfig.from_dict(config_data)
        
        # Create the actual project directory (output_dir / name)
        config.project_dir.mkdir(parents=True)

        generator = ConcreteGenerator(force=False)

        with pytest.raises(ValidationError) as exc_info:
            generator.pre_generate(config)

        assert "already exists" in str(exc_info.value)

    def test_pre_generate_with_force_removes_existing(
        self, tmp_path: Path, sample_config_data: dict
    ):
        """Test pre_generate with force=True removes existing directory."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        # Setup config - project_dir is output_dir / name
        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path
        config = ProjectConfig.from_dict(config_data)
        
        # Create existing directory with file at the actual project_dir
        config.project_dir.mkdir(parents=True)
        (config.project_dir / "old_file.txt").write_text("old content")

        generator = ConcreteGenerator(force=True)
        generator.pre_generate(config)

        # Directory should be recreated (empty)
        assert config.project_dir.exists()
        assert not (config.project_dir / "old_file.txt").exists()

    def test_run_handles_validation_error(self, tmp_path: Path, sample_config_data: dict):
        """Test run() re-raises ValidationError."""

        class FailingGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                raise ValidationError("Test validation error")

        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path / "test"
        config = ProjectConfig.from_dict(config_data)

        generator = FailingGenerator()

        with pytest.raises(ValidationError) as exc_info:
            generator.run(config)

        assert "Test validation error" in str(exc_info.value)

    def test_run_handles_generation_error(self, tmp_path: Path, sample_config_data: dict):
        """Test run() re-raises GenerationError."""

        class FailingGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                raise GenerationError("Test generation error")

        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path / "test"
        config = ProjectConfig.from_dict(config_data)

        generator = FailingGenerator()

        with pytest.raises(GenerationError) as exc_info:
            generator.run(config)

        assert "Test generation error" in str(exc_info.value)

    def test_run_wraps_unexpected_exceptions(
        self, tmp_path: Path, sample_config_data: dict
    ):
        """Test run() wraps unexpected exceptions in GenerationError."""

        class FailingGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                raise RuntimeError("Unexpected error")

        config_data = sample_config_data.copy()
        config_data["output_dir"] = tmp_path / "test"
        config = ProjectConfig.from_dict(config_data)

        generator = FailingGenerator()

        with pytest.raises(GenerationError) as exc_info:
            generator.run(config)

        assert "Unexpected error" in str(exc_info.value)
        assert "during generation" in str(exc_info.value)

    def test_dry_run_mode(self, tmp_path: Path, sample_config_data: dict):
        """Test dry_run mode doesn't create directories."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        config_data = sample_config_data.copy()
        project_dir = tmp_path / "dry_run_test"
        config_data["output_dir"] = project_dir
        config = ProjectConfig.from_dict(config_data)

        generator = ConcreteGenerator(dry_run=True)
        generator.pre_generate(config)

        # Directory should NOT be created in dry_run mode
        assert not project_dir.exists()

    def test_log_method(self, capsys):
        """Test log method outputs when verbose=True."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        generator = ConcreteGenerator(verbose=True)
        generator.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" in captured.out

    def test_log_method_silent_when_not_verbose(self, capsys):
        """Test log method is silent when verbose=False."""

        class ConcreteGenerator(BaseGenerator):
            def generate(self, config: ProjectConfig) -> GenerationResult:
                return GenerationResult(output_dir=config.project_dir)

        generator = ConcreteGenerator(verbose=False)
        generator.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" not in captured.out

