# Software Requirements Specification (SRS)

## 1. Introduction

### 1.1 Purpose

This document specifies the functional and non-functional requirements for **Lovi**, an assistive desktop application that uses a webcam to magnify printed text and apply visual enhancements for people with low vision.

### 1.2 Scope

Lovi is intended to run on Linux-based Raspberry Pi systems and provide a practical, easy-to-use visual aid for reading text in books, documents, labels, and similar physical media. The system captures live video from a webcam, displays a magnified view, and allows the user to apply image-processing filters such as grayscale and high contrast.

The product is expected to be open source and designed for maintainability, portability within the Linux ecosystem, and future extension.

### 1.3 Definitions and abbreviations

- **MVP**: Minimum Viable Product
- **UI**: User Interface
- **CV**: Computer Vision
- **FPS**: Frames per Second
- **Pi**: Raspberry Pi
- **Low vision user**: A person with reduced visual acuity or contrast sensitivity who benefits from magnification or visual enhancement

### 1.4 References

- Project README
- Component-Level Technical Design
- Python 3.12, PySide6, OpenCV ecosystem documentation

### 1.5 Document overview

This document covers product context, user needs, functional requirements, non-functional requirements, constraints, and acceptance-oriented criteria for the first implementation phase of Lovi.

---

## 2. Overall description

### 2.1 Product perspective

Lovi is a standalone desktop application. 
**It is not dependent on cloud services for its core workflow**. 
The application will use a local webcam as its primary input device and a display attached to the Raspberry Pi as its primary output device.

### 2.2 Product goals

The product shall:

- Help users inspect printed text more comfortably through real-time magnification.
- Improve readability through simple visual enhancements.
- Offer an interface that is easy to understand and use repeatedly.
- Perform acceptably on Raspberry Pi hardware.
- Support future extensions without major architectural rework.

### 2.3 User classes and characteristics

#### Primary users
- People with low vision who need magnification and contrast enhancement to read physical text.

#### Secondary users
- Caregivers, family members, teachers, or support staff who may help configure or start the application.

### 2.4 User environment

Typical usage scenarios include:

- Reading a printed document on a desk under a stationary webcam.
- Inspecting medicine labels or household packaging.
- Reading books, bills, forms, and handwritten notes where magnification and contrast help.

### 2.5 Assumptions and dependencies

- A compatible webcam is connected and recognized by Linux.
- The Raspberry Pi system has sufficient CPU/GPU resources for the selected resolution and filter configuration.
- The user interacts through keyboard, mouse, touchscreen, or a combination.
- Internet connectivity is not required for the core experience.

### 2.6 Constraints

- The implementation language is Python 3.12.
- The desktop UI framework is PySide6.
- Real-time image processing is implemented primarily with OpenCV.
- Optional CV/AI features must use lightweight models suitable for Raspberry Pi-class devices.
- The application must remain useful even when optional AI functionality is unavailable.

---

## 3. User needs and product principles

### 3.1 Key user needs

Users need to:

- See text at a larger scale.
- Improve the visual distinction between foreground and background.
- Use the software with minimal setup and cognitive overhead.
- Trust that the software responds quickly and predictably.
- Recover easily from errors such as missing camera input.

### 3.2 Product principles

The product shall be guided by these principles:

- **Accessibility first**: frequent actions must be easy to discover and perform.
- **Low latency**: visual feedback must feel immediate enough for practical reading.
- **Simplicity over novelty**: core usability is more important than advanced features.
- **Offline-first**: the core workflow must not depend on network access.
- **Extensibility**: optional future features must not compromise the MVP architecture.

---

## 4. Functional requirements

### 4.1 Startup and shutdown

**FR-01. Application startup**  
The system shall launch into the main application window and initialize the last-used or default camera configuration.

**FR-02. Graceful camera initialization failure**  
If the camera cannot be opened, the system shall show an explicit error state and allow the user to retry, change device selection, or exit.

