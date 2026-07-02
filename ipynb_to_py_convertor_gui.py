"""A standalone notebook-to-Python converter with a clean Tkinter UI."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _show_error_box(title: str, message: str) -> None:
    try:
        import tkinter as _tk
        from tkinter import messagebox as _messagebox

        root = _tk.Tk()
        root.withdraw()
        _messagebox.showerror(title, message)
        root.destroy()
        return
    except Exception:
        pass

    try:
        if sys.platform.startswith('win'):
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
            return
        if sys.platform == 'darwin':
            subprocess.run(
                [
                    'osascript',
                    '-e',
                    f'display alert "{title}" message "{message}" buttons {{"OK"}} default button "OK"',
                ],
                check=False,
            )
            return
        subprocess.run(['zenity', '--error', '--title', title, '--text', message], check=False)
    except Exception:
        pass
    print(f'{title}: {message}', file=sys.stderr)


def _try_install_tk() -> bool:
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'tk'], check=True)
        return True
    except Exception:
        return False


try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk
except ModuleNotFoundError:
    if _try_install_tk():
        try:
            import tkinter as tk
            from tkinter import filedialog, messagebox, scrolledtext, ttk
        except Exception:
            pass

    if 'tk' not in globals():
        message = (
            'The Python module tkinter is required to run this GUI.\n'
            'The script attempted to install it automatically, but it is still unavailable.\n\n'
            'Please install Python with Tkinter support or use your OS package manager to install it.\n\n'
            'Windows/macOS: install Python from https://www.python.org/downloads/\n'
            'Ubuntu/Debian: sudo apt install python3 python3-tk\n'
            'Fedora/CentOS: sudo dnf install python3 python3-tkinter\n'
            'Arch Linux: sudo pacman -S python tk\n'
        )
        _show_error_box('Tkinter required', message)
        sys.exit(1)


DEFAULT_NOTEBOOK_SUFFIX = '.ipynb'
DEFAULT_OUTPUT_SUFFIX = '.py'


class Tooltip:
    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.tip_window: tk.Toplevel | None = None
        widget.bind('<Enter>', self.show_tip)
        widget.bind('<Leave>', self.hide_tip)

    def show_tip(self, _event: tk.Event) -> None:
        if self.tip_window or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 10
        self.tip_window = tk.Toplevel(self.widget)
        self.tip_window.wm_overrideredirect(True)
        self.tip_window.wm_geometry(f'+{x}+{y}')
        label = tk.Label(
            self.tip_window,
            text=self.text,
            justify='left',
            background='#ffffe0',
            relief='solid',
            borderwidth=1,
            padx=6,
            pady=4,
        )
        label.pack()

    def hide_tip(self, _event: tk.Event) -> None:
        if self.tip_window:
            self.tip_window.destroy()
            self.tip_window = None


def normalize_source(source) -> list[str]:
    if source is None:
        return []
    if isinstance(source, str):
        return source.splitlines(keepends=True)
    if isinstance(source, list):
        return [str(item) for item in source]
    return []


def commentify_lines(lines: list[str]) -> list[str]:
    output: list[str] = []
    for line in lines:
        text = line.rstrip('\n').replace('&quot;', '"')
        output.append('#' if text == '' else f'# {text}')
    return output


def convert_notebook_to_python(notebook_path: Path) -> str:
    with notebook_path.open('r', encoding='utf-8') as handle:
        notebook = json.load(handle)

    cells = notebook.get('cells', [])
    output_lines: list[str] = []

    for cell in cells:
        if not isinstance(cell, dict):
            continue
        cell_type = cell.get('cell_type')
        source_lines = normalize_source(cell.get('source'))
        if cell_type in {'markdown', 'raw'}:
            output_lines.extend(commentify_lines(source_lines))
            output_lines.append('')
        elif cell_type == 'code':
            output_lines.extend(line.rstrip('\n') for line in source_lines)
            output_lines.append('')

    return '\n'.join(output_lines).rstrip() + '\n'


def find_notebooks(root: Path) -> list[Path]:
    if root.is_file() and root.suffix == DEFAULT_NOTEBOOK_SUFFIX:
        return [root]
    return [path for path in sorted(root.rglob(f'*{DEFAULT_NOTEBOOK_SUFFIX}')) if '.ipynb_checkpoints' not in path.parts]


class ConverterApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title('ipynb to py convertor')
        self.resizable(False, False)

        self.folder_path = tk.StringVar(value='')
        self.delete_notebooks = tk.BooleanVar(value=False)
        self.force_overwrite = tk.BooleanVar(value=False)
        self.status_text = tk.StringVar(value='Ready to convert notebooks.')

        self._setup_style()
        self._build_ui()

    def _setup_style(self) -> None:
        style = ttk.Style(self)
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass
        style.configure('Header.TLabel', font=('TkDefaultFont', 12, 'bold'))
        style.configure('Status.TLabel', foreground='gray25')
        style.configure('TButton', padding=(8, 4))
        style.configure('TLabel', padding=(0, 2))
        style.configure('TCheckbutton', padding=(0, 2))

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)

        frame = ttk.Frame(self, padding=16)
        frame.grid(row=0, column=0, sticky='nsew')
        frame.columnconfigure(0, weight=1)

        ttk.Label(frame, text='ipynb to py convertor', style='Header.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(
            frame,
            text='Convert Jupyter notebooks to Python scripts on Windows, macOS, and Linux.',
            wraplength=520,
        ).grid(row=1, column=0, sticky='w', pady=(0, 12))

        input_frame = ttk.LabelFrame(frame, text='Source selection', padding=12)
        input_frame.grid(row=2, column=0, sticky='we')
        input_frame.columnconfigure(0, weight=1)

        ttk.Label(input_frame, text='Notebook folder or files:').grid(row=0, column=0, sticky='w')
        ttk.Entry(input_frame, textvariable=self.folder_path, width=60).grid(
            row=1,
            column=0,
            sticky='we',
            pady=(4, 8),
        )

        buttons_frame = ttk.Frame(input_frame)
        buttons_frame.grid(row=2, column=0, sticky='we')
        buttons_frame.columnconfigure(0, weight=1)
        buttons_frame.columnconfigure(1, weight=1)

        browse_button = ttk.Button(buttons_frame, text='Browse folder...', command=self.browse_folder)
        browse_button.grid(row=0, column=0, sticky='we', padx=(0, 6))
        file_button = ttk.Button(buttons_frame, text='Select files...', command=self.browse_files)
        file_button.grid(row=0, column=1, sticky='we')

        options_frame = ttk.LabelFrame(frame, text='Options', padding=12)
        options_frame.grid(row=3, column=0, sticky='we', pady=(12, 0))

        self.delete_check = ttk.Checkbutton(
            options_frame,
            text='Delete original .ipynb files',
            variable=self.delete_notebooks,
        )
        self.delete_check.grid(row=0, column=0, sticky='w')

        self.force_check = ttk.Checkbutton(
            options_frame,
            text='Overwrite existing .py files',
            variable=self.force_overwrite,
        )
        self.force_check.grid(row=1, column=0, sticky='w')

        action_frame = ttk.Frame(frame)
        action_frame.grid(row=4, column=0, sticky='we', pady=(12, 0))
        action_frame.columnconfigure(0, weight=1)
        action_frame.columnconfigure(1, weight=1)

        convert_button = ttk.Button(action_frame, text='Convert', command=self.convert_notebooks)
        convert_button.grid(row=0, column=0, sticky='we', padx=(0, 6))
        quit_button = ttk.Button(action_frame, text='Quit', command=self.quit)
        quit_button.grid(row=0, column=1, sticky='we')

        ttk.Separator(frame, orient='horizontal').grid(row=5, column=0, sticky='we', pady=12)

        ttk.Label(frame, text='Conversion log:', anchor='w').grid(row=6, column=0, sticky='w')
        self.log_text = scrolledtext.ScrolledText(frame, width=78, height=12, state='disabled', wrap='word')
        self.log_text.grid(row=7, column=0, pady=(4, 0), sticky='we')

        self.status_label = ttk.Label(frame, textvariable=self.status_text, style='Status.TLabel')
        self.status_label.grid(row=8, column=0, sticky='we', pady=(8, 0))

        Tooltip(browse_button, 'Browse a folder containing Jupyter notebooks')
        Tooltip(file_button, 'Select one or more .ipynb notebook files')
        Tooltip(convert_button, 'Convert found notebooks to .py files')
        Tooltip(self.delete_check, 'Remove original notebooks after conversion')
        Tooltip(self.force_check, 'Overwrite any existing .py files')

    def browse_folder(self) -> None:
        path = filedialog.askdirectory(title='Select notebook folder')
        if path:
            self.folder_path.set(path)

    def browse_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title='Select notebook files',
            filetypes=[('Jupyter Notebook', '*.ipynb')],
        )
        if paths:
            self.folder_path.set(';'.join(paths))

    def convert_notebooks(self) -> None:
        selection = self.folder_path.get().strip()
        if not selection:
            messagebox.showwarning('Path required', 'Please select a notebook folder or one or more notebook files first.')
            return

        if not messagebox.askyesno('Confirm conversion', 'Start converting the selected notebook(s)?'):
            return

        selected_paths = [part.strip() for part in selection.split(';') if part.strip()]
        notebook_paths: list[Path] = []

        for item in selected_paths:
            path = Path(item)
            if not path.exists():
                messagebox.showerror('Invalid path', f'The selected path does not exist: {path}')
                return
            if path.is_file():
                if path.suffix != DEFAULT_NOTEBOOK_SUFFIX:
                    messagebox.showerror('Invalid file', f'Please select a valid .ipynb notebook file: {path}')
                    return
                notebook_paths.append(path)
            elif path.is_dir():
                notebook_paths.extend(find_notebooks(path))
            else:
                messagebox.showerror('Invalid selection', f'Please select a folder or a .ipynb file: {path}')
                return

        if not notebook_paths:
            messagebox.showinfo('No notebooks found', 'No .ipynb files were found in the selected location.')
            return

        converted = 0
        errors = 0
        self.status_text.set('Converting notebooks...')
        self.log('Starting conversion...')

        for notebook_path in notebook_paths:
            output_path = notebook_path.with_suffix(DEFAULT_OUTPUT_SUFFIX)
            if output_path.exists() and not self.force_overwrite.get():
                self.log(f'Skipped existing file: {output_path}')
                continue

            try:
                output_text = convert_notebook_to_python(notebook_path)
            except Exception as exc:
                self.log(f'ERROR: Failed to convert {notebook_path}: {exc}')
                errors += 1
                continue

            output_path.write_text(output_text, encoding='utf-8')
            self.log(f'Converted: {notebook_path.name} -> {output_path.name}')
            converted += 1

            if self.delete_notebooks.get():
                try:
                    notebook_path.unlink()
                    self.log(f'Deleted original: {notebook_path.name}')
                except OSError as exc:
                    self.log(f'ERROR: Failed to delete {notebook_path.name}: {exc}')
                    errors += 1

        summary = f'Done: converted {converted} notebook(s).'
        if self.delete_notebooks.get():
            summary += ' Deleted originals.'
        if errors:
            summary += f' Completed with {errors} error(s).'
        self.log(summary)
        messagebox.showinfo('Conversion complete', summary)

    def log(self, message: str) -> None:
        self.log_text.configure(state='normal')
        self.log_text.insert('end', message + '\n')
        self.log_text.configure(state='disabled')
        self.log_text.yview('end')


if __name__ == '__main__':
    app = ConverterApp()
    app.mainloop()
