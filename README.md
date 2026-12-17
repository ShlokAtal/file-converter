# File Converter

A personal file converter that runs entirely on your computer. Your files are never uploaded.

## Features

- Images: PNG, JPG, WebP, BMP, GIF, TIFF. JPEG and JPG, and TIF and TIFF, convert to each other with no quality loss.
- Data: CSV, JSON, and Excel (XLSX), in any direction. CSV files open correctly in Excel.
- Word: DOCX to TXT or HTML (no extra programs needed)
- PDF to plain text (TXT), Word (DOCX), HTML, Markdown, and images (PNG and JPG show the first page; TIFF includes every page). These need no extra programs.
- PDF text formats keep the text and paragraphs, not the layout, fonts, or pictures. Scanned PDFs have no text, so text formats show a clear message; use an image format for them.
- Video: MP4, MOV, MKV, AVI, and WebM, converted between each other
- Audio: extract or convert MP3, WAV, M4A, AAC, OGG, and FLAC, including from video
- Batch conversion: convert up to 20 files at once, with a progress bar and a Stop button
- Combine up to 20 files into one output:
  - images and PDFs into one PDF
  - PDFs or Word files into one TXT
  - CSV, JSON, and XLSX files into one table
- Files list: drag and drop, Add files, Remove selected (or the Delete key), and Clear all
- Help, then Supported formats, lists every conversion the app offers
- Light and dark themes, remembered between sessions
- Private mode: converts a file without keeping a copy or a record of its name in the app
- Clear stored copies: see how much space the app uses and delete it
- Choose where converted files are saved, and the folder is remembered

With LibreOffice installed, the app also converts Word (DOCX, DOC, ODT, RTF) to PDF, DOCX, ODT, RTF, or HTML, and PowerPoint (PPTX, PPT, ODP) to PDF, PPTX, PPT, or ODP.

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`: PySide6, Pillow, platformdirs, openpyxl, pypdf, pypdfium2, and python-docx
- ffmpeg (optional), for video and audio conversions. Install it and make sure `ffmpeg` runs from a Command Prompt.
- LibreOffice (optional), for the extra Word and PowerPoint conversions. Without it, those options are hidden.

Images, data files, PDF to text, Word to TXT or HTML, and combining files work without ffmpeg or LibreOffice.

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

## If the app won't start

If the app fails to start, a message box shows the location of `error.log`. On Windows, the folder is `%LOCALAPPDATA%\FileConverter`. Type that in the File Explorer address bar to open it.

If `run.bat` says the virtual environment is missing, follow the install steps above first.

## Build the Windows app

```
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --windowed --name FileConverter --paths . fileconverter\__main__.py
```

The app is in `dist\FileConverter`. Zip that folder to share it. The build does not include ffmpeg or LibreOffice, so users who need video, Word, or PowerPoint conversions must install those programs.

## Run the tests

```
python -m pip install -r requirements-dev.txt
python -m pytest
```

Tests that need ffmpeg or LibreOffice are skipped if those programs are not installed.

## Privacy

- Files are processed on your computer. The app's code makes no network requests.
- Normal conversions keep a copy of the input file in the app's data folder and record it in a local index. Use Clear stored copies to delete them.
- Private mode keeps no copy and no record. Working files are deleted after each conversion.
- ffmpeg and LibreOffice run locally, and their temporary files are placed in the app's temporary folder where possible.

## Project layout

```
fileconverter/
  __main__.py     starts the app and reports startup errors
  app.py          creates the window and runs the app
  gui.py          window: file list, options, and footer
  combine.py      combines several files into one output
  process.py      runs ffmpeg and LibreOffice, with Stop support
  theme.py        light and dark colors
  jobs.py         runs one conversion
  registry.py     maps format pairs to converters
  store.py        local copies and index
  handlers/       conversion code for each format family
    images.py     image formats (Pillow)
    data.py       CSV, JSON, XLSX
    documents.py  Word, PowerPoint, PDF to text (python-docx, pypdf, LibreOffice)
    media.py      video and audio (ffmpeg)
tests/            automated tests
```

## Adding a format family

1. Create a file in `fileconverter/handlers/` with a `register(registry)` function.
2. Call it from `default_registry()` in `fileconverter/registry.py`.
3. Add tests in `tests/`.

## License

MIT License. See [LICENSE](LICENSE).
