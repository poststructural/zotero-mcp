# Revision-pass docx tools (Dec 1 2026)

Code only; no manuscript text lives here.

- `build_changes.py` reads a marked-up dashboard export (Word tracked changes) and writes a paragraph change list (replace / merge_next / delete, plus italics turned on).
- `apply_austin_edits.py` applies that list to the live strand .docx files, matching paragraphs by normalized full text. Dry run unless `--write`.
- `docxedit.py` shared helpers: set a paragraph's text while keeping run formatting, italicize a substring, delete a paragraph.
