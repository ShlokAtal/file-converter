# File Converter

A personal file converter that runs entirely on your computer. Your files are never uploaded.

## Features

- Convert images between PNG, JPG, WebP, BMP, GIF, and TIFF
- Convert data files between CSV, JSON, and Excel (XLSX)
- Drag and drop files, with a preview for images
- Light and dark themes
- Private mode: converts a file without keeping a copy or a record of its name in the app
- Choose where converted files are saved

## Coming soon

- Documents: Word, PDF, and PowerPoint (requires LibreOffice)
- Video: MOV and other formats (requires ffmpeg)

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`: PySide6, Pillow, platformdirs, and openpyxl

## Install and run

Windows (Command Prompt):

```
cd file-converter
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m fileconverter
```

macOS and Linux:

```
cd file-converter
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m fileconverter
```

On Windows, after the setup above, you can also double-click `run.bat` to start the app.

## Run the tests

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

## Privacy

- Files are processed on your computer. The app's code makes no network requests.
- Normal conversions keep a copy of the input file in the app's data folder and record it in a local index.
- Private mode keeps no copy and no record. Working files are deleted after each conversion.

## Project layout

```
fileconverter/
  __main__.py     starts the app
  gui.py          window and layout
  theme.py        light and dark colors
  jobs.py         runs one conversion
  registry.py     maps format pairs to converters
  store.py        local copies and index
  handlers/       conversion code for each format family
tests/            automated tests
```

## Adding a format family

1. Create a file in `fileconverter/handlers/` with a `register(registry)` function.
2. Call it from `default_registry()` in `fileconverter/registry.py`.
3. Add tests in `tests/`.

## License

MIT License. See [LICENSE](LICENSE).