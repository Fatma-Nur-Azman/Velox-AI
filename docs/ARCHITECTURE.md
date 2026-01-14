# Compass-Init Architecture

This document describes the architectural decisions, design patterns, and rationale behind the Compass-Init project structure.

## Table of Contents

1. [Overview](#overview)
2. [Module Structure](#module-structure)
3. [Data Flow](#data-flow)
4. [Design Patterns](#design-patterns)
5. [Technology Rationale](#technology-rationale)
6. [Extension Points](#extension-points)
7. [Security Considerations](#security-considerations)
8. [Adding New Project Types](#adding-new-project-types)

---

## Overview

Compass-Init is a CLI tool designed with the following architectural principles:

1. **Separation of Concerns**: Each module has a single, well-defined responsibility
2. **Dependency Injection**: Components are loosely coupled through interfaces
3. **Configuration as Data**: Project templates are data-driven, not code-driven
4. **Extensibility First**: Adding new features should not require modifying existing code
5. **Testability**: Every component can be tested in isolation

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              USER INTERFACE                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  CLI (cli.py)              │  Interactive Mode (interactive.py)             │
│  - Click commands          │  - Rich prompts                                │
│  - Flag parsing            │  - Wizard flow                                 │
│  - Output formatting       │  - Progress display                            │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          CONFIGURATION LAYER                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  Config (config.py)        │  Validators (utils/validators.py)              │
│  - ProjectConfig dataclass │  - Input validation                            │
│  - YAML loading            │  - Path validation                             │
│  - Default merging         │  - Name normalization                          │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                          GENERATION ENGINE                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│  Generator Factory         │  Template Generator     │  AI Generator        │
│  (generator/__init__.py)   │  (generator/           │  (generator/         │
│  - Create generator        │   template_gen.py)     │   ai_gen.py)         │
│  - Type detection          │  - Jinja2 rendering    │  - LLM integration   │
│                            │  - File creation       │  - Smart defaults    │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           TEMPLATE LAYER                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│  Project Types             │  .cursorrules         │  Skills               │
│  (templates/project_types/)│  (templates/          │  (templates/skills/)  │
│  - cli/                    │   cursorrules/)       │  - Reusable prompts   │
│  - api/                    │  - Language-specific  │  - AI instructions    │
│  - lib/                    │  - Framework-specific │                       │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            UTILITIES                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  File Operations           │  Git Operations       │  Console              │
│  (utils/file_ops.py)       │  (utils/git_ops.py)   │  (utils/console.py)   │
│  - Atomic writes           │  - git init           │  - Rich output        │
│  - Path handling           │  - .gitignore         │  - Progress bars      │
│  - Template discovery      │  - Initial commit     │  - Error display      │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Module Structure

### Why This Structure?

#### `compass_init/cli.py`
**Purpose**: Command-line interface entry point

**Why Separate?**
- Separating CLI from business logic enables:
  - Unit testing without simulating terminal
  - Future alternative interfaces (GUI, API)
  - Clear input/output boundaries
- Click was chosen for its decorator-based approach which is more readable than argparse

**Responsibilities:**
- Parse command-line arguments
- Set up logging/verbosity
- Call appropriate handlers
- Format output for terminal

#### `compass_init/interactive.py`
**Purpose**: Rich-based interactive wizard

**Why Separate from CLI?**
- Interactive mode has different UX concerns
- Can be disabled entirely in CI/CD environments
- Allows non-interactive testing of core logic
- Progressive disclosure: basic CLI flags or full wizard

**Responsibilities:**
- Display welcome message
- Prompt for project configuration
- Show progress during generation
- Display success/error messages

#### `compass_init/config.py`
**Purpose**: Configuration data structures and loading

**Why Dataclasses?**
- Type safety with minimal boilerplate
- Built-in `__init__`, `__repr__`, `__eq__`
- Easy serialization/deserialization
- IDE autocompletion and type checking

**Responsibilities:**
- Define `ProjectConfig` dataclass
- Load configuration from YAML
- Merge CLI flags with config file
- Validate configuration completeness

#### `compass_init/generator/`
**Purpose**: Project generation logic (package, not module)

**Why a Package?**
- Generation is complex enough to warrant separation:
  - Base abstractions
  - Template-based generation
  - AI-enhanced generation (future)
  - Post-processing hooks
- Each generation strategy can evolve independently
- Easy to add new generation strategies

**Submodules:**
- `base.py`: Abstract base class defining generator interface
- `template_gen.py`: Jinja2-based generation (primary)
- `ai_gen.py`: AI-enhanced generation (Phase 5)
- `post_process.py`: Post-generation hooks (git init, formatting)

#### `compass_init/templates/`
**Purpose**: Jinja2 template storage

**Why Separate Directories?**
- `project_types/`: Complete project scaffolds, each self-contained
- `cursorrules/`: AI guidance files, language/framework specific
- `skills/`: Reusable AI skills/prompts for generated projects

**Discovery:**
- Templates are discovered at runtime
- New templates can be added without code changes
- Plugin system can add external templates

#### `compass_init/utils/`
**Purpose**: Shared utility functions

**Why Utilities?**
- Avoid code duplication across modules
- Centralize common patterns
- Easier testing of helper functions

**Submodules:**
- `file_ops.py`: File system operations (atomic writes, path handling)
- `validators.py`: Input validation with clear error messages
- `git_ops.py`: Git repository operations
- `console.py`: Rich console utilities for consistent output

---

## Data Flow

### Project Generation Flow

```
User Input (CLI/Interactive)
        │
        ▼
┌───────────────────┐
│   Parse Input     │  cli.py / interactive.py
│   - flags         │
│   - config file   │
│   - prompts       │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Validate        │  utils/validators.py
│   - project name  │
│   - output path   │
│   - project type  │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Build Config    │  config.py
│   - merge sources │
│   - apply defaults│
│   - resolve paths │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Create Generator│  generator/__init__.py
│   - select type   │
│   - load templates│
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Pre-Generation  │  generator/base.py
│   - check output  │
│   - prepare dirs  │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Generate Files  │  generator/template_gen.py
│   - render Jinja2 │
│   - write files   │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Post-Generation │  generator/post_process.py
│   - git init      │
│   - format code   │
│   - install deps  │
└───────────────────┘
        │
        ▼
┌───────────────────┐
│   Display Result  │  interactive.py / cli.py
│   - file tree     │
│   - next steps    │
└───────────────────┘
```

### Configuration Precedence

Configuration values are resolved in this order (later overrides earlier):

1. **Built-in Defaults** (in code)
2. **Template Defaults** (template.yaml)
3. **User Config File** (compass.yaml)
4. **Environment Variables** (COMPASS_*)
5. **CLI Flags** (--name, --type, etc.)
6. **Interactive Prompts** (user input)

---

## Design Patterns

### 1. Strategy Pattern (Generator)

**Where**: `generator/` package

**Why**: Different generation strategies (template-based, AI-enhanced) share the same interface but have different implementations.

```python
# generator/base.py
from abc import ABC, abstractmethod

class BaseGenerator(ABC):
    """Abstract base class for project generators."""

    @abstractmethod
    def generate(self, config: ProjectConfig) -> GenerationResult:
        """Generate project files from configuration."""
        pass

# generator/template_gen.py
class TemplateGenerator(BaseGenerator):
    """Generate projects using Jinja2 templates."""

    def generate(self, config: ProjectConfig) -> GenerationResult:
        # Jinja2 implementation
        pass

# generator/ai_gen.py
class AIGenerator(BaseGenerator):
    """Generate projects using AI enhancement."""

    def generate(self, config: ProjectConfig) -> GenerationResult:
        # AI implementation
        pass
```

### 2. Template Method Pattern (Generation Workflow)

**Where**: `generator/base.py`

**Why**: The generation workflow (pre → generate → post) is fixed, but steps can be customized.

```python
class BaseGenerator(ABC):
    """Base generator with template method."""

    def run(self, config: ProjectConfig) -> GenerationResult:
        """Execute full generation workflow."""
        self.pre_generate(config)      # Hook: validation, setup
        result = self.generate(config)  # Abstract: actual generation
        self.post_generate(config)      # Hook: git init, formatting
        return result

    def pre_generate(self, config: ProjectConfig) -> None:
        """Override for pre-generation setup."""
        pass

    @abstractmethod
    def generate(self, config: ProjectConfig) -> GenerationResult:
        """Must be implemented by subclasses."""
        pass

    def post_generate(self, config: ProjectConfig) -> None:
        """Override for post-generation cleanup."""
        pass
```

### 3. Factory Pattern (Generator Creation)

**Where**: `generator/__init__.py`

**Why**: Decouples generator creation from usage, allows runtime selection.

```python
class GeneratorFactory:
    """Factory for creating project generators."""

    _generators: Dict[str, Type[BaseGenerator]] = {
        "template": TemplateGenerator,
        "ai": AIGenerator,
    }

    @classmethod
    def create(
        cls,
        generator_type: str = "template",
        **kwargs,
    ) -> BaseGenerator:
        """Create a generator instance."""
        generator_class = cls._generators.get(generator_type)
        if not generator_class:
            raise ValueError(f"Unknown generator: {generator_type}")
        return generator_class(**kwargs)

    @classmethod
    def register(cls, name: str, generator: Type[BaseGenerator]) -> None:
        """Register a new generator type."""
        cls._generators[name] = generator
```

### 4. Command Pattern (CLI)

**Where**: `cli.py`

**Why**: Each CLI command is a discrete, testable unit.

```python
@click.group()
def cli():
    """Compass-Init: Smart project initialization."""
    pass

@cli.command()
def init():
    """Initialize a new project."""
    pass

@cli.command()
def doctor():
    """Check system requirements."""
    pass
```

### 5. Builder Pattern (Configuration)

**Where**: `config.py`

**Why**: ProjectConfig has many optional parameters, builder makes construction clear.

```python
class ProjectConfigBuilder:
    """Builder for ProjectConfig."""

    def __init__(self):
        self._config = {}

    def name(self, name: str) -> "ProjectConfigBuilder":
        self._config["name"] = name
        return self

    def project_type(self, type_: str) -> "ProjectConfigBuilder":
        self._config["project_type"] = type_
        return self

    def build(self) -> ProjectConfig:
        return ProjectConfig(**self._config)

# Usage:
config = (
    ProjectConfigBuilder()
    .name("my-project")
    .project_type("cli")
    .build()
)
```

---

## Technology Rationale

### Click (CLI Framework)

**Chosen Over**: argparse, typer, fire

**Reasons**:
- Decorator-based syntax is readable and maintainable
- Built-in help generation from docstrings
- Excellent testing support with `CliRunner`
- Mature ecosystem with plugins
- Used by major projects (Flask, Conda)

```python
# Clean, readable command definition
@click.command()
@click.argument("name")
@click.option("--type", "-t", default="cli", help="Project type")
def init(name: str, type: str) -> None:
    """Initialize a new project."""
    pass
```

### Rich (Terminal UI)

**Chosen Over**: blessed, colorama, tqdm

**Reasons**:
- Beautiful output by default
- Comprehensive: colors, tables, progress bars, markdown
- Active development
- Excellent documentation
- Works on all terminals

```python
# Rich makes beautiful output easy
console.print(Panel.fit(
    "[bold blue]Success![/bold blue]\n"
    "Your project has been created.",
    border_style="green",
))
```

### Jinja2 (Template Engine)

**Chosen Over**: Mako, Cheetah, string.Template

**Reasons**:
- Industry standard (Django, Flask, Ansible)
- Powerful features: inheritance, macros, filters
- Secure by default (autoescape)
- Excellent documentation
- Large community

```jinja2
{# Template inheritance #}
{% extends "_base/setup.py.j2" %}

{% block dependencies %}
{{ super() }}
click>=8.1.0
{% endblock %}
```

### PyYAML (Configuration)

**Chosen Over**: TOML, JSON, INI

**Reasons**:
- Human-readable and writable
- Supports comments (unlike JSON)
- Handles complex nested structures
- Industry standard for configuration
- Familiar to most developers

```yaml
# compass.yaml - comments make configs self-documenting
project_name: my-project
project_type: cli

options:
  python_version: "3.11"  # Minimum Python version
  use_docker: true        # Include Dockerfile
```

---

## Extension Points

### 1. Adding New Project Types

Templates are discovered automatically from `templates/project_types/`.

**Steps:**
1. Create directory: `templates/project_types/my_type/`
2. Add `template.yaml` with metadata
3. Add Jinja2 templates

**No code changes required!**

### 2. Adding New .cursorrules Templates

**Steps:**
1. Create: `templates/cursorrules/my_language.cursorrules.j2`
2. Follow the standard section structure
3. Template is auto-discovered

### 3. Adding Validators

**Steps:**
1. Add function to `utils/validators.py`
2. Register in `VALIDATORS` dict
3. Reference by name in templates

```python
# utils/validators.py
def validate_my_field(value: str) -> str:
    """Validate custom field."""
    if not valid(value):
        raise ValidationError("Invalid value")
    return value

VALIDATORS = {
    "my_field": validate_my_field,
}
```

### 4. Plugin System (Phase 5)

Third-party packages can extend Compass-Init via entry points:

```python
# In plugin's setup.py
entry_points={
    "compass_init.plugins": [
        "my_plugin = my_package:MyPlugin",
    ]
}
```

---

## Security Considerations

### Input Validation

All user input is validated before use:

```python
def validate_project_name(name: str) -> str:
    """Validate project name against injection attacks."""
    # No path traversal
    if ".." in name or "/" in name or "\\" in name:
        raise ValidationError("Invalid characters in name")

    # No shell metacharacters
    if any(c in name for c in ";|&$`"):
        raise ValidationError("Invalid characters in name")

    return name.lower().replace("-", "_")
```

### Path Handling

- Always use `pathlib` (not string operations)
- Resolve paths to catch traversal attempts
- Validate output directory is writable

```python
def safe_output_path(base: Path, relative: str) -> Path:
    """Ensure path doesn't escape base directory."""
    result = (base / relative).resolve()
    if not result.is_relative_to(base.resolve()):
        raise SecurityError("Path traversal detected")
    return result
```

### Template Rendering

- Jinja2 autoescape enabled where appropriate
- No `eval()` or `exec()` on user data
- Template variables are sanitized

### Dependencies

- Minimal dependencies (attack surface)
- Pinned versions in dev requirements
- Regular security audits recommended

---

## Adding New Project Types

### Complete Example: Adding "django" Project Type

1. **Create directory structure:**

```
templates/project_types/django/
├── template.yaml
├── {{ project_name }}/
│   ├── __init__.py.j2
│   ├── settings.py.j2
│   ├── urls.py.j2
│   ├── wsgi.py.j2
│   └── asgi.py.j2
├── manage.py.j2
├── requirements.txt.j2
├── README.md.j2
└── .cursorrules.j2
```

2. **Define template.yaml:**

```yaml
name: django
display_name: "Django Web App"
description: "Django web application with best practices"
version: "1.0.0"
author: "Compass-Init"

# Variables for template rendering
variables:
  - name: project_name
    type: string
    required: true
    validate: project_name

  - name: django_version
    type: string
    default: "5.0"
    prompt: "Django version?"

  - name: use_postgres
    type: boolean
    default: false
    prompt: "Use PostgreSQL (vs SQLite)?"

  - name: use_celery
    type: boolean
    default: false
    prompt: "Include Celery for async tasks?"

# Conditional file inclusion
conditional_files:
  - path: docker-compose.yml.j2
    condition: "{{ use_docker }}"

  - path: celery.py.j2
    condition: "{{ use_celery }}"

# Post-generation commands
post_hooks:
  - type: command
    command: "git init"
    condition: "{{ git_init }}"

  - type: message
    content: |
      Next steps:
        cd {{ project_name }}
        pip install -r requirements.txt
        python manage.py migrate
        python manage.py runserver
```

3. **Create template files:**

```jinja2
{# {{ project_name }}/settings.py.j2 #}
"""Django settings for {{ project_name }} project."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "{{ secret_key }}"

DEBUG = True

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    {% if use_celery %}
    "django_celery_results",
    {% endif %}
]

{% if use_postgres %}
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "{{ project_name }}",
        "USER": "postgres",
        "PASSWORD": "",
        "HOST": "localhost",
        "PORT": "5432",
    }
}
{% else %}
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
{% endif %}
```

4. **Test the template:**

```bash
# Test generation
compass-init --type django --dry-run my-django-app

# Full generation
compass-init --type django my-django-app
```

---

## Appendix: File Naming Conventions

| Pattern | Description | Example |
|---------|-------------|---------|
| `*.py.j2` | Python source template | `cli.py.j2` |
| `*.md.j2` | Markdown template | `README.md.j2` |
| `_*.j2` | Partial template (included, not generated) | `_header.py.j2` |
| `{{ var }}/` | Dynamic directory name | `{{ project_name }}/` |
| `.gitkeep` | Placeholder for empty directories | `.gitkeep` |
| `template.yaml` | Template metadata (required) | `template.yaml` |

---

*This document is maintained alongside the codebase. Update it when architectural decisions change.*
