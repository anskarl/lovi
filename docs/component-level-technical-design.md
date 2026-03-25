# Component-Level Technical Design

## 1. Purpose

This document describes a component-level technical design for **Lovi**, a Raspberry Pi-oriented desktop application that magnifies webcam input and applies assistive image filters for low-vision use cases.

The design emphasizes:

- low-latency live preview
- clear separation of responsibilities
- offline-first behavior
- maintainability for an open-source codebase
- compatibility with Python 3.12, PySide6, OpenCV, and `uv` workspaces

---

## 2. Architectural overview

Lovi is designed as a layered desktop application with explicit runtime boundaries between UI work and frame-processing work.

### 2.1 Layers

1. **UI Layer**  
   PySide6 windows, widgets, user actions, keyboard shortcuts, status display.

2. **Application Layer**  
   Orchestrates lifecycle, settings, use cases, and state transitions.

3. **Vision Layer**  
   Handles camera access, frame acquisition, image transformation, and optional lightweight inference.

4. **Platform Layer**  
   Encapsulates Raspberry Pi / Linux-specific concerns such as backend selection, environment checks, and packaging-specific adapters.

### 2.2 High-level component diagram

```mermaid
flowchart LR
    User[User] --> UI[PySide6 UI]
    UI --> App[Application Services]
    App --> Camera[Camera Service]
    Camera --> Pipeline[Frame Processing Pipeline]
    Pipeline --> Presenter[Preview Presenter]
    Presenter --> UI
    App --> Settings[Settings Service]
    App --> Platform[Platform Adapter]
    Pipeline --> OptionalModel[Optional Lightweight CV Model]
```

---

## 3. Runtime model

### 3.1 Threading strategy

The application should avoid performing camera reads and frame processing on the UI thread.

Recommended runtime model:

- **UI thread**
  - Qt event loop
  - widgets
  - input handling
  - rendering of already-processed preview frames

- **Capture / processing worker thread**
  - camera frame acquisition
  - frame normalization
  - filter execution
  - optional lightweight model inference
  - emission of processed frames to UI

### 3.2 Frame-flow policy

The system should prioritize freshness over completeness.

Recommended policy:

- use a small bounded queue or latest-frame buffer
- discard stale frames when processing falls behind
- never allow unbounded growth in queued frame data
- keep model inference optional and bypassable

This is important for an assistive application because old frames are less useful than timely frames.

---

## 4. Proposed repository and workspace structure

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
│       ├── pyproject.toml
│       └── src/lovi_desktop/
├── packages/
│   ├── core/
│   │   ├── pyproject.toml
│   │   └── src/lovi_core/
│   ├── vision/
│   │   ├── pyproject.toml
│   │   └── src/lovi_vision/
│   ├── ui/
│   │   ├── pyproject.toml
│   │   └── src/lovi_ui/
│   └── platform/
│       ├── pyproject.toml
│       └── src/lovi_platform/
└── tests/
    ├── unit/
    ├── integration/
    └── performance/
