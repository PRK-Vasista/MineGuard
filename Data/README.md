<!--
Copyright (c) 2026 Rohith Kumar Vasista. All rights reserved.
MineGuard — Real-Time Health and Environment Monitoring System for Coal Miners.
-->

# Data — Technical Guide

## Folder structure

```
Data/
├── Introduction.md
├── README.md
├── Research/                          ← Version-controlled reference datasets
│   ├── Mine Accidents/
│   │   └── Accidents.txt              ← local only (gitignored, >100 MB)
│   ├── Coal Dust Samples/
│   │   ├── CoalDustSamples.txt        ← local only (gitignored, >100 MB)
│   │   └── COAL DUST SAMPLES -50000.xlsx
│   ├── Area Environmental Samples/
│   │   ├── AreaSamples.txt
│   │   └── AREA Samples.xlsx
│   ├── Coal Composition/
│   │   └── IMPORTANT AND FUNDAMENTAL DATASET.CSV
│   ├── Methane Recovery/
│   │   └── The International Coal Mine Methane Recovery...xlsx
│   └── Archives/
│       ├── Accidents.zip
│       ├── AreaSamples.zip
│       └── CoalDustSamples.zip
└── Runtime/                           ← Gitignored — created at runtime
    ├── mineguard.db                   ← SQLite telemetry database
    └── mineguard.log                  ← Application log (if configured)
```

## Prerequisites

| Tool | Purpose |
|------|---------|
| Python 3.10+ | Scripting / pandas for CSV and TXT analysis |
| pandas, openpyxl | Optional — for XLSX files |
| unzip | Extracting `Archives/*.zip` |

Install optional tools:

```bash
pip install pandas openpyxl
```

## How to explore datasets

### Text / CSV (no extra tools)

```bash
head -20 "Data/Research/Coal Composition/IMPORTANT AND FUNDAMENTAL DATASET.CSV"
head -5 "Data/Research/Area Environmental Samples/AreaSamples.txt"
# Accidents.txt is gitignored (>100 MB); use Archives/Accidents.zip locally or unzip first
```

### Excel files

```python
import pandas as pd
df = pd.read_excel("Data/Research/Coal Dust Samples/COAL DUST SAMPLES -50000.xlsx")
print(df.head())
```

### Archives

```bash
unzip -l "Data/Research/Archives/Accidents.zip"
unzip "Data/Research/Archives/Accidents.zip" -d /tmp/accidents
```

## Runtime data (control room)

When you run the MineGuard Control Room software, it automatically creates:

| File | Default path | Contents |
|------|--------------|----------|
| Database | `Data/Runtime/mineguard.db` | All vest readings, MSI snapshots, incidents |
| Log file | `Data/Runtime/mineguard.log` | Application logs |

Configure paths in project root `.env`:

```env
DATABASE_PATH=Data/Runtime/mineguard.db
LOG_FILE=Data/Runtime/mineguard.log
```

### Inspect runtime database

```bash
sqlite3 Data/Runtime/mineguard.db "SELECT COUNT(*) FROM readings;"
sqlite3 Data/Runtime/mineguard.db "SELECT device_id, msi, risk_tier FROM safety_snapshots ORDER BY id DESC LIMIT 5;"
```

## Quick start

1. Clone the repository — smaller `Research/` datasets are included; two large MSHA `.txt` files stay local (see `.gitignore`)
2. Run control room software — `Runtime/` is created automatically
3. Do not commit `Runtime/` — it is gitignored

## Running / testing

Research data requires no running code. To validate runtime DB after a test session:

```bash
source .venv/bin/activate
python "Software/Run Control Room.py"
# After ingesting test telemetry:
sqlite3 Data/Runtime/mineguard.db ".tables"
```

## Related documentation

- Software configuration: [../Software/Documentation/Configuration.md](../Software/Documentation/Configuration.md)
- Data formats (telemetry): [../Software/Documentation/Data Formats.md](../Software/Documentation/Data%20Formats.md)
- Project overview: [../README.md](../README.md)
