# Contributing to Uzefull Userbot

Thank you for considering contributing to **Uzefull**!

---

## 🛠️ Development Setup

1. Fork and clone the repository:
   ```bash
   git clone https://github.com/eremiks/Uzefull.git
   cd Uzefull
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -e ".[dev]"
   ```

3. Run the test suite:
   ```bash
   pytest
   ```

---

## 📋 Release Checklist

Before tagging or publishing a release, ensure all checklist steps are completed:

- [ ] `pytest`
- [ ] `python -m build`
- [ ] `pip install .`
- [ ] `uzefull` starts
- [ ] Docker image builds
- [ ] `docker compose up` works
- [ ] README installation verified
- [ ] CHANGELOG updated
- [ ] Version bumped
- [ ] Git tag created
- [ ] Release workflow tested

