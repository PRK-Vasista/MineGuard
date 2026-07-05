<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Software — Introduction

## What is this directory?

The **Software** folder contains the **MineGuard Control Room** — the production Python application that receives vest telemetry, runs proprietary safety intelligence algorithms, and serves a web dashboard for mine supervisors.

## Why is it kept?

This is the brain of MineGuard on the surface (control room) side. It:

- Ingests live data from vests via **MQTT** (field) or **USB serial** (lab)
- Computes the **MineGuard Safety Index (MSI)** and five-tier risk classification
- Runs **MineGuard Pulse** pre-alerts, evacuation priority, zone inference, and personal baselines
- Stores all telemetry in SQLite with a full incident audit trail
- Serves a real-time **control room dashboard** and REST API

## What it contains

| Item | Purpose |
|------|---------|
| **Run Control Room.py** | Single entry point to start the application |
| **MineGuard Control Room/** | Production Python package (Config, Core, Services, Web, Utils) |
| **Documentation/** | Architecture, API, deployment, and Software Suite reference |

## MineGuard Software Suite (in this folder)

| Capability | Description |
|------------|-------------|
| MSI scoring | Composite 0–100 safety index per vest |
| MineGuard Pulse | Predictive pre-alerts on rising gas trends |
| Fleet intelligence | Fleet MSI and tier aggregation |
| Evacuation priority | Ranked urgency with supervisor actions |
| Zone inference | Cross-vest localized hazard detection |
| Personal baselines | Per-miner deviation from normal MSI |
| Offline reconciliation | Telemetry gap detection and tagging |
| Shift Safety Report | Auto-generated JSON operational report |

## Who should read this?

- Python developers extending the control room or API
- DevOps engineers deploying MineGuard on a control room PC
- Supervisors and integrators connecting MQTT / serial data sources

For installation, configuration, API endpoints, and testing, see **[README.md](README.md)** in this directory.