**FR-03. Graceful shutdown**  
The system shall release camera resources and terminate cleanly when the user exits the application.

### 4.2 Camera input

**FR-04. Camera acquisition**  
The system shall acquire live video frames from a connected webcam using the OpenCV capture interface.  
The capture loop shall run on a dedicated worker thread so that frame acquisition does not block the UI event loop.  
The system shall read frames continuously while the camera is open and the application is running.

**FR-05. Device enumeration**  
The system shall enumerate all camera devices available on the host system at startup.  
Enumeration shall probe candidate device indices or paths and report only those that can be successfully opened.  
If no devices are found the system shall enter the error state described in FR-02 rather than leaving the UI in an ambiguous blank state.

**FR-06. Device selection**  
The system shall allow the user to select a camera from the set of enumerated devices when more than one device is present.  
The selected device shall become active immediately; the previously open device shall be released before the new one is opened.  
If the selected device cannot be opened the system shall enter the error state described in FR-02 and retain the previously active device where possible.

**FR-07. Resolution configuration**  
The system shall request a capture resolution from the device at open time.  
The application shall use a platform-appropriate default resolution when no explicit preference has been persisted; this default shall be conservative enough to maintain an acceptable frame rate on the target Raspberry Pi hardware.  
If the device does not support the requested resolution the system shall accept the resolution the driver negotiates and continue operation without error.

**FR-08. Camera disconnection handling**  
If the camera is disconnected or fails while the application is running, the system shall detect the failure within a reasonable number of frame read attempts and transition to the error state.  
The error state shall display a clear user-facing message and offer a retry action as specified in FR-02.  
The system shall not crash or freeze the UI when the camera is lost mid-session.

**FR-09. Camera resource management**  
The system shall release the camera device handle whenever the camera is closed, including on shutdown, device switch, and error recovery.  
No camera handle shall remain open after the application exits.  
Releasing a camera that is already closed shall be a safe no-operation.

### 4.3 Live preview and magnification

**FR-10. Live preview display**  
The system shall display a live view of the current camera feed in a dedicated preview area within the main window.  
The preview area shall scale the processed frame to fill the available display space while preserving the frame's aspect ratio; no cropping of the processed output shall occur during display scaling.  
When no camera is active the preview area shall show a clear placeholder that communicates the camera status rather than a blank or undefined region.

**FR-11. Frame delivery to the UI**  
Processed frames shall be delivered to the preview widget on the UI thread via a bounded latest-frame mechanism.  
The system shall deliver only the most recently processed frame when the UI thread is ready; frames that arrive while the UI is still rendering the previous frame shall be discarded rather than queued.  
This ensures the displayed image remains timely and that the frame buffer does not grow without bound.

**FR-12. Continuous update while active**  
The system shall update the preview continuously and without explicit user action while the camera is open and the application is in the foreground.  
The update rate shall be limited by the camera's capture rate and the processing capacity of the host hardware; the system shall not artificially cap or throttle the rate below what the hardware can sustain.

**FR-13. Magnification range and step**  
The system shall support a magnification range of 1× (no magnification) to 8× inclusive.  
The system shall provide discrete zoom steps; the step size shall be consistent and small enough that each increment produces a perceptible but not disorienting change for the user.  
Attempting to increase magnification beyond 8× or decrease it below 1× shall have no effect; the value shall clamp silently at the limit without displaying an error.

**FR-14. Magnification mechanism**  
Magnification shall be implemented by cropping a centred region of the captured frame and scaling the cropped region up to the output resolution, rather than by optical zoom or post-display CSS scaling.  
The crop region shall be centred on the frame at all zoom levels.  
The crop-and-scale approach shall be deterministic: the same zoom level applied to the same input frame shall always produce the same output frame.

