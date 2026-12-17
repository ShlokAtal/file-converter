# Changelog

## 0.3.2

- JPEG files can be converted to JPG, and JPG to JPEG; TIF and TIFF convert to each other. These are copies with the new name, so no quality is lost.

## 0.3.1

- PDF converts to Word (DOCX), HTML, Markdown, PNG, JPG, and TIFF, as well as TXT, without LibreOffice
- Word output from a PDF keeps the text and page breaks, not the layout or pictures
- Added pypdfium2 to requirements.txt for rendering PDF pages
- Word is now the default format for PDF files
- 66 automated tests

## 0.3.0

- Redesigned window: one Files card with a list, one Convert card with an aligned options form, and one footer
- The format is chosen from a dropdown, so it is always visible
- A status line under the options explains why conversion is unavailable, in red
- Help, then Supported formats, lists every conversion the app offers
- Files can be removed one at a time, with the Delete key, or all at once
- Removed the preview thumbnail to keep the layout simple

## 0.3.0

- Window redesigned from scratch:
  - the Convert button is in a fixed footer, so it stays visible on small screens
  - the button names the format, for example "Convert to JPG" or "Combine to PDF"
  - a status line always explains why Convert is disabled or what will happen
  - sections use one card layout and one form layout, so labels and controls line up
  - formats are chosen from a dropdown instead of pills
  - clicking the drop area opens the file picker, and Ctrl+O works too
- Tests cover the Convert button's visibility at the minimum window size and the alignment of the sections

## 0.2.0

- Batch conversion of up to 20 files at once, with a progress bar and a Stop button
- Combine up to 20 files into one output: images and PDFs to PDF, PDFs or Word to TXT, CSV, JSON, and XLSX into one table
- Word to TXT and HTML without LibreOffice; Word and PowerPoint to PDF and other formats when LibreOffice is installed
- Video and audio conversions with ffmpeg, including extracting audio from video
- Clear stored copies button, showing how much space the app uses
- Output folder, theme, and other settings are remembered
- Help menu with About; menus follow the app theme
- Scanned PDFs show a clear message instead of an empty file
- CSV files open correctly in Excel (byte-order mark added)
- Ragged CSV rows keep their extra values
- Startup errors are shown in a message box and written to error.log
- Error messages are shorter and do not show internal file names

## 0.1.0

- Image conversions (PNG, JPG, WebP, BMP, GIF, TIFF)
- CSV, JSON, and Excel conversions
- Drag and drop, previews, light and dark themes, private mode
