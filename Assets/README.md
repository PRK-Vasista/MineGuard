<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Assets — Technical Guide

## Folder structure

```
Assets/
├── Introduction.md          ← Purpose and scope of this directory
├── README.md                ← This file
├── Diagrams/
│   ├── Architecture.jpg     ← System block diagram
│   └── Data-FLOW.jpg        ← End-to-end data flow diagram
└── Uniform/
    ├── Prototype/           ← Physical vest prototype photos
    │   ├── Wearable Uniform for Coal Miner-Model.jpg
    │   ├── Wearable Uniform for Coal Miner-Model-02.jpg
    │   ├── Wearable Uniform for Coal Miner-Model-03.jpg
    │   └── Wearable Uniform for Coal Miner-Model-04.jpg
    └── Synthetic/           ← Rendered uniform concept images
        ├── Coal Miner Synthetic Uniform - 01.jpg
        └── Coal Miner Synthetic Uniform - 02.jpg
```

## Prerequisites

None. These are static image files (JPG). Any image viewer or browser can open them.

## How to use

### View diagrams

Open in any image viewer or embed in documentation:

```bash
xdg-open "Assets/Diagrams/Architecture.jpg"
xdg-open "Assets/Diagrams/Data-FLOW.jpg"
```

### View uniform photos

```bash
ls "Assets/Uniform/Prototype/"
ls "Assets/Uniform/Synthetic/"
```

## Quick reference — diagram usage

| File | Use in |
|------|--------|
| `Architecture.jpg` | High-level system overview (vest → MQTT → control room) |
| `Data-FLOW.jpg` | Telemetry path from sensors to dashboard |

## Running / testing

There is no executable code in this directory. No build or test steps apply.

## Related documentation

- Project overview: [../README.md](../README.md)
- Firmware (hardware): [../Firmware/README.md](../Firmware/README.md)
- Software (control room): [../Software/README.md](../Software/README.md)