**FR-15. Magnification control actions**  
The system shall provide explicit actions to increase magnification, decrease magnification, and reset magnification to the default level of 1×.  
These actions shall be accessible via on-screen controls and keyboard shortcuts as specified in FR-26.  
Each action shall take effect on the next rendered frame with no perceptible lag relative to normal UI responsiveness.

**FR-16. Magnification persistence**  
The current zoom level shall be included in the settings saved on shutdown as specified in FR-29.  
On next launch the system shall restore the persisted zoom level rather than defaulting to 1×.

### 4.4 Visual enhancements

**FR-17. Normal mode**  
The system shall provide a normal viewing mode that displays the captured frame without any colour or contrast transformation beyond what is required to render it on screen.  
Normal mode shall be the default active mode on first launch and after a settings reset.

**FR-18. Grayscale filter**  
The system shall provide a grayscale viewing mode that converts the colour frame to a single-channel luminance representation rendered as shades of grey.  
The conversion shall preserve relative luminance so that text and background regions that differ in brightness remain distinguishable after the transformation.

**FR-19. High-contrast filter**  
The system shall provide a high-contrast viewing mode that increases the visual separation between dark and light regions of the frame to improve the legibility of printed text.  
The implementation shall use a deterministic image processing operation (such as adaptive thresholding or contrast-limited histogram equalisation) applied consistently to every frame.  
The result shall make dark text on a light background — and light text on a dark background — more readable than the normal or grayscale modes for users with reduced contrast sensitivity.

**FR-20. Filter pipeline position**  
Filter transformations shall be applied in the frame processing pipeline after the zoom crop-and-scale step and before conversion to the UI-displayable image format, as defined in the component design.  
Filters shall operate on the full zoomed frame, not on the raw captured frame, so that the visual enhancement is applied to exactly what the user sees.

**FR-21. Exclusive filter policy**  
The system shall enforce a mutually exclusive filter policy: exactly one of the defined filter modes — normal, grayscale, or high-contrast — is active at any time.  
Selecting a filter mode that is already active shall have no effect.

**FR-22. Filter switching**  
The system shall allow the user to switch between filter modes while the preview is running, without pausing, restarting, or re-opening the camera.  
The new filter shall take effect on the next processed frame; no visible freeze or flash shall occur during the transition.  
Filter switching shall be accessible via on-screen controls and keyboard shortcuts as specified in FR-26.

**FR-23. Filter determinism**  
Each filter shall produce the same output frame when given the same input frame and the same mode.  
Filter implementations shall contain no state that accumulates across frames, except where an algorithm inherently requires it (such as temporal smoothing); in that case the state shall be bounded and documented.

**FR-24. Filter persistence**  
The active filter mode shall be included in the settings saved on shutdown as specified in FR-29.  
On next launch the system shall restore the persisted filter mode rather than defaulting to normal.

### 4.5 User interaction

**FR-25. On-screen controls**  
The system shall provide an always-visible control panel containing explicit controls for the following actions: increase zoom, decrease zoom, reset zoom, select filter mode, and select camera device.  
Each control shall be labelled with text that describes its action; icon-only controls without a visible text label are not permitted for these primary actions.  
Controls shall be large enough and spaced far enough apart to be operated comfortably by users with reduced fine motor precision.  
The control panel shall remain accessible regardless of the preview content and shall not be obscured by the preview image.

**FR-26. Keyboard shortcuts**  
The system shall provide keyboard shortcuts for the following actions as a minimum:

| Action | Shortcut |
|---|---|
| Increase zoom | `+` or `=` |
| Decrease zoom | `-` |
| Reset zoom to 1× | `0` |
| Switch to normal mode | `1` |
| Switch to grayscale mode | `2` |
| Switch to high-contrast mode | `3` |
| Exit the application | `Ctrl+Q` |

Shortcuts shall be active whenever the main window has focus and shall not require the control panel to be visible or focused.  
Each shortcut shall be registered in a single, centralised location so that the full set can be inspected and modified without searching across widget code.  
Shortcut conflicts with the host operating system or window manager reserved bindings shall be avoided.

