# Graph Report - ArchiveApp  (2026-12-15)

## Corpus Check
- 56 files · ~49,767 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: .bak4c 5, .bak5 3, .bat 2)

## Summary
- 969 nodes · 2405 edges · 43 communities (28 shown, 15 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 379 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9e30b7db`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Archive
- .add_document
- TypeManager
- MainWindow
- AutoSuggestEntry
- selftest.py
- test_phase4b.py
- Office Document Archive System: Project Plan
- DocumentForm
- TagInput
- gui_smoke_phase2.py
- key
- Office Document Archive
- .add_document
- handoff_tool.py
- services.py
- sys
- test_phase4d.py
- main_window.py
- PendingWindow
- test_phase4b.py
- main
- Continuing the Archive project in a free Claude chat
- OcrDialog
- AGENTS.md
- CLAUDE.md
- dev/README.md
- HANDOFF - Office Document Archive
- ArchiveError
- test_phase5.py
- _rank
- test_phase3.py
- ocr.py
- type_dialogs.py
- Storage
- FieldBuilderDialog
- DocumentDialog
- WebDialog
- BackupDialog
- RecycleBin
- db.py

## God Nodes (most connected - your core abstractions)
1. `Archive` - 108 edges
2. `MainWindow` - 72 edges
3. `ArchiveError` - 57 edges
4. `DocumentForm` - 38 edges
5. `PendingWindow` - 28 edges
6. `key()` - 27 edges
7. `AutoSuggestEntry` - 26 edges
8. `norm()` - 25 edges
9. `ModalWindow` - 23 edges
10. `TypeManager` - 20 edges

## Surprising Connections (you probably didn't know these)
- `5. Architecture and conventions` --references--> `DocumentForm`  [INFERRED]
  HANDOFF.md → ui/add_dialog.py
- `5. Architecture and conventions` --references--> `DocumentPanel`  [INFERRED]
  HANDOFF.md → ui/add_dialog.py
- `5. Architecture and conventions` --references--> `MainWindow`  [INFERRED]
  HANDOFF.md → ui/main_window.py
- `10. The code graph (graphify)` --references--> `MainWindow`  [INFERRED]
  HANDOFF.md → ui/main_window.py
- `4. Data Model` --references--> `key()`  [INFERRED]
  docs/ARCHIVE_SYSTEM_PLAN.md → services.py

## Import Cycles
- None detected.

## Communities (43 total, 15 thin omitted)

### Community 0 - "Archive"
Cohesion: 0.10
Nodes (6): Archive, _now(), t_backup_status(), t_check_integrity(), t_field_management(), t_web_settings()

### Community 1 - ".add_document"
Cohesion: 0.14
Nodes (12): t_reopen(), fake_engine(), mkfile(), ocr_rows(), raises(), t_cancel(), t_deleted_and_purge(), t_empty_and_failed() (+4 more)

### Community 2 - "TypeManager"
Cohesion: 0.05
Nodes (11): ActivityLog, ask_choice(), ask_text(), AskText, ChoiceDialog, ModalWindow, CheckDialog, SettingsWindow (+3 more)

### Community 5 - "selftest.py"
Cohesion: 0.10
Nodes (23): check_archive(), check_browser_view(), check_data_folder(), check_libraries(), check_profile(), check_tesseract(), check_tk(), _free_port() (+15 more)

### Community 6 - "test_phase4b.py"
Cohesion: 0.10
Nodes (14): pump(), DuplicateFileError, sha256_file(), names(), put(), raises(), t_changed_file_rehashed(), t_dismiss_and_restore() (+6 more)

### Community 7 - "Office Document Archive System: Project Plan"
Cohesion: 0.08
Nodes (24): 10. Security and Compliance, 11. Backup and Continuity, 12. Office Readiness, 13. Open Decisions, 14. Next Step, 1. Overview, 2. Core Workflow, 3. Architecture (+16 more)

### Community 9 - "TagInput"
Cohesion: 0.13
Nodes (3): ImportDialog, FlowFrame, TagInput

### Community 10 - "gui_smoke_phase2.py"
Cohesion: 0.36
Nodes (5): drive_builder(), drive_new_type(), _grab_app(), mkpdf(), shot()

### Community 11 - "key"
Cohesion: 0.17
Nodes (5): _clean_options(), key(), norm(), _parse_date(), validate_value()

### Community 12 - "Office Document Archive"
Cohesion: 0.17
Nodes (11): Backup (do this weekly), Check the archive, Day to day, Files, If something goes wrong, Office Document Archive, Restore, Run (+3 more)

### Community 13 - ".add_document"
Cohesion: 0.14
Nodes (15): archive_files(), raises(), scan(), t_add_document(), t_atomic(), t_create_type(), t_delete_restore_purge(), t_duplicate_file() (+7 more)

### Community 14 - "handoff_tool.py"
Cohesion: 0.16
Nodes (23): ask(), build_bundle(), check_file(), copy_to_clipboard(), edit_error_text(), interactive(), interactive_milestone(), main() (+15 more)

### Community 15 - "services.py"
Cohesion: 0.11
Nodes (7): _grab_app(), shot(), _csv_safe(), format_value(), suggest_from_list(), open_with_default_app(), _text_box()

### Community 16 - "sys"
Cohesion: 0.12
Nodes (7): apply(), main(), main(), prepare(), load(), patch(), main()

### Community 17 - "test_phase4d.py"
Cohesion: 0.07
Nodes (25): t_audit(), t_audit_names(), t_audit(), t_audit_and_integrity(), CountCalls, mkfile(), mkpdf(), mkpng() (+17 more)

### Community 18 - "main_window.py"
Cohesion: 0.13
Nodes (3): _grab_app(), shot(), start_backup()

### Community 20 - "test_phase4b.py"
Cohesion: 0.19
Nodes (7): backup_root(), BackupError, check_destination(), list_snapshots(), restore_backup(), run_backup(), main()

### Community 21 - "main"
Cohesion: 0.15
Nodes (5): main(), app_dir(), default_data_dir(), apply(), _family()

### Community 22 - "Continuing the Archive project in a free Claude chat"
Cohesion: 0.22
Nodes (8): Continuing the Archive project in a free Claude chat, End of session (paste into the chat before you stop), First message (copy, then fill the <...>), Rules, Shortcut, Suggested order of work, What to attach, When something fails

### Community 27 - "HANDOFF - Office Document Archive"
Cohesion: 0.15
Nodes (12): 11. Keeping this handoff current (do this at every milestone), 12. Chat rules, 13. Milestone log, 1. What this is, 2. Status, 3. Environment (user's machine), 4. Decisions and why (the part the code graph cannot show), 6. Data model (schema version 2) (+4 more)

### Community 28 - "ArchiveError"
Cohesion: 0.28
Nodes (8): ArchiveError, put(), raises(), t_import_basic(), t_import_duplicates(), t_import_failures_and_cancel(), t_import_required_type(), t_scan_folder()

### Community 29 - "test_phase5.py"
Cohesion: 0.05
Nodes (35): client(), free_port(), mkfile(), mkpng(), raises(), setup_docs(), t_autostart(), t_lan_addresses() (+27 more)

### Community 30 - "_rank"
Cohesion: 0.14
Nodes (4): _rank(), t_seed(), t_suggest_types(), t_tags()

### Community 31 - "test_phase3.py"
Cohesion: 0.17
Nodes (15): DuplicateError, InUseError, _like(), raises(), scan(), t_backup_and_restore(), t_delete_type(), t_merge_types() (+7 more)

### Community 32 - "ocr.py"
Cohesion: 0.17
Nodes (7): extract_text(), find_tesseract(), make_engine(), engine(), OcrUnavailable, _pymupdf(), t_extract_text()

### Community 33 - "type_dialogs.py"
Cohesion: 0.18
Nodes (4): ask_new_type(), _center(), _make_modal(), NewTypeDialog

### Community 38 - "DocumentDialog"
Cohesion: 0.24
Nodes (4): 10. The code graph (graphify), 5. Architecture and conventions, sanitize_filename(), DocumentDialog

### Community 42 - "db.py"
Cohesion: 0.28
Nodes (3): connect(), migrate(), schema_version()

## Knowledge Gaps
- **15 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Archive` connect `Archive` to `.add_document`, `DocumentDialog`, `test_phase4b.py`, `db.py`, `key`, `.add_document`, `services.py`, `test_phase4d.py`, `main_window.py`, `main`, `OcrDialog`, `ArchiveError`, `test_phase5.py`, `_rank`, `test_phase3.py`?**
  _High betweenness centrality (0.196) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `Archive` (e.g. with `10. The code graph (graphify)` and `5. Architecture and conventions`) actually correct?**
  _`Archive` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `Archive` be split into smaller, more focused modules?**
  _Cohesion score 0.09716599190283401 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `TypeManager`, `selftest.py`, `DocumentDialog`, `WebDialog`, `RecycleBin`, `gui_smoke_phase2.py`, `db.py`, `main_window.py`, `PendingWindow`, `main`?**
  _High betweenness centrality (0.127) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `MainWindow` (e.g. with `10. The code graph (graphify)` and `5. Architecture and conventions`) actually correct?**
  _`MainWindow` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `.add_document` be split into smaller, more focused modules?**
  _Cohesion score 0.14461538461538462 - nodes in this community are weakly interconnected._
- **Why does `ArchiveError` connect `ArchiveError` to `Archive`, `.add_document`, `type_dialogs.py`, `TypeManager`, `test_phase4b.py`, `WebDialog`, `TagInput`, `RecycleBin`, `key`, `.add_document`, `services.py`, `test_phase4d.py`, `main_window.py`, `test_phase5.py`, `test_phase3.py`?**
  _High betweenness centrality (0.097) - this node is a cross-community bridge._