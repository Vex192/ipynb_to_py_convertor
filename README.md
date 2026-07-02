# ipynb to py convertor

> **Disclaimer:** This tool converts Jupyter notebooks to Python scripts but does not guarantee that the resulting `.py` files will run without manual review. Output depends on the notebook contents, and users should verify converted code before use.

A clean notebook-to-Python converter with a standalone Tkinter GUI.

## Description

This tool reads `.ipynb` notebooks, converts markdown and raw cells into Python comments, preserves code cells as executable Python code, and writes `.py` files alongside the originals.

It is designed to work on Windows, macOS, and Linux with standard Python and Tkinter support.

The GUI can process one or more selected notebook files, or an entire folder of notebooks. It searches recursively for `.ipynb` files and skips `.ipynb_checkpoints`.

> **Important:** The converter preserves notebook code and commentary, but it does not execute or validate the converted Python. Always review the generated `.py` files before using them in production.

## Prerequisites

- Python 3.8 or newer installed
- `tkinter` available in the Python installation
- No additional Python packages are required for normal use
- No internet connection is needed for conversion

The script now checks for `tkinter` at startup. If it is missing, it will attempt to install the `tk` package automatically and then exit with instructions if installation is not possible.

### Windows

1. Install Python from https://www.python.org/downloads/
2. During installation, enable "Add Python to PATH"
3. `tkinter` is included by default with the standard Python installer

### macOS

1. Install Python from https://www.python.org/downloads/ or use Homebrew:

```bash
brew install python
```

2. `tkinter` is usually included with the standard Python installer

### Linux

1. Install Python and Tkinter through your distribution package manager

Ubuntu/Debian:

```bash
sudo apt update
sudo apt install python3 python3-tk
```

Fedora/CentOS:

```bash
sudo dnf install python3 python3-tkinter
```

Arch Linux:

```bash
sudo pacman -S python tk
```

## Usage

Run the GUI from the folder containing your notebooks:

```bash
python ipynb_to_py_convertor_gui.py
```

If your system uses `python3`, run:

```bash
python3 ipynb_to_py_convertor_gui.py
```

Then:

- select a folder or one or more `.ipynb` files
- confirm the conversion prompt when asked
- enable "Delete original .ipynb files" to remove notebooks after conversion
- enable "Overwrite existing .py files" to replace existing outputs
- click Convert

## Behavior

- Markdown/raw notebook cells become commented Python lines
- Code cells are preserved exactly as executable code
- Output files are written next to the source notebooks
- Existing `.py` files are preserved unless overwrite is enabled
- Original notebooks are kept unless deletion is selected

## Notes

- The converter is GUI-only and does not require a separate CLI script
- It uses only Python standard libraries: `json`, `pathlib`, and `tkinter`
- Use the GUI to browse folders or files and monitor progress in the log area