```

### 4.1 Rationale

- **apps/desktop** contains the executable application composition root.
- **packages/core** contains shared domain models, configuration, and use-case logic.
- **packages/vision** isolates OpenCV and future CV-specific processing.
- **packages/ui** holds reusable presentation logic and widgets.
- **packages/platform** isolates Linux / Raspberry Pi specific concerns.

This layout supports `uv` workspaces while keeping boundaries explicit for both humans and coding agents.

---

## 5. Component design

## 5.1 UI Layer components

### 5.1.1 MainWindow

**Responsibilities**
- Own the main application shell.
- Arrange preview, controls, and status widgets.
- Route high-level user actions to the application controller.

**Inputs**
- User actions: zoom, filter change, camera selection, exit.
- View model updates from the application layer.

**Outputs**
- UI events / commands to the controller.
- Rendered preview frame and status text.

### 5.1.2 PreviewWidget

**Responsibilities**
- Display the latest processed frame.
- Resize content to fit the window according to display policy.
- Avoid performing image processing logic.

### 5.1.3 ControlPanel

**Responsibilities**
- Expose explicit controls for zoom, filter mode, and camera actions.
- Optionally expose freeze or snapshot actions in later iterations.

### 5.1.4 ShortcutManager

**Responsibilities**
- Register and manage keyboard shortcuts for frequent actions.
- Keep shortcuts centralized and discoverable.

### 5.1.5 StatusBarPresenter

**Responsibilities**
- Show camera status, active filter, zoom level, and runtime warnings.

---

## 5.2 Application Layer components

### 5.2.1 AppController

**Responsibilities**
- Coordinate startup, shutdown, and interaction between services.
- Translate UI actions into use-case execution.
- Own the main runtime state machine.

**Key methods**
- `start()`
- `stop()`
- `select_camera(device_id)`
- `set_zoom(level)`
- `set_filter(filter_mode)`
- `retry_camera()`

### 5.2.2 SessionState

**Responsibilities**
- Hold the current user-facing state:
  - selected camera
  - current zoom
  - active filter
  - preview availability
  - error state

### 5.2.3 SettingsService

**Responsibilities**
- Load and save persisted application settings.
- Provide validated defaults when saved settings are absent or invalid.

**Persisted data**
- last selected camera
- preferred zoom
- preferred filter mode
- window geometry or basic layout settings

### 5.2.4 DeviceDiscoveryService

**Responsibilities**
- Enumerate candidate camera devices.
- Provide device metadata for presentation and selection.

---

## 5.3 Vision Layer components

### 5.3.1 CameraService

**Responsibilities**
- Open and close the selected webcam.
- Read raw frames from OpenCV.
- Expose a safe interface independent of the UI toolkit.

**Key concerns**
- backend selection
- resolution setup
- recovery from device failure
- resource cleanup

### 5.3.2 FramePipeline

**Responsibilities**
- Accept raw frames and return processed frames ready for display.
- Apply ordered processing stages consistently.

**Recommended pipeline stages**
1. frame acquisition
2. normalization / color space preparation
3. zoom / crop transform
4. filter application
5. optional post-processing
6. conversion to a UI-displayable image format

### 5.3.3 ZoomProcessor

**Responsibilities**
- Apply effective magnification by cropping and scaling according to policy.
- Keep the behavior deterministic and testable.

### 5.3.4 FilterEngine

**Responsibilities**
- Apply named display transformations.

**Initial filters**
- `normal`
- `grayscale`
- `high_contrast`

**Design note**  
Filter application should be implemented as explicit functions or strategy objects rather than as conditionals spread across the UI.

### 5.3.5 FrameDispatcher

**Responsibilities**
- Deliver only the newest processed frame to the UI.
- Enforce bounded buffering or latest-frame semantics.

### 5.3.6 OptionalInferenceService

**Responsibilities**
- Run lightweight model-based frame analysis when enabled.
- Return auxiliary information such as document region candidates.
- Remain isolated from the mandatory preview path.

**Important constraint**  
If enabled, inference must not be allowed to degrade the baseline reading experience beyond acceptable limits. The application should support disabling it entirely.

---

## 5.4 Platform Layer components

### 5.4.1 PlatformAdapter

**Responsibilities**
- Encapsulate Linux / Raspberry Pi-specific choices and checks.
- Provide environment-aware defaults for camera backend or tuning values.
- Centralize packaging or runtime environment hooks when needed.

### 5.4.2 DiagnosticsService

**Responsibilities**
- Collect startup diagnostics relevant to the local environment.
- Report issues such as unavailable camera, unsupported resolution, or dependency mismatch.

---

## 6. Data contracts and models

## 6.1 Core domain models

```python
from dataclasses import dataclass
from enum import Enum
from typing import Optional

class FilterMode(str, Enum):
    NORMAL = "normal"
    GRAYSCALE = "grayscale"
    HIGH_CONTRAST = "high_contrast"

@dataclass
class CameraDevice:
    device_id: str
    display_name: str

@dataclass
class AppSettings:
    selected_camera_id: Optional[str]
    zoom_level: float
    filter_mode: FilterMode

@dataclass
class FrameMetadata:
    width: int
    height: int
    timestamp_ms: int
```

These models belong in `packages/core`, not inside the UI package.

---

## 7. End-to-end interaction flows

## 7.1 Startup flow

```mermaid
sequenceDiagram
    participant U as User
    participant MW as MainWindow
    participant AC as AppController
    participant SS as SettingsService
    participant DS as DeviceDiscoveryService
    participant CS as CameraService
    participant FP as FramePipeline

    U->>MW: Launch app
    MW->>AC: start()
    AC->>SS: load settings
    AC->>DS: list devices
    AC->>CS: open selected/default camera
    CS-->>AC: camera opened
    AC->>FP: start processing loop
    FP-->>MW: processed preview frames
```

## 7.2 Zoom change flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as ControlPanel
    participant AC as AppController
    participant FP as FramePipeline

    U->>UI: Increase zoom
    UI->>AC: set_zoom(level)
    AC->>FP: update zoom configuration
    FP-->>UI: subsequent frames reflect new zoom
```

