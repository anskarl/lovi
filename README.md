# Lovi

Lovi is an open-source assistive desktop application that uses a webcam to magnify text and enhance readability for people with low vision. Running on Linux-based Raspberry Pi devices and implemented in Python, it provides real-time visual adjustments such as zoom, grayscale, and high-contrast filtering in an interface designed to be practical and easy to use. The goal of Lovi is to offer an affordable, accessible, and extensible tool for everyday reading and visual assistance.


## Goals

- Make printed text easier to inspect through live video magnification.
- Provide a small, intuitive interface that can be used with minimal training.
- Run reliably on Raspberry Pi-class hardware.
- Keep the implementation maintainable and extensible for future assistive features.


## Technology baseline

- **Language:** Python 3.12
- **GUI:** PySide6
- **Computer vision:** OpenCV
- **Optional AI/CV:** lightweight Hugging Face vision model only when justified by value and Raspberry Pi resource limits
- **Project management:** `uv` with workspaces
- **Target platform:** Mainly Linux on Raspberry Pi, as well as other Linux and MacOS machines.


## Documentation

- **Software Requirements Specification:** `docs/software-requirements-specification.md`
- **Component-level technical design:** `docs/component-level-technical-design.md`


## Architecture direction

The codebase is intended to follow a layered structure:

- **UI layer** for PySide6 windows, widgets, shortcuts, and state presentation.
- **Application layer** for orchestration, settings, and use-case logic.
- **Vision layer** for camera capture, frame processing, filters, and optional model inference.
- **Platform layer** for Linux / Raspberry Pi specific integration such as camera backends, environment checks, and packaging.

This separation makes it easier to evolve the software without coupling camera logic to UI code.


## Development principles

- Accessibility and usability come before visual complexity.
- Keep the critical path lightweight; prefer deterministic image processing over heavy ML.
- Preserve offline-first behavior for the main experience.
- Optimize for low-latency feedback and graceful degradation on constrained hardware.
- Keep project documentation synchronized with implementation decisions.


## Initial implementation priorities

1. Camera preview and clean shutdown.
2. Zoom and image filters with real-time responsiveness.
3. Stable UI interactions and keyboard shortcuts.
4. Settings persistence.
5. Packaging and runtime validation on Raspberry Pi.

## Repository structure

```text
lovi/
├── AGENTS.md
├── README.md
├── docs/
│   ├── software-requirements-specification.md
│   └── component-level-technical-design.md
├── .opencode/
│   └── skills/
│       └── lovi-maintainer/
│           └── SKILL.md
├── apps/
│   └── desktop/
├── packages/
│   ├── core/
│   ├── vision/
│   ├── platform/
│   └── ui/
└── tests/
    ├── unit/
    ├── integration/
    └── performance/
```

## Core capabilities

### MVP
- Live webcam preview.
- Adjustable magnification / zoom.
- Grayscale mode.
- High-contrast mode.
- Basic camera selection and startup error handling.
- Keyboard-accessible controls.
- Persistent user settings.

### Planned extensions
- Freeze frame for inspecting a stable image.
- Brightness / contrast tuning.
- Snapshot capture.
- Optional document-aware assistive features powered by a lightweight vision model.