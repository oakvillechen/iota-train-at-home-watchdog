# IOTA Train at Home Watchdog & Monitor Console

> A real-time monitoring, auto-restart watchdog, and deep cleanup utility designed for **IOTA Train at Home** (Bittensor Subnet Miner) on macOS.

---

## ✨ Features

- **官方实时活动**：每 60 秒读取 [Train at Home](https://trainathome.macrocosmos.ai/dashboard) 的 `/api/iota/miners?run_id=...`，在本机按完整 Hotkey 匹配。显示官方采样时间、激活次数、吞吐量和当前 Run 内按激活次数计算的排名（并列同名次）。最近 6 小时新增激活按后一次采样所在小时统计；首次采样、重新注册、计数回退或间隔超过 10 分钟不推算增量。活动历史单独保存在日志目录的 `dashboard_activity.json`，保留约 24 小时。激活次数不计入 Token 或收益；缺少 Token 采样时显示“暂无采样”。

- 🌐 **Cyber Cluster Dashboard (P0)**: 赛博朋克风格的多机云端监控大屏。每台矿工机器自动上报状态至 GitHub 仓库，可在 GitHub Pages 网页上集中实时查看多台机器的在线状态、Layer 阶段、近 6 小时贡献、测速带宽与实时终端日志。
- 🧟 **On-Chain Zombie State Detection (P0)**: Correlates local logs with on-chain `token_count` metrics. If local process is running and heartbeats are fresh but on-chain tokens stay flat for >2h while network tokens continue growing, triggers an amber/red warning banner with official guide links and restart advice (alert only, no auto-restart).
- 📊 **Ground Truth vs. Local Estimate & Live Rank (P0)**: Side-by-side display of on-chain confirmed tokens (`token_count`, ground truth), local forward pass token estimations, real-time miner ranking (e.g. `141/895`), and subnet health trends.
- 📡 **Orchestrator Allocation & Cache Monitoring (P1)**: Pinpoints miner allocation status (`Waiting for orchestrator` vs `Normal activation stream`), tracks tensor cache size (`Cache 0/16 Empty` vs `16/16 Full`), and monitors `all_layers_training` readiness.
- ⏳ **Daily 20:00 EDT Settlement Countdown (P1)**: Live countdown to 00:00 UTC / 20:00 EDT settlement cycle with current 24h contribution window delta and permanent payout status glossary (`settled`, `pending`, `forfeit`).
- 🔄 **Epoch-Aware Diagnostics & Anti-Frequent Restart (P2)**: Tracks current epoch runtime and idle epochs. Warns if restart attempts exceed 2 times within 2 hours, preventing unnecessary initialization delays.
- 🟢 **Real-Time Queue Tracking**: Instantly parses `/miner/register/status` to show current position, previous position, movement delta (e.g. `⬆ 前进 115 位`), and total wait duration without duplication.
- ⚡ **Auto-Crash & Freeze Watchdog**: Detects deadlocks, silent log freezes, or process drops and automatically recovers the miner with launch protection cooldowns.
- ☕ **macOS Anti-Sleep (caffeinate)**: Keeps GPU/MPS and network operations running at full speed when the screen turns off.
- 🧹 **One-Click Deep Cleanup & Reset**: Safely terminates background processes, wipes corrupt application cache/states/logs without deleting watchdog scripts, and restarts a fresh session.
- 🗑️ **Auto Expired Log Cleanup**: Automatically deletes log files older than the configured retention period (default: 2 days) on startup and every 6 hours.
- 🌙 **Modern Dark/Light UI**: Built with Tkinter, featuring customizable font sizes, log filtering, and one-click copy buttons for Hotkey / Coldkey.

---

## 🚀 Quick Start

### Option A: macOS App (Recommended)

Download `IOTA-Watchdog-macOS.zip` from the [latest Release](https://github.com/oakvillechen/iota-train-at-home-watchdog/releases/latest), unzip, and double-click **IOTA Watchdog.app**. Built zips are published only as Release assets (tagging `vX.Y.Z` triggers the build); they are no longer committed to the repository.

> **Note**: On first launch macOS may show a Gatekeeper warning. Right-click → Open to bypass.

### Option B: Launch GUI Monitor via Terminal

Simply double-click:
```bash
./start_watchdog.command
```
or run via Terminal:
```bash
python3 iota_watchdog_gui.py
```

### Option C: CLI / Headless Mode
For headless or background terminal environments:
```bash
python3 iota_watchdog.py
```

Routine heartbeat checks read backwards from the log tail (200 lines for CLI, 150 for GUI). The GUI replays up to 300 lines when opening a log, then follows new entries. Historical statistics still use earlier records.

### One-Click Deep Clean & Reset
```bash
./clean_iota_tah.command
```
*(Or use the `🧹 一键深度清理重置` button inside the GUI console)*

---

## ⚙️ Configuration

All settings are saved in `watchdog_config.json` and editable from the GUI:

| Setting | Default | Description |
|---|---|---|
| `max_stale_minutes` | 10 | Minutes without log output before declaring the process frozen |
| `cooldown_minutes` | 3 | Minutes of restart protection cooldown after a restart |
| `log_retention_days` | 2 | Days to keep old log files before auto-deletion |
| `netlog_retention_days` | 0 | Days to keep the IOTA client's large `*-netlog.log` files (0 = keep only today's) |
| `check_interval_seconds` | 15 | How often (seconds) to check process status |
| `caffeinate_enabled` | true | Keep macOS awake while running |
| `log_font_size` | 12 | Log viewer font size (adjustable via A+/A- buttons) |
| `telemetry_branch` | `telemetry` | Branch that holds cluster telemetry (`data/*.json`) |

The GitHub token for cluster sync is stored in the macOS Keychain (service `IOTA Watchdog GitHub Token`), not in `watchdog_config.json`; tokens from older versions are migrated automatically. Use a fine-grained PAT limited to this repository with **Contents: Read and write** and an expiry date.

### Cluster telemetry & encryption

- Each node writes `data/node-<hash>.json` to the `telemetry` branch. Every update replaces the branch with a single parentless snapshot commit, so telemetry no longer adds commits to `main`.
- Encrypted packets use AES-256-CBC with PBKDF2-SHA256 (100k iterations) plus an HMAC-SHA256 integrity tag (`v: 2`). The dashboard verifies the tag before decrypting.
- An encryption password of at least 8 characters is required (the old public default is rejected). Use the same password on every machine and in the dashboard.

---

## 🛠 File Structure

| File | Description |
|---|---|
| `iota_watchdog_gui.py` | Full Tkinter GUI watchdog console with real-time queue position parsing & control actions |
| `iota_watchdog.py` | CLI / Headless watchdog daemon |
| `start_watchdog.command` | Double-clickable macOS launcher script |
| `clean_iota_tah.command` | Deep cleanup script preserving watchdog tools |
| `build_app.sh` | Build script to package as macOS .app via PyInstaller |
| `iota_cluster_sync.py` | Encrypts node status and publishes it to the `telemetry` branch |
| `updater.py` | Release-based self-updater (SHA256 verified) |
| `net_ssl.py` | Certificate-verifying HTTPS context (system + Keychain CAs, works behind corporate proxies) |
| `secret_store.py` | macOS Keychain storage for the GitHub token |
| `iota_process.py` | Finds/stops IOTA processes by executable path (no name-based `pkill`) |
| `watchdog_config.py` | Config load/save and token migration |
| `AppIcon.icns` | macOS app icon |

---

## 🔨 Building from Source

```bash
./build_app.sh
```

Requires Python 3.8+ and PyInstaller (`pip3 install pyinstaller`).

Output: `dist/IOTA Watchdog.app` and `IOTA-Watchdog-macOS.zip`.

To publish a release, bump `version.txt`/`APP_VERSION` and push a `vX.Y.Z` tag; the `Build macOS app` workflow attaches the zip and `.sha256` to the Release that the in-app updater reads.

---

## ⚙️ Requirements

- macOS with Python 3.8+
- Tkinter (`python3 -m tkinter`)
- IOTA Train at Home App installed (`/Applications/IOTA Train at Home.app`)
