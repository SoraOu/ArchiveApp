# Graph Report - ArchiveApp  (2026-12-15)

## Corpus Check
- 55 files · ~46,945 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: .bak4c 5, .bak5 3, .bat 2)

## Summary
- 927 nodes · 2322 edges · 37 communities (27 shown, 10 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 383 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `e92fc24a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Archive
- .add_document
- TypeManager
- MainWindow
- DocumentDialog
- selftest.py
- test_phase4b.py
- Office Document Archive System: Project Plan
- .update_document
- TagInput
- gui_smoke_phase3.py
- services.py
- Office Document Archive
- .add_document
- handoff_tool.py
- main_window.py
- ModalWindow
- test_phase4d.py
- maintenance.py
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
- activity_log.py
- test_phase3.py
- ocr.py
- .add_files
- gui_smoke_phase3.py
- .check_integrity

## God Nodes (most connected - your core abstractions)
1. `Archive` - 108 edges
2. `MainWindow` - 72 edges
3. `ArchiveError` - 59 edges
4. `DocumentDialog` - 40 edges
5. `key()` - 27 edges
6. `AutoSuggestEntry` - 26 edges
7. `norm()` - 25 edges
8. `ModalWindow` - 23 edges
9. `PendingWindow` - 21 edges
10. `Preview` - 20 edges

## Surprising Connections (you probably didn't know these)
- `10. The code graph (graphify)` --references--> `MainWindow`  [INFERRED]
  HANDOFF.md → ui/main_window.py
- `5. Architecture and conventions` --references--> `MainWindow`  [INFERRED]
  HANDOFF.md → ui/main_window.py
- `10. The code graph (graphify)` --references--> `DocumentDialog`  [INFERRED]
  HANDOFF.md → ui/add_dialog.py
- `4. Data Model` --references--> `key()`  [INFERRED]
  docs/ARCHIVE_SYSTEM_PLAN.md → services.py
- `4. Data Model` --references--> `tag_id()`  [INFERRED]
  docs/ARCHIVE_SYSTEM_PLAN.md → test_phase3.py

## Import Cycles
- None detected.

## Communities (37 total, 10 thin omitted)

### Community 0 - "Archive"
Cohesion: 0.08
Nodes (8): Archive, _now(), t_reopen(), t_seed(), t_suggest_types(), t_backup_status(), t_read_only_archive(), t_web_settings()

### Community 1 - ".add_document"
Cohesion: 0.18
Nodes (11): make_engine(), fake_engine(), mkfile(), ocr_rows(), raises(), t_cancel(), t_deleted_and_purge(), t_empty_and_failed() (+3 more)

### Community 2 - "TypeManager"
Cohesion: 0.08
Nodes (5): CheckDialog, SettingsWindow, TagManager, FieldDialog, TypeManager

### Community 4 - "DocumentDialog"
Cohesion: 0.08
Nodes (3): DocumentDialog, FieldBuilderDialog, AutoSuggestEntry

### Community 5 - "selftest.py"
Cohesion: 0.10
Nodes (23): check_archive(), check_browser_view(), check_data_folder(), check_libraries(), check_profile(), check_tesseract(), check_tk(), _free_port() (+15 more)

### Community 6 - "test_phase4b.py"
Cohesion: 0.25
Nodes (11): names(), put(), raises(), t_changed_file_rehashed(), t_dismiss_and_restore(), t_filed_disappears(), t_folder_missing_and_off(), t_not_set() (+3 more)

### Community 7 - "Office Document Archive System: Project Plan"
Cohesion: 0.08
Nodes (23): 10. Security and Compliance, 11. Backup and Continuity, 12. Office Readiness, 13. Open Decisions, 14. Next Step, 1. Overview, 2. Core Workflow, 3. Architecture (+15 more)

### Community 9 - "TagInput"
Cohesion: 0.13
Nodes (3): ImportDialog, FlowFrame, TagInput

### Community 10 - "gui_smoke_phase3.py"
Cohesion: 0.27
Nodes (5): drive_builder(), drive_new_type(), _grab_app(), mkpdf(), shot()

### Community 11 - "services.py"
Cohesion: 0.06
Nodes (16): _clean_options(), _csv_safe(), key(), _like(), norm(), _parse_date(), _rank(), suggest_from_list() (+8 more)

### Community 12 - "Office Document Archive"
Cohesion: 0.17
Nodes (11): Backup (do this weekly), Check the archive, Day to day, Files, If something goes wrong, Office Document Archive, Restore, Run (+3 more)

### Community 13 - ".add_document"
Cohesion: 0.20
Nodes (15): InUseError, archive_files(), raises(), scan(), t_add_document(), t_atomic(), t_create_type(), t_delete_restore_purge() (+7 more)

### Community 14 - "handoff_tool.py"
Cohesion: 0.06
Nodes (34): apply(), main(), main(), prepare(), load(), patch(), main(), 5. Architecture and conventions (+26 more)

### Community 16 - "ModalWindow"
Cohesion: 0.16
Nodes (5): ask_choice(), ask_text(), AskText, ChoiceDialog, ModalWindow

### Community 17 - "test_phase4d.py"
Cohesion: 0.10
Nodes (18): CountCalls, mkfile(), mkpdf(), mkpng(), raises(), t_export_csv(), t_export_errors(), t_export_filters() (+10 more)

### Community 18 - "maintenance.py"
Cohesion: 0.15
Nodes (3): BackupDialog, _mb(), start_backup()

### Community 19 - "PendingWindow"
Cohesion: 0.12
Nodes (3): PendingWindow, _size_text(), Preview

### Community 20 - "test_phase4b.py"
Cohesion: 0.08
Nodes (11): backup_root(), BackupError, check_destination(), list_snapshots(), restore_backup(), run_backup(), connect(), migrate() (+3 more)

### Community 21 - "main"
Cohesion: 0.22
Nodes (3): main(), apply(), _family()

### Community 22 - "Continuing the Archive project in a free Claude chat"
Cohesion: 0.22
Nodes (8): Continuing the Archive project in a free Claude chat, End of session (paste into the chat before you stop), First message (copy, then fill the <...>), Rules, Shortcut, Suggested order of work, What to attach, When something fails

### Community 27 - "HANDOFF - Office Document Archive"
Cohesion: 0.14
Nodes (13): 10. The code graph (graphify), 11. Keeping this handoff current (do this at every milestone), 12. Chat rules, 13. Milestone log, 1. What this is, 2. Status, 3. Environment (user's machine), 4. Decisions and why (the part the code graph cannot show) (+5 more)

### Community 28 - "ArchiveError"
Cohesion: 0.15
Nodes (9): ArchiveError, DuplicateError, put(), raises(), t_import_basic(), t_import_duplicates(), t_import_failures_and_cancel(), t_import_required_type() (+1 more)

### Community 29 - "test_phase5.py"
Cohesion: 0.05
Nodes (34): format_value(), client(), free_port(), mkfile(), mkpng(), raises(), setup_docs(), t_autostart() (+26 more)

### Community 31 - "test_phase3.py"
Cohesion: 0.22
Nodes (13): 4. Data Model, raises(), scan(), t_backup_and_restore(), t_delete_type(), t_merge_types(), t_rename_type(), t_setup() (+5 more)

### Community 32 - "ocr.py"
Cohesion: 0.17
Nodes (6): extract_text(), find_tesseract(), engine(), OcrUnavailable, _pymupdf(), t_extract_text()

### Community 34 - "gui_smoke_phase3.py"
Cohesion: 0.27
Nodes (3): _grab_app(), pump(), shot()

### Community 41 - ".check_integrity"
Cohesion: 0.17
Nodes (8): t_audit(), t_audit_names(), t_check_integrity(), t_audit(), t_audit_and_integrity(), t_export_audit(), t_thumb_integrity(), t_integrity_after()

## Knowledge Gaps
- **10 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Archive` connect `Archive` to `.add_document`, `.add_files`, `test_phase4b.py`, `.update_document`, `.check_integrity`, `services.py`, `.add_document`, `handoff_tool.py`, `test_phase4d.py`, `maintenance.py`, `test_phase4b.py`, `main`, `OcrDialog`, `HANDOFF - Office Document Archive`, `ArchiveError`, `test_phase5.py`, `test_phase3.py`?**
  _High betweenness centrality (0.201) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `Archive` (e.g. with `10. The code graph (graphify)` and `5. Architecture and conventions`) actually correct?**
  _`Archive` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `Archive` be split into smaller, more focused modules?**
  _Cohesion score 0.08282828282828283 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `gui_smoke_phase3.py`, `TypeManager`, `selftest.py`, `gui_smoke_phase3.py`, `services.py`, `handoff_tool.py`, `main_window.py`, `PendingWindow`, `test_phase4b.py`, `main`, `HANDOFF - Office Document Archive`, `activity_log.py`?**
  _High betweenness centrality (0.131) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `MainWindow` (e.g. with `10. The code graph (graphify)` and `5. Architecture and conventions`) actually correct?**
  _`MainWindow` has 3 INFERRED edges - model-reasoned connections that need verification._
- **Should `TypeManager` be split into smaller, more focused modules?**
  _Cohesion score 0.07597895967270601 - nodes in this community are weakly interconnected._
- **Why does `ArchiveError` connect `ArchiveError` to `Archive`, `.add_document`, `.add_files`, `TypeManager`, `DocumentDialog`, `MainWindow`, `test_phase4b.py`, `.update_document`, `TagInput`, `services.py`, `.add_document`, `main_window.py`, `ModalWindow`, `test_phase4d.py`, `PendingWindow`, `test_phase5.py`, `test_phase3.py`?**
  _High betweenness centrality (0.129) - this node is a cross-community bridge._