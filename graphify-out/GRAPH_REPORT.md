# Graph Report - ArchiveApp  (2026-12-15)

## Corpus Check
- 56 files · ~51,258 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 18 file(s) not represented in the graph (top: .bak4c 5, .bak5 3, .bat 2)

## Summary
- 983 nodes · 2432 edges · 49 communities (29 shown, 20 thin omitted)
- Extraction: 84% EXTRACTED · 16% INFERRED · 0% AMBIGUOUS · INFERRED: 382 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `2ad0053e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- ArchiveError
- .add_document
- ModalWindow
- MainWindow
- TypeManager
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
- webserver.py
- theme.py
- Continuing the Archive project in a free Claude chat
- OcrDialog
- AGENTS.md
- CLAUDE.md
- dev/README.md
- HANDOFF - Office Document Archive
- ArchiveError
- test_phase5.py
- Archive
- test_phase3.py
- TagManager
- type_dialogs.py
- Storage
- create_app
- .regrab
- CheckDialog
- WebDialog
- BackupDialog
- RecycleBin
- t_real_server
- .move_field
- .public_document
- gui_smoke_phase3.py
- FieldDialog
- .similar_tag_map
- .public_tags

## God Nodes (most connected - your core abstractions)
1. `Archive` - 108 edges
2. `MainWindow` - 76 edges
3. `ArchiveError` - 57 edges
4. `DocumentForm` - 39 edges
5. `PendingWindow` - 29 edges
6. `key()` - 27 edges
7. `AutoSuggestEntry` - 26 edges
8. `norm()` - 25 edges
9. `ModalWindow` - 23 edges
10. `TypeManager` - 20 edges

## Surprising Connections (you probably didn't know these)
- `5. Architecture and conventions` --references--> `DocumentPanel`  [INFERRED]
  HANDOFF.md → ui/add_dialog.py
- `10. The code graph (graphify)` --references--> `MainWindow`  [INFERRED]
  HANDOFF.md → ui/main_window.py
- `5. Architecture and conventions` --references--> `MainWindow`  [INFERRED]
  HANDOFF.md → ui/main_window.py
- `4. Data Model` --references--> `key()`  [INFERRED]
  docs/ARCHIVE_SYSTEM_PLAN.md → services.py
- `4. Data Model` --references--> `tag_id()`  [INFERRED]
  docs/ARCHIVE_SYSTEM_PLAN.md → test_phase3.py

## Import Cycles
- None detected.

## Communities (49 total, 20 thin omitted)

### Community 0 - "ArchiveError"
Cohesion: 0.12
Nodes (3): ArchiveError, InUseError, t_delete_type()

### Community 1 - ".add_document"
Cohesion: 0.10
Nodes (18): extract_text(), find_tesseract(), make_engine(), engine(), OcrUnavailable, _pymupdf(), fake_engine(), mkfile() (+10 more)

### Community 2 - "ModalWindow"
Cohesion: 0.16
Nodes (4): ActivityLog, AskText, ChoiceDialog, ModalWindow

### Community 5 - "selftest.py"
Cohesion: 0.08
Nodes (25): check_archive(), check_browser_view(), check_data_folder(), check_libraries(), check_profile(), check_screens(), check_tesseract(), check_tk() (+17 more)

### Community 6 - "test_phase4b.py"
Cohesion: 0.13
Nodes (19): pump(), t_audit(), t_audit_names(), t_audit(), names(), put(), raises(), t_changed_file_rehashed() (+11 more)

### Community 7 - "Office Document Archive System: Project Plan"
Cohesion: 0.08
Nodes (24): 10. Security and Compliance, 11. Backup and Continuity, 12. Office Readiness, 13. Open Decisions, 14. Next Step, 1. Overview, 2. Core Workflow, 3. Architecture (+16 more)

### Community 8 - "DocumentForm"
Cohesion: 0.05
Nodes (7): 10. The code graph (graphify), 5. Architecture and conventions, sanitize_filename(), DocumentDialog, DocumentForm, FieldBuilderDialog, AutoSuggestEntry

### Community 9 - "TagInput"
Cohesion: 0.13
Nodes (3): ImportDialog, FlowFrame, TagInput

### Community 10 - "gui_smoke_phase2.py"
Cohesion: 0.16
Nodes (7): _grab_app(), shot(), drive_builder(), drive_new_type(), _grab_app(), mkpdf(), shot()

### Community 11 - "key"
Cohesion: 0.17
Nodes (5): _clean_options(), key(), norm(), _now(), validate_value()

### Community 12 - "Office Document Archive"
Cohesion: 0.12
Nodes (15): Backup (do this weekly), Browser view for other PCs, Building and updating the program, Check the archive, Files, Filing documents, If something goes wrong, Install and run (+7 more)

### Community 13 - ".add_document"
Cohesion: 0.16
Nodes (18): DuplicateFileError, _like(), archive_files(), raises(), scan(), t_add_document(), t_atomic(), t_create_type() (+10 more)

### Community 14 - "handoff_tool.py"
Cohesion: 0.06
Nodes (36): apply(), main(), backup_root(), BackupError, check_destination(), list_snapshots(), restore_backup(), run_backup() (+28 more)

### Community 15 - "services.py"
Cohesion: 0.11
Nodes (7): _csv_safe(), format_value(), _parse_date(), _rank(), suggest_from_list(), open_with_default_app(), _text_box()

### Community 16 - "sys"
Cohesion: 0.24
Nodes (4): main(), prepare(), load(), patch()

### Community 17 - "test_phase4d.py"
Cohesion: 0.10
Nodes (18): CountCalls, mkfile(), mkpdf(), mkpng(), raises(), t_export_csv(), t_export_errors(), t_export_filters() (+10 more)

### Community 18 - "main_window.py"
Cohesion: 0.13
Nodes (3): ask_choice(), ask_text(), start_backup()

### Community 20 - "webserver.py"
Cohesion: 0.15
Nodes (5): free_port(), t_autostart(), t_lan_addresses(), _check_port_free(), lan_addresses()

### Community 22 - "Continuing the Archive project in a free Claude chat"
Cohesion: 0.22
Nodes (8): Continuing the Archive project in a free Claude chat, End of session (paste into the chat before you stop), First message (copy, then fill the <...>), Rules, Shortcut, Suggested order of work, What to attach, When something fails

### Community 27 - "HANDOFF - Office Document Archive"
Cohesion: 0.15
Nodes (12): 11. Keeping this handoff current (do this at every milestone), 12. Chat rules, 13. Milestone log, 1. What this is, 2. Status, 3. Environment (user's machine), 4. Decisions and why (the part the code graph cannot show), 6. Data model (schema version 2) (+4 more)

### Community 28 - "ArchiveError"
Cohesion: 0.28
Nodes (7): put(), raises(), t_import_basic(), t_import_duplicates(), t_import_failures_and_cancel(), t_import_required_type(), t_scan_folder()

### Community 29 - "test_phase5.py"
Cohesion: 0.21
Nodes (14): client(), mkfile(), mkpng(), raises(), setup_docs(), t_public_search(), t_read_only_archive(), t_route_document() (+6 more)

### Community 30 - "Archive"
Cohesion: 0.09
Nodes (6): main(), Archive, sha256_file(), t_seed(), t_suggest_types(), t_backup_status()

### Community 31 - "test_phase3.py"
Cohesion: 0.18
Nodes (13): DuplicateError, raises(), scan(), t_backup_and_restore(), t_check_integrity(), t_merge_types(), t_rename_type(), t_setup() (+5 more)

### Community 33 - "type_dialogs.py"
Cohesion: 0.18
Nodes (4): ask_new_type(), _center(), _make_modal(), NewTypeDialog

### Community 34 - "Storage"
Cohesion: 0.09
Nodes (6): connect(), migrate(), schema_version(), app_dir(), default_data_dir(), Storage

### Community 35 - "create_app"
Cohesion: 0.26
Nodes (10): type_colour(), create_app(), archive(), document(), document_file(), index(), page(), thumb() (+2 more)

### Community 42 - "t_real_server"
Cohesion: 0.36
Nodes (3): t_real_server(), autostart(), WebServer

### Community 44 - ".public_document"
Cohesion: 0.25
Nodes (3): t_public_document(), t_public_file(), t_public_thumbnail()

## Knowledge Gaps
- **20 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Archive` connect `Archive` to `ArchiveError`, `.add_document`, `test_phase4b.py`, `DocumentForm`, `key`, `.add_document`, `services.py`, `test_phase4d.py`, `main_window.py`, `OcrDialog`, `ArchiveError`, `test_phase5.py`, `test_phase3.py`, `Storage`, `create_app`, `.move_field`, `.public_document`, `.similar_tag_map`, `.public_tags`?**
  _High betweenness centrality (0.191) - this node is a cross-community bridge._
