<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Data — Introduction

## What is this directory?

The **Data** folder stores all project-related datasets and local runtime output for **MineGuard**. It separates **reference research data** (used for analysis and threshold validation) from **operational runtime data** (generated when the control room software runs).

## Why is it kept?

- **Research/** — public/reference datasets on coal mine accidents, environmental samples, coal composition, and methane recovery. These informed sensor selection and alert threshold design.
- **Runtime/** — local SQLite database and log files created by the MineGuard Control Room. Kept on disk for development but **not pushed to Git** (gitignored).

## What it contains

| Subfolder | Purpose | In Git? |
|-----------|---------|---------|
| **Research/** | CSV, TXT, XLSX, ZIP archives of mining safety datasets | Yes |
| **Runtime/** | `mineguard.db`, `mineguard.log` — live telemetry storage | No (gitignored) |

## Research datasets overview

| Dataset | Location | Description |
|---------|----------|-------------|
| Mine accidents | `Research/Mine Accidents/` | MSHA accident records (TXT) |
| Coal dust samples | `Research/Coal Dust Samples/` | ~50k coal dust sample records |
| Area environmental samples | `Research/Area Environmental Samples/` | Regional environmental data |
| Coal composition | `Research/Coal Composition/` | Fundamental coal composition CSV |
| Methane recovery | `Research/Methane Recovery/` | International methane recovery database |
| Archives | `Research/Archives/` | ZIP backups of larger datasets |

## Who should read this?

- Data analysts extending MineGuard thresholds or ML models
- Developers understanding why specific PPM limits were chosen
- Anyone reproducing research referenced in the project

For folder structure, prerequisites, and usage, see **[README.md](README.md)** in this directory.
