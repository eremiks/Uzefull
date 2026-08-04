# ⚡ Uzefull Userbot (v0.1.0)

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Framework: Telethon](https://img.shields.io/badge/Framework-Telethon%201.35%2B-blueviolet.svg)](https://github.com/LonamiWebs/Telethon)

[![Architecture: Modular](https://img.shields.io/badge/Architecture-Modular%20%26%20Extensible-success.svg)](#architecture)

**Uzefull** is a modern, high-performance, modular Telegram userbot framework designed with clean architecture, robust security, hot reloading, and zero-compromise developer experience.

---

## 🌟 Key Features

* 🚀 **Modular Base Architecture**: Self-contained `BaseModule` extensions with auto-registering `@command` and priority `@listener` hooks.
* 🛡️ **Security Ecosystem**: Built-in PM Gatekeeper (`.pmsecurity`), dynamic user/chat blacklists & whitelists, and rate-limiting middleware.
* 🔄 **Hot Reloading & Plugin Management**: Install (`.install`), uninstall (`.uninstall`), enable (`.enable`), or disable (`.disable`) modules on the fly without restarting.
* 📊 **Media & Progress Tracking**: `ProgressTracker` callback with real-time transfer speeds, ETA, and progress bar visualization.
* 🤖 **AI Integrations**: Native LLM text generation (`.ai`, `.ask`) and text summarization (`.summarize`).
* 📦 **Backup & Migration**: Full database settings exporter (`.backup`) and importer (`.restore`).
* 💻 **System & File Management**: Execution terminal (`.sh`), directory navigation (`.ls`, `.cat`, `.pwd`, `.mkdir`, `.rm`), and hardware metrics (`.sysinfo`).

---

## ⚡ Quick Start

### 1. Standard Installation

```bash
# Clone the repository
git clone https://github.com/eremiks/Uzefull.git
cd Uzefull

# Create virtual environment and install
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -e .

# Copy environment settings
cp .env.example .env
```

Edit `.env` to include your Telegram `API_ID` and `API_HASH` (obtained from [my.telegram.org](https://my.telegram.org)).

Launch the userbot:
```bash
python -m userbot.core.startup
```

### 2. Docker Deployment

```bash
docker-compose up -d
```

---

## 📚 Documentation

* 🔌 [Plugin Authoring Guide](docs/PLUGINS.md)
* 🏛️ [Architecture Deep-Dive](docs/ARCHITECTURE.md)
* 🤝 [Contributing Guidelines](docs/CONTRIBUTING.md)
* 📜 [Changelog](CHANGELOG.md)

---

## 🛡️ License

Uzefull is open-source software licensed under the [MIT License](LICENSE).