## 7.3 Camera failure flow

```mermaid
sequenceDiagram
    participant CS as CameraService
    participant AC as AppController
    participant UI as MainWindow

    CS-->>AC: read/open failure
    AC-->>UI: enter explicit error state
    UI-->>AC: retry or select another camera
```

---

## 8. Key design decisions

## 8.1 Separate capture/processing from UI

**Decision**  
Camera and image-processing work should live outside the UI thread.

**Reason**  
This prevents UI stalls and makes the pipeline testable independently of Qt widgets.

## 8.2 Prefer deterministic image processing for MVP

**Decision**  
The initial feature set should be implemented with OpenCV operations rather than with model-based processing.

**Reason**  
Grayscale, thresholding, contrast enhancement, and zoom are well-served by deterministic processing and are lighter for Raspberry Pi hardware.

## 8.3 Optional inference must be isolated

**Decision**  
Any Hugging Face model integration should sit behind `OptionalInferenceService`.

**Reason**  
This keeps the core product usable without model downloads, higher memory use, or slower frame paths.

## 8.4 Use explicit state rather than implicit widget state

**Decision**  
The application layer should hold canonical session state.

**Reason**  
This reduces UI coupling and simplifies testing, persistence, and future features such as freeze frame.

---

## 9. Error handling strategy

### 9.1 Recoverable errors
- camera unavailable at startup
- camera disconnected during use
- unsupported resolution selection
- settings file parse issues

### 9.2 Error-handling principles
- fail with explicit, user-readable messages
- keep retry paths simple
- restore safe defaults when persisted settings are invalid
- log technical details separately from user-facing messages when logging exists

---

## 10. Performance strategy

### 10.1 Primary levers
- moderate default capture resolution
- bounded frame buffering
- minimal frame copies
- simple filters in the hot path
- optional inference executed conditionally or at reduced frequency

### 10.2 Suggested optimization order
1. reduce unnecessary conversions and copies
2. tune capture resolution
3. simplify filter implementations
4. decouple inference frequency from preview frame rate
5. benchmark on target Raspberry Pi hardware

### 10.3 Metrics worth measuring
- effective preview FPS
- end-to-end preview latency
- CPU utilization
- memory footprint
- startup time
- camera recovery time after failure

---

## 11. Testing strategy by component

### 11.1 Unit tests
- filter functions
- zoom calculations
- settings validation
- state transitions in `AppController`

### 11.2 Integration tests
- camera service abstraction with test doubles or sample video input
- pipeline-to-presenter integration
- settings load/save path
- startup and shutdown orchestration

### 11.3 Performance tests
- frame pipeline throughput on Raspberry Pi target hardware
- latency impact of each filter mode
- impact of optional inference when enabled

---

## 12. Requirement-to-component mapping

| Requirement group | Main components |
|---|---|
| Startup/shutdown | MainWindow, AppController, CameraService, SettingsService |
| Camera input | DeviceDiscoveryService, CameraService |
| Live preview | FramePipeline, FrameDispatcher, PreviewWidget |
| Magnification | ZoomProcessor, AppController, ControlPanel |
| Filters | FilterEngine, FramePipeline, ControlPanel |
| Status/error feedback | SessionState, StatusBarPresenter, MainWindow |
| Persistence | SettingsService |
| Optional intelligent assistance | OptionalInferenceService, FramePipeline |

---

## 13. Recommended implementation order

1. Create core models and settings service.
2. Implement `CameraService` with clean open/close/read lifecycle.
3. Implement `FramePipeline` with normal, grayscale, and high-contrast modes.
4. Build `MainWindow`, `PreviewWidget`, and `ControlPanel`.
5. Add `AppController` to connect UI and services.
6. Add persistence and camera selection.
7. Add integration and performance tests.
8. Evaluate optional freeze frame and snapshot support.
9. Add optional lightweight inference only after baseline performance is validated.

---

## 14. Open design questions

These should be decided during implementation planning:

1. What default capture resolution gives the best usability/performance trade-off on the target Pi device?
2. Should zoom be center-crop based, pointer-guided, or both?
3. Which high-contrast implementation is most readable for the expected use cases?
4. Should freeze frame be part of MVP or the first post-MVP increment?
5. Which packaging strategy is preferred for distribution on Raspberry Pi Linux?

---

## 15. Summary

This design keeps Lovi small, modular, and practical. The architecture protects UI responsiveness, isolates frame-processing concerns, and leaves room for future assistive capabilities without forcing heavyweight dependencies into the MVP path.