**FR-27. Status bar**  
The system shall display a persistent status bar in the main window that shows at minimum the following information at all times:

- the active filter mode by name
- the current zoom level expressed as a multiplier (e.g. 2.0×)
- the current camera status (active, opening, disconnected, or error)

The status bar shall update immediately whenever any of these values changes; it shall not require a user action to refresh.  
When the camera is in the error state the status bar shall include a brief description of the failure.

**FR-28. Error messages**  
When a recoverable error occurs — including camera open failure, mid-session disconnection, and unrecognised device — the system shall display a user-facing message that:

- states what went wrong in plain language without technical identifiers or stack traces
- indicates what the user can do next (retry, select a different device, or dismiss)
- does not block or freeze the preview of a still-active camera stream if one exists

Error messages shall be dismissible by the user.  
Where a retry action is available it shall be presented as an explicit button adjacent to the message, consistent with FR-02 and FR-08.  
The same error shall not be shown repeatedly in a tight loop; if a retry attempt fails the message shall be refreshed rather than duplicated.

### 4.6 Settings and persistence

**FR-29. Settings persistence**  
The system shall persist user settings to the local filesystem and restore them on the next launch without requiring any action from the user.  
Settings shall be saved automatically on shutdown as part of the normal exit sequence defined in FR-03; no explicit "save" action shall be required from the user.  
A failure to write the settings file — for example due to a permission error or a full filesystem — shall be logged and silently ignored; it shall not prevent the application from shutting down cleanly.

**FR-30. Stored preferences**  
The following values shall be included in the persisted settings:

| Field | Description |
|---|---|
| Selected camera | Device id of the last-used camera, if one was successfully opened |
| Zoom level | The zoom multiplier at the time of shutdown, as specified in FR-16 |
| Filter mode | The active filter mode at the time of shutdown, as specified in FR-24 |

Additional preferences such as window geometry may be persisted but are not required for the MVP.

**FR-31. Settings storage location**  
The settings file shall be stored in the user's configuration directory following the XDG Base Directory convention: `$XDG_CONFIG_HOME/lovi/settings.json`, falling back to `~/.config/lovi/settings.json` when `XDG_CONFIG_HOME` is not set.  
The application shall create the directory if it does not already exist; it shall not require the user to create it manually.

**FR-32. Safe defaults on first launch**  
When no settings file exists — including on first launch — the system shall start with safe built-in defaults: zoom level 1×, normal filter mode, and no pre-selected camera.  
The absence of a settings file shall not produce an error message or prevent the application from starting.

**FR-33. Resilience to corrupt or partial settings**  
If the settings file exists but cannot be parsed, or contains values that are out of range or unrecognised, the system shall fall back to safe defaults for the affected fields individually and continue loading any valid fields that are present.  
A partially valid file shall be as useful as possible; the system shall not discard all settings because one field is invalid.  
The application shall not crash or display an error to the user when settings are malformed; the condition shall be recorded in the application log only.

### 4.7 Optional near-term features

The following are recommended but not required for the first MVP build.

**FR-34. Freeze frame**  
The system should allow the user to freeze the current frame for closer inspection.

**FR-35. Snapshot capture**  
The system should allow the user to save a still image.

**FR-36. Brightness / contrast adjustments**  
The system should provide simple manual tuning controls for brightness and contrast.

### 4.8 Optional future intelligent assistance

The following are explicitly out of scope for the core MVP but may be added later.

**FR-37. Document-aware assistance**  
The system may use a lightweight vision model for tasks such as document region detection or auto-cropping.

**FR-38. Intelligent feature isolation**  
Any intelligent-assistance feature shall remain optional and disable-able without breaking core application functionality.

---

## 5. Non-functional requirements

### 5.1 Performance

**NFR-01. Interactive responsiveness**  
The system shall respond to user input quickly enough to remain practical for assistive reading.

