# Lovi Project Rules

## Project summary

Lovi is an open-source assistive desktop application for Linux on Raspberry Pi.
It uses a webcam to magnify text and apply practical visual enhancements for users with low vision.
The product priorities are usability, responsiveness, simplicity, and maintainability.

## Primary objective

When working on this repository, optimize for a reliable and intuitive low-vision aid rather than for feature breadth.
Prefer changes that reduce latency, simplify interaction, and keep the architecture understandable.

## Mandatory context to load

For any task involving features, architecture, refactoring, acceptance criteria, or trade-offs, read these files first:

- `docs/software-requirements-specification.md`
- `docs/component-level-technical-design.md`

Treat them as the current source of truth unless the user explicitly overrides them.

---

## Build, lint, and test commands

All commands use `uv`. Run them from the repository root.

```bash
# Install all workspace dependencies
uv sync --all-packages

# Run the application
uv run lovi

# Lint and format with ruff
uv run ruff check .
uv run ruff format .

# Type-check
uv run mypy .

# Run the full test suite
uv run pytest

# Run a single test file
uv run pytest tests/unit/test_foo.py -v

# Run a single test by name
uv run pytest tests/unit/test_foo.py::TestClass::test_method -v

# Run only unit tests
uv run pytest tests/unit/ -v

# Run only integration tests
uv run pytest tests/integration/ -v

# Run with coverage
uv run pytest --cov --cov-report=term-missing
```

Before committing, ensure `ruff check`, `ruff format --check`, and `mypy` all pass with no errors.

---

## Repository structure

```text
apps/desktop/      # application bootstrap and runtime composition  (lovi_desktop)
packages/core/     # domain models, settings, use cases             (lovi_core)
packages/vision/   # camera access, frame pipeline, filters, inference (lovi_vision)
packages/platform/ # Raspberry Pi / Linux integration concerns      (lovi_platform)
packages/ui/       # reusable UI widgets and presentation helpers   (lovi_ui)
tests/             # unit/, integration/, performance/ subdirs
docs/              # SRS and component design documents
```

Each sub-package uses a `src/` layout: `packages/core/src/lovi_core/`, etc.
Each sub-package has its own `pyproject.toml`. The root `pyproject.toml` is the `uv` workspace root.

---

## Technical baseline

- Python 3.12 (pinned in `.python-version`; `requires-python = ">=3.12"`)
- PySide6 for the desktop UI
- OpenCV (`opencv-python` or `opencv-python-headless`) for camera capture and frame processing
- `uv` workspaces for dependency and project management
- `ruff` for linting and formatting; `mypy` for static type checking; `pytest` for tests
- Linux on Raspberry Pi as the primary deployment target
- Optional lightweight Hugging Face vision models only for non-core assistive enhancements

---

## Code style

### Formatting and linting

- Formatter: `ruff format` (Black-compatible, 88-character line length)
- Linter: `ruff check` with at minimum `E`, `F`, `I`, `UP` rule sets enabled
- `isort`-compatible import ordering is enforced via ruff's `I` rules
- Trailing commas on multi-line collections

### Type hints

- Type-annotate all public function signatures and class attributes
- Use the built-in union syntax (`str | None`) available in Python 3.10+; avoid `Optional[X]`
- Use `X | None` instead of `Optional[X]`
- Use `list[X]`, `dict[K, V]`, `tuple[X, ...]` (lowercase generics, PEP 585)
- Import from `typing` only for constructs not yet in builtins (e.g. `Protocol`, `TypeAlias`, `TypeVar`)
- Avoid `Any`; if unavoidable, add a comment explaining why

### Imports

Standard order (enforced by ruff `I`):
1. Standard library
2. Third-party packages (`PySide6`, `cv2`, `numpy`, etc.)
3. First-party workspace packages (`lovi_core`, `lovi_vision`, `lovi_ui`, `lovi_platform`, `lovi_desktop`)
4. Relative imports within the same package (use sparingly — prefer absolute intra-package imports)

### Naming conventions