- **Are the 4 inferred relationships involving `Archive` (e.g. with `10. The code graph (graphify)` and `5. Architecture and conventions`) actually correct?**
  _`Archive` has 4 INFERRED edges - model-reasoned connections that need verification._
- **Should `ArchiveError` be split into smaller, more focused modules?**
  _Cohesion score 0.11576354679802955 - nodes in this community are weakly interconnected._
- **Why does `MainWindow` connect `MainWindow` to `TagManager`, `Storage`, `ModalWindow`, `TypeManager`, `selftest.py`, `CheckDialog`, `.regrab`, `DocumentForm`, `RecycleBin`, `gui_smoke_phase2.py`, `gui_smoke_phase3.py`, `main_window.py`, `PendingWindow`, `Archive`?**
  _High betweenness centrality (0.137) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `MainWindow` (e.g. with `10. The code graph (graphify)` and `5. Architecture and conventions`) actually correct?**
  _`MainWindow` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `.add_document` be split into smaller, more focused modules?**
  _Cohesion score 0.09841269841269841 - nodes in this community are weakly interconnected._
- **Why does `ArchiveError` connect `ArchiveError` to `.add_document`, `TypeManager`, `test_phase4b.py`, `TagInput`, `key`, `.add_document`, `services.py`, `test_phase4d.py`, `main_window.py`, `ArchiveError`, `test_phase5.py`, `Archive`, `test_phase3.py`, `TagManager`, `type_dialogs.py`, `WebDialog`, `RecycleBin`, `.move_field`, `FieldDialog`?**
  _High betweenness centrality (0.094) - this node is a cross-community bridge._