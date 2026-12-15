# Office Document Archive

A finding aid for the office's scanned documents. File a scan with a document type, details and tags,
then search and open it later. Other PCs on the office network can search and view it in a browser.
It does not process documents or connect to other systems.

## Install and run

**The built program (normal use).** Copy the whole `OfficeArchive` folder to the main PC, for example to
`C:\OfficeArchive`, and run `OfficeArchive.exe`. Nothing else is needed. To check that everything works on
this PC, run `OfficeArchive.exe --selftest` and read `selftest_result.txt` next to it.

**From source (for the maintainer).**
```
cd ArchiveApp
.venv\Scripts\python app.py
```

The first run creates the `data` folder and loads the starter document types from `profile.json`.

## Where things are
| Item | Location |
|---|---|
| Database | `data\archive.db` |
| Scanned files | `data\archive\YYYY\MM\` (copied in, named `<id>_<name>.ext`, read-only) |
| Error log | `data\app.log` |
| Settings | inside the database (File > Settings) |
| Move the data folder | copy `config.ini.example` to `config.ini` and set `data_dir` under `[paths]` |

`data` sits next to `OfficeArchive.exe` (or next to `app.py`) unless `config.ini` says otherwise.
Keeping it in its own folder, such as `C:\OfficeArchiveData`, is safest: the program folder can then be
replaced freely. Never put the data folder on a network share or a cloud-synced folder. Only the main PC
opens the database.

## The main window
- **Search** box at the top looks in names, reference numbers, tags, details and the text inside scans
  (Ctrl+F; Esc clears it). Type and Sort sit next to it.
- **Sidebar:** All documents, Scanner inbox, Needs details (imported scans still to be described),
  Recycle Bin, then the document types and the tags. Click a type or tick tags to filter.
- **Filter chips** above the list show what is filtering it. Click one to remove it, or Clear all.
- **Right pane:** preview of the selected document with Open, Edit and More (Show in folder,
  Move to Recycle Bin). Click a tag there to filter by it. With nothing selected it shows totals.
- A yellow **banner** appears when a backup is overdue. The **status bar** shows text-search progress,
  whether the browser view is on, and the last backup.
- Keys: Ctrl+N add a document, Ctrl+E edit, Enter or double-click open, Delete move to Recycle Bin, F5 refresh.

## Filing documents
- **Add document:** pick the scan(s), choose or type the document type, fill in the details and tags, Save.
  Date, year and number fields are checked as you leave them; a problem shows in red under the field.
  "Save and add another" keeps the type and details for the next document.
- **New type:** type a name that does not exist; the app asks, then you list the details it carries.
- **Scanner inbox:** set the scanner to save into one folder, and choose that folder in the inbox.
  New scans appear there as a queue. Pick one, fill in the form next to the preview, and press
  **Save and next**. Tick "Keep type and details for the next scan" when filing a batch of the same kind.
  **Skip for now** leaves a scan for later; **Dismiss** hides it from the list (the file stays in the folder).
  Select several scans with Ctrl or Shift to file them as one document.
- **Import a folder of old scans:** File > Import folder of scans. They are tagged "Needs details";
  fill those in later from the Needs details list.
- **Fix mistakes:** Manage > Document Types (rename, merge, edit fields) and Manage > Tags (rename, merge, delete).
- **Deleted by accident:** Recycle Bin in the sidebar.
- **Who did what:** Tools > Activity Log.

## Text inside scans (OCR)
Install Tesseract OCR on the main PC (it is found automatically in `C:\Program Files\Tesseract-OCR`;
otherwise set its path in File > Settings). Then run Tools > Index scans (OCR) now and then. Searches then
also find words inside the scans.

## Browser view for other PCs
Tools > Browser view turns it on and shows the address to open on other office PCs, for example
`http://192.168.1.20:8080`. Anyone on the office network can search, view and download documents there.
Nothing can be changed from a browser, and documents marked **Confidential** never appear there.
Allow the program through the Windows firewall for private networks when Windows asks.
Never expose it to the internet.

## Start with Windows
Tools > Start with Windows (built program only) starts the archive when you log in, so the browser view
is available without anyone opening it by hand.

## Backup (do this weekly)
1. File > Settings, choose the backup folder on an **external drive that is not always plugged in**.
2. Press Back up now on the reminder banner, or File > Back up now. The first run copies everything;
   later runs copy only new files.
3. The banner reminds you when a backup is overdue (default 7 days).

A backup is the folder `OfficeArchiveBackup\` containing `db_snapshots\` (newest 10 database copies)
and `archive\` (every scanned file).

## Restore
Close the app, then restore into a **new, empty** folder (from source):
```
.venv\Scripts\python restore.py  E:\  D:\ArchiveRestored
```
(`E:\` is the folder you chose for backups.) Then point `config.ini` at it:
```
[paths]
data_dir = D:\ArchiveRestored
```
Test a restore once, before you need it.

## Check the archive
Tools > Check archive finds database errors, files that are listed but missing, and stray files.
"Verify file contents" also detects files that were changed after filing (slow on large archives).

## Building and updating the program
Build from source on the maintainer's PC:
```
.venv\Scripts\python build.py
```
It builds into `release\OfficeArchive` and runs the self-test of the result. It replaces only the
program's own files (`OfficeArchive.exe`, `_internal\`, `README.md`, `profile.json`); the `data` folder,
`config.ini` and anything else there are never touched. Close `OfficeArchive.exe` first.

To update the office PC: make a backup, close the program, then copy the new `OfficeArchive.exe` and
`_internal\` over the old ones. Do not delete or replace `data\` or `config.ini`. The database upgrades
itself on the next start.

## Tests
```
.venv\Scripts\python test_phase1.py      (and every other test_*.py)
.venv\Scripts\python dev\gui_smoke_phase2.py
.venv\Scripts\python dev\gui_smoke_phase3.py
.venv\Scripts\python dev\gui_smoke_inbox.py
```
They run in a temporary folder and never touch real data. The `dev\` tests open real windows.

## If something goes wrong
- Look at `data\app.log`.
- Run `OfficeArchive.exe --selftest` and read `selftest_result.txt`.
- "database is locked": make sure only one copy of the app is running.
- Missing files: restore them from the latest backup, then run Tools > Check archive.
- Other PCs cannot open the browser view: check the address in Tools > Browser view and the Windows firewall.

## Files
`app.py` start-up | `services.py` all rules | `db.py` schema and upgrades | `storage.py` file handling |
`backup.py` / `restore.py` backup and restore | `ocr.py` text from scans | `webserver.py` browser view |
`winstartup.py` start with Windows | `selftest.py` self-test | `build.py` build | `profile.json` starter types |
`ui\` screens (`ui\theme.py` holds every colour and style)