| Construct | Convention | Examples |
|---|---|---|
| Packages / modules | `snake_case` | `lovi_core`, `frame_pipeline`, `settings_service` |
| Classes | `PascalCase` | `MainWindow`, `FramePipeline`, `AppController` |
| Functions / methods | `snake_case` | `start()`, `set_zoom()`, `select_camera()` |
| Variables / fields | `snake_case` | `zoom_level`, `device_id`, `filter_mode` |
| Constants | `UPPER_SNAKE_CASE` | `DEFAULT_ZOOM`, `MAX_FRAME_QUEUE_SIZE` |
| Enum members | `UPPER_SNAKE_CASE` | `FilterMode.NORMAL`, `FilterMode.HIGH_CONTRAST` |
| Private attributes | single leading underscore | `_pipeline`, `_settings` |
| Type aliases | `PascalCase` | `FrameArray`, `DeviceId` |

### Data models

Use `@dataclass` (or `@dataclass(frozen=True)` for value objects) for plain data containers.
Use `str, Enum` as the base for string-valued enums so members serialize naturally:

```python
from dataclasses import dataclass
from enum import Enum

class FilterMode(str, Enum):
    NORMAL = "normal"
    HIGH_CONTRAST = "high_contrast"

@dataclass(frozen=True)
class CameraDevice:
    device_id: str
    display_name: str
```

### Docstrings

Use Google-style docstrings for all public classes, methods, and functions:

```python
def set_zoom(self, level: float) -> None:
    """Set the zoom magnification level.

    Args:
        level: Zoom factor in the range [1.0, 8.0].

    Raises:
        ValueError: If level is outside the supported range.
    """
```

Module-level docstrings are optional but recommended for public API modules.

### Error handling

- Raise specific built-in exceptions (`ValueError`, `RuntimeError`) with clear messages
- Keep recoverable errors (camera disconnect, bad settings) handled at the `AppController` level
- Surface user-facing status through `SessionState` / `StatusBarPresenter`; log technical detail separately
- Restore safe defaults when persisted settings are invalid; do not crash on bad config
- Never silently swallow exceptions; at minimum log the traceback

---

## Architecture and engineering priorities

1. Accessibility and ease of use.
2. Low latency and predictable behavior on Raspberry Pi hardware.
3. Offline-first operation for the main workflow.
4. Clear separation between UI, application logic, and vision processing.
5. Small, testable components with typed Python interfaces.

### Rules

- Keep UI code in UI-focused modules; do not embed frame-processing logic inside widgets.
- Keep camera capture, frame processing, and inference behind explicit interfaces.
- Prefer composition over deep inheritance.
- Avoid blocking the UI thread with camera I/O, frame processing, or model inference.
- Prefer bounded queues and frame dropping over unbounded buffering.
- Avoid repeated full-frame copies unless necessary.
- No hidden global state for camera, settings, or filters.
- No tight coupling between the GUI and OpenCV internals.
- Make optional ML features easy to disable; they must not affect the core path.
- No mandatory cloud calls or network-dependent core features.

---

## Implementation guidance

When adding a feature:
1. Map it to one or more requirements in the SRS.
2. Identify the affected components in the technical design.
3. Keep the implementation minimal for the requested scope.
4. Update docs when the behavior or architecture meaningfully changes.
5. Add or update tests where practical.

When fixing a bug:
1. Reproduce or reason about the failure mode.
2. Fix the smallest responsible surface area.
3. Preserve existing user behavior unless the behavior is itself the bug.
4. Add regression protection where practical.

---

## UX principles

- Controls must be easy to discover and forgiving to use.
- Prefer large, readable labels and keyboard shortcuts for frequent actions.
- Avoid visual clutter and unnecessary modal interactions.
- Error messages should be explicit and actionable.
- The default state should be safe and useful.

---

## Definition of done

A change is complete when:

- It aligns with the SRS and technical design.
- It preserves or improves usability for a low-vision workflow.
- It does not block the UI thread unnecessarily.
- `ruff check`, `ruff format --check`, and `mypy` pass with no errors.
- Relevant tests are added or updated and the suite passes.
- Documentation is consistent with the implementation.
