# 12. Backup and restore

Your vault is plain files, so backup is easy. The part people skip is proving the backup can be restored.

**This step is required.** The service is your choice: Google Drive, OneDrive or Dropbox. It only stores the zip; bringing Google Drive documents into the vault is a separate, optional step ([chapter 07](07-google-drive.md)).

## What to protect against
| Risk | Example | Protection |
|---|---|---|
| Accidental deletion or overwrite | an agent or a shell alias deletes pages | daily dated zips, kept 30 days |
| Disk failure or lost PC | | the zip is stored in a cloud-synced folder, not only on the disk |
| Silent damage | a file turns empty or changes unnoticed | the doctor (empty files, and raw files that changed since your last `--snapshot`) |

Run the commands below in a PowerShell window opened in your vault folder ([01](01-setup-from-zero.md), step 5). Keep the double quotes: they make folder names with spaces or an apostrophe work. Do not end a folder name with a backslash (`\`).

## Step 1. Pick a folder that leaves this PC
A folder inside Google Drive for desktop, OneDrive or Dropbox. The script writes a normal zip there and the sync app uploads it. With Google Drive for desktop the folder is usually `G:\My Drive\VaultBackups`; look in File Explorer for the letter on your PC. The name after the letter follows your language, for example `Meine Ablage` or `Mon Drive`: open the drive in File Explorer and use the name you see there. To avoid typing, open the folder, click on an empty part of the address bar and copy the path. Check that the sync app is running, and do not share that folder with anyone: the zip holds your whole vault.

## Step 2. Set up the daily backup (one command)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\schedule-backup.ps1 -Destination "G:\My Drive\VaultBackups"
```
It makes the first backup at once and then one every day at 21:00. If the PC is off at 21:00, the backup runs when you are back. Add `-Time 13:30` for another time or `-KeepDays 60` to keep backups longer than 30 days. Run it again to change something. To stop it, use `-Remove` in place of `-Destination ...`; your zips stay.

You can also ask the agent: `Set up the daily backup to my cloud folder <path> with scripts/schedule-backup.ps1.`

## Step 3. Test the restore (do this once, then monthly)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\test-restore.ps1 -Destination "G:\My Drive\VaultBackups"
```
It unzips the newest archive to a temp folder, compares file counts with the live vault and runs the doctor on the copy, then deletes the copy. If counts differ a little (you edited since the backup) that is fine; large differences are not.

## Good to know
- One zip per day: a second run on the same day replaces that day's zip. Only zips of this vault older than `-KeepDays` are deleted.
- The zip is built in the temp folder first and only then moved, so a half-written zip never replaces a good one.
- Each run writes one line to `%LOCALAPPDATA%\vault-backup.log`, success or error. Look at it now and then. A file that is locked by another program is tried again a few times. If it stays locked, the rest is backed up to a zip with `_incomplete` in its name, and the log line names the file. A complete zip of that day is kept. Close the program and run step 2 again.
- One backup by hand, without a schedule: run `scripts\backup-vault.ps1` in the same way, with `-Destination`.

## Restoring
1. Close Obsidian.
2. Unzip the archive you want into a **new** folder (do not unzip over your live vault).
3. Open the new folder in Obsidian, run the doctor, compare, then copy back only what you need.

## What the backup does not cover
- Things stored outside the vault (your Drive originals, raw exports you kept elsewhere).
- Tool settings and logins (agent configuration, sign-ins). Keep a short note of what you installed, in `wiki/tools/`, so a new PC can be rebuilt from this setup guide.
- Never change the backup script or its schedule without telling yourself why; write the reason in a decision page.