**NFR-02. Preview smoothness**  
The live preview should maintain a usable frame rate under normal operating conditions on the target Raspberry Pi system.

**NFR-03. Bounded latency**  
The system shall prefer dropping stale frames over building large processing backlogs.

**NFR-04. Startup time**  
The application should reach an operable state within a few seconds under normal conditions.

### 5.2 Usability and accessibility

**NFR-05. Low-complexity workflow**  
The main reading workflow shall be usable with a small number of clear controls.

**NFR-06. Readable UI**  
The UI shall use readable text, adequate spacing, and clearly labeled controls.

**NFR-07. Forgiving interaction**  
Frequently used actions shall be reversible or easy to reset.

### 5.3 Reliability

**NFR-08. Stable operation**  
The application shall operate continuously for typical reading sessions without crashing.

**NFR-09. Resource cleanup**  
Camera handles and worker resources shall be released on shutdown and restart.

### 5.4 Maintainability

**NFR-10. Modular design**  
The implementation shall separate UI concerns, application orchestration, and vision processing.

**NFR-11. Testability**  
Core non-UI logic shall be testable without requiring a live camera wherever practical.

**NFR-12. Documentation**  
Requirements and architectural decisions shall be documented and kept aligned with implementation.

### 5.5 Portability and deployment

**NFR-13. Primary platform**  
The primary supported platform shall be Linux on Raspberry Pi.

**NFR-14. Controlled dependencies**  
Dependencies shall remain lightweight and compatible with deployment on resource-constrained hardware.

### 5.6 Privacy and security

**NFR-15. Local-first processing**  
Live video frames shall be processed locally for the core workflow.

**NFR-16. No mandatory cloud dependency**  
The system shall not require transmission of captured images to external services for basic operation.

---

## 6. External interface requirements

### 6.1 User interface

The UI shall provide:

- a main preview area
- zoom controls
- filter controls
- camera status feedback
- a settings or preferences entry point
- an exit action
- optional shortcut hints for key actions

### 6.2 Hardware interfaces

- USB or CSI camera supported by Linux and accessible through the selected OpenCV backend
- Display and user input devices appropriate to the Raspberry Pi environment

### 6.3 Software interfaces

- Linux camera stack accessible via OpenCV-compatible backend
- PySide6 event loop and widget system
- Local filesystem for settings persistence and optional captured images

---

## 7. Acceptance criteria summary

The MVP is acceptable when all of the following are true:

1. The application launches and shows a main window.
2. A working webcam can be opened and displayed.
3. The user can increase and decrease magnification.
4. The user can switch among normal, grayscale, and high-contrast display modes.
5. The UI remains responsive during normal use.
6. Runtime failures are surfaced with clear messages.
7. User preferences persist across restarts.
8. The application runs on the intended Raspberry Pi Linux environment.

---

## 8. Out of scope for MVP

The following are out of scope unless explicitly added later:

- cloud-connected OCR as a required feature
- mandatory account systems or remote services
- complex document understanding pipelines
- broad image-editing functionality unrelated to assistive reading
- hardware-specific custom drivers beyond normal Linux/OpenCV support

---

## 9. Requirement traceability starter map

| Requirement | Primary component area |
|---|---|
| FR-01 to FR-03 | App shell, lifecycle controller |
| FR-04 to FR-09 | Camera service, device discovery service |
| FR-10 to FR-16 | Preview widget, frame pipeline, zoom processor, frame dispatcher |
| FR-17 to FR-24 | Filter pipeline, filter engine |
| FR-25 to FR-28 | Main window, control panel, status model |
| FR-29 to FR-33 | Settings service |
| FR-34 to FR-36 | Optional near-term features |
| FR-37 to FR-38 | Optional inference service |
| NFR-01 to NFR-04 | Threading model, bounded queues, pipeline efficiency |
| NFR-10 to NFR-12 | Package structure, tests, documentation |
