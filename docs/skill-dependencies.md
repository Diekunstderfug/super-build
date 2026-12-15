# Optional skill dependencies

Run the installer on the machine and account that will read PDFs. The same Python script supports Windows, Ubuntu and macOS. Python 3.12 is the common starting point. Use Windows App Installer for WinGet, Homebrew on macOS, or APT on Ubuntu when adding system packages. On Ubuntu, install `python3-venv` or the matching versioned venv package if your Python lacks venv support.

## Preview and install

Pick the packages needed for the task. Use `--apply` to install and `--doctor` to check availability.

| Flag | Provides |
| --- | --- |
| `--docling` | The pinned Docling Python package and CLI in a private virtual environment under `.multica/skill-tools` |
| `--models` | Docling plus its default model downloads. The installer prints the directory to pass as `--artifacts-path`. |
| `--poppler` | `pdftoppm` for page renders and `pdftotext` for selectable text |
| `--tesseract` | The Tesseract command-line tool and a check for English OCR data |

### Windows PowerShell

```powershell
py -3.12 scripts/install_skill_dependencies.py --docling --poppler --tesseract
py -3.12 scripts/install_skill_dependencies.py --docling --poppler --tesseract --apply
py -3.12 scripts/install_skill_dependencies.py --docling --poppler --tesseract --doctor
```

WinGet installs Poppler and Tesseract. Reopen PowerShell after installation if the current session cannot find the executables. If necessary, add their installed folders to your user PATH. Add `--models` if you want the models downloaded during setup.

### Ubuntu and macOS

```bash
python3.12 scripts/install_skill_dependencies.py --docling --poppler --tesseract
python3.12 scripts/install_skill_dependencies.py --docling --poppler --tesseract --apply
python3.12 scripts/install_skill_dependencies.py --docling --poppler --tesseract --doctor
```

Use `python3` if it points to Python 3.12. Ubuntu uses APT and may prompt for sudo. macOS uses Homebrew. Apple Silicon uses arm64 Python on macOS 14 or later for the current Docling pin. Intel Macs receive Docling 2.73.0 and its compatible parser and PyTorch wheels. Check `docling --help` on Intel because CLI syntax varies by release. See [Docling installation guidance](https://docling-project.github.io/docling/getting_started/installation/).

## Use the tools

- Run Docling from the absolute executable path printed by the installer. When using prefetched assets, pass the printed directory as `--artifacts-path`. Provision any additional models required by your chosen pipeline. For example, the default prefetch and standalone Tesseract do not configure every OCR engine or language. See [Docling model downloads and offline use](https://docling-project.github.io/docling/usage/advanced_options/).
- Test one PDF with selectable text and one representative scan if OCR is in scope. Check reading order, table values and equations against the original pages. See [PDF capabilities](pdf-capabilities.md#check-the-configured-worker-before-relying-on-it).
- The Linux workspace setup provisions pinned quality tools and optionally PDF and numerical libraries. Use this additional installer on the actual worker for Docling and native PDF tools. Manual skill import binds instructions and templates. The Windows and macOS examples provision the PDF tools independently of workspace setup.

Python package downloads and model prefetching need network access. Model downloads can be large. Use `--root` to choose a worker-accessible directory with enough space. A repeated apply reuses the environment. After an interrupted run, remove `.docling-install.lock` from that directory only after confirming the installer has exited, then run apply again.
