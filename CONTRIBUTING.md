# Contributing to Veritas Timechain Suite

Thank you for contributing to the sovereign open-source ecosystem. This document outlines the engineering guidelines, testing standards, and pull request workflow for the Veritas Timechain Suite.

---

## 1. Development Principles

1. **Zero-Trust by Default:** Never commit plaintext seeds, keys, passwords, or test secrets to version control.
2. **Cryptographic Rigor:** All cryptographic functions must adhere to standard specifications (BIP-340, BIP-341, BIP-386, BIP-47, RFC 3161, NIST SP 800-132). Never invent custom stream ciphers or hash modifications.
3. **Performance First:** The 3D UI render loop must maintain a sustained 60 FPS without exceeding 5% average CPU usage on standard desktop hardware. Do not allocate heap objects (e.g. `QImage`, `QPainterPath`) inside the per-frame `paintEvent`.
4. **Clean Code & Comments:** Preserve architectural rationale in docstrings. Keep functions modular and maintainable.

---

## 2. Environment Setup

```bash
# Clone repository
git clone https://github.com/adepthus/Veritas-Timechain-Widget.git
cd Veritas-Timechain-Widget/___QT

# Create virtual environment (Python >= 3.8)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
pip install pytest
```

---

## 3. Running Test Suites

Before submitting any Pull Request, ensure that all test suites pass with zero errors:

```bash
# Run core crypto, identity, and engine tests
python3 -m pytest test_identity_engine.py test_crypto_vectors.py test_preset_manager.py test_entropy_bip39.py -v

# Run UI tests in headless offscreen mode
QT_QPA_PLATFORM=offscreen python3 -m pytest test_cube_ui.py -v
```

---

## 4. Pull Request Checklist

- [ ] All new cryptographic or serialization logic includes unit tests.
- [ ] Code passes syntax and style validation (`python3 -m py_compile *.py`).
- [ ] No regression in rendering performance or memory footprint.
- [ ] Documentation (`README.md`, `ARCHITECTURE.md`, `SECURITY.md`) is updated if features are modified.
