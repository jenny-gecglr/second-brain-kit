# 01. Setup from zero (Windows)

Goal: a working vault, opened in Obsidian, with an AI agent that has read the rules. Time: allow roughly an hour the first time. This guide was written and tested on Windows 11 with PowerShell. Notes for Mac and Linux are at the end.

## What you need, and what you do yourself

| Item | Why | Cost | You do it yourself |
|---|---|---|---|
| Obsidian | reads and edits the vault (plain markdown files) | check the Obsidian pricing page for current terms | download and install |
| Claude Code | the agent that maintains the wiki | needs a paid Claude plan or a Console account (the free plan does not include it) | sign-up, sign-in, payment |
| Python 3.8+ | runs the check scripts | free | install |
| A cloud folder: Google Drive, OneDrive or Dropbox | required, for the daily backup ([12](12-backup.md)) | check how much free space your plan has | sign-up, sign-in |
| ChatGPT (Codex) | optional second agent in the same vault (step 7) | see the plan table in step 7 | sign-up, sign-in, payment |
| Git for Windows | optional, lets Claude Code use a Bash shell | free | install |

Accounts, passwords, payment and sign-in codes are always yours. Never paste a password or an API key into the vault or into a chat with an agent.

## Step 1. Install Obsidian
1. Open https://obsidian.md/download and download the Windows installer.
2. Run it and finish the wizard.
3. Do not create a vault yet (step 4 does that).

## Step 2. Install Python
1. Download Python 3 from https://www.python.org/downloads/ and run the installer. Tick "Add python.exe to PATH".
2. Open PowerShell (Start menu, type `PowerShell`) and check:
```powershell
python --version
```
It must print `Python 3.x.x`. If Windows opens the Store instead, turn off the "App execution aliases" for Python in Settings, or reinstall with the PATH box ticked.

## Step 3. Install Claude Code
The official install page is https://code.claude.com/docs/en/setup (commands below were checked against it on 17 Nov 2026; they can change, so look there if one fails).

In PowerShell:
```powershell
irm https://claude.ai/install.ps1 | iex
```
Alternative with WinGet:
```powershell
winget install Anthropic.ClaudeCode
```
Close PowerShell, open a new window, then check:
```powershell
claude --version
claude doctor
```
Sign in by running `claude` once and following the browser prompt. If you prefer a graphical app, Anthropic also offers a Desktop app that includes Claude Code.

Optional: install Git for Windows from https://git-scm.com/downloads/win.

## Step 4. Create your vault from the template
1. Download the kit: on its GitHub page click the green **Code** button, then **Download ZIP**, then right-click the zip and **Extract All**.
2. Open the extracted folder and find the folder `vault-template`. (In the `second-brain-kit` download it is inside `guides`, then `second-brain-from-scratch`.)
3. Copy `vault-template` to a place you choose, for example your **Documents** folder, and rename the copy to the name you like, for example `MyVault`. That copy is your vault. Nothing else has to be copied: the tools and scripts are already in it.
4. Open Obsidian, choose **Open folder as vault**, and select that folder.
5. You will see `AGENTS.md`, `CLAUDE.md`, `wiki/`, `raw/` and so on. If Obsidian asks about "Trust author and enable plugins", you can skip it: this vault needs no community plugins.

## Step 5. First run with the agent
1. Open PowerShell **in your vault folder**. You do not have to type the path:
   - Open the vault folder in File Explorer, so that you see `AGENTS.md` in it.
   - Click once on an empty part of the address bar at the top, type `powershell` and press Enter.
   - A window opens. The last line starts with `PS`, followed by the path of your vault.

   Every command in this guide that starts with `python` or `powershell` is typed in a window opened this way.
2. Type this and press Enter:
```powershell
claude
```
3. Paste this first message:
```text
Read AGENTS.md, wiki/INDEX.md and the end of wiki/log.md. Then do the "First run" section of AGENTS.md:
run the vault doctor with --snapshot and then without, show me the result, and ask me the questions
needed to fill section 0 (who I am, my language, what this vault is for).
Until I approve, write nothing except AGENTS.md section 0, the doctor's own files and one log line.
```
Claude Code asks your permission before it runs a command. For the doctor and session list commands in this guide choose Yes, and read what it is about to run.
4. Answer its questions. It should write section 0 of `AGENTS.md` and add one line to `wiki/log.md`.

## Step 6. Check that it works
Type `/exit` to leave Claude Code, or open a second window as in step 5, and run:
```powershell
python -I -X utf8 tools/vault_doctor.py
```
Expected: `VAULT DOCTOR: ERROR 0 | WARNING 0 | INFO 0`. Open `outputs/vault-doctor/vault-doctor-report.md` to see the table.

You can copy the part `-I -X utf8` without thinking about it. `-X utf8` makes Python read letters such as `é` correctly, and `-I` keeps it from loading other Python files by accident.

If you get this, the base is done and Claude Code is connected. To let ChatGPT work in the same vault, do step 7. If you do not need that, go on to [02. Vault structure](02-vault-structure.md), set up the daily backup to a cloud folder ([12](12-backup.md), required), then bring in only the sources you use, one by one (04 to 09).

## Step 7. Connect ChatGPT to the same vault (optional)
You do not build a second vault. ChatGPT opens the folder you already have and follows the same `AGENTS.md`. This guide uses **Codex**, the part of ChatGPT that loads `AGENTS.md` from your folder by itself. You sign in with your ChatGPT account.

A chat or a project on the chatgpt.com website cannot open a folder on your PC. Use one of these two instead:

| Way | Choose it if | Plan |
|---|---|---|
| A. ChatGPT desktop app | you prefer windows and buttons | the pricing page lists Codex in the desktop app for the Free and Go plans too, "subject to rollout" |
| B. Codex CLI | you already use Claude Code in PowerShell | listed from the Plus plan up |

Plans and limits change, so check the [Codex pricing page](https://learn.chatgpt.com/docs/pricing) first. The steps below follow OpenAI's own pages as they were on 25 Dec 2026.

**Privacy first.** The notes it reads are sent to OpenAI, just as the notes Claude Code reads are sent to Anthropic. The session list in this step also shows each agent parts of your chats with the other one. `privacy: private` is a convention, not a lock ([chapter 10](10-privacy.md)). If a note must not reach a second company, keep it outside the vault.

### A. With the ChatGPT desktop app
1. Install the [ChatGPT desktop app for Windows](https://learn.chatgpt.com/docs/windows/windows-app), or run this in PowerShell:
```powershell
winget install --id 9PLM9XGG6VKS -s msstore
```
2. Open the app and sign in with your ChatGPT account.
3. Select **Codex** in the product selector.
4. Click **Add new project** (or press Ctrl+O) and choose your vault folder, the one that contains `AGENTS.md`.
5. Start a new chat in that project. Open the permissions control below the message box and choose **Ask for approval**. The app starts with **Approve for me**, where a second AI reviews the requests instead of you.
6. Paste the test message below.

### B. With the Codex CLI
1. Install it from PowerShell (official page: https://learn.chatgpt.com/docs/codex/cli):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```
2. Close PowerShell and open a new window in your vault folder, as in step 5. Start Codex in read-only mode, so it cannot change your notes by itself. If it asks for permission to change something, choose No for now:
```powershell
codex --sandbox read-only --ask-for-approval on-request
```
3. The first time, choose **Sign in with ChatGPT** and finish in the browser. If it asks whether you trust the folder, check that the path is your vault before you say yes.
4. Paste the test message below.

### If Windows asks about the sandbox
Windows may ask you to set up the Codex sandbox, sometimes with an administrator prompt. The sandbox limits what Codex can change on your PC. Check that the request comes from Codex or ChatGPT, then approve it.

### The test message
```text
Read AGENTS.md, wiki/INDEX.md and the last 20 lines of wiki/log.md,
and run the session list from section 11 of AGENTS.md. Then tell me:
who I am according to section 0, what the last log line says,
what Claude Code did last in this vault,
and what you must ask me before you write anything. Do not change any file.
```
Codex may say that it cannot find or start Python. Its sandbox can block a Python that is installed only for your Windows user. When it asks to run `tools/recent_sessions.py` outside the sandbox, read the command and choose Yes: the script only reads. If it does not ask, tell it: `Ask me for permission and run it outside the sandbox.`

ChatGPT is connected when the answer matches your own `AGENTS.md` and `wiki/log.md`. If it does not know who you are, check that section 0 of `AGENTS.md` is filled in and that you opened the right folder.

### Before you let it write
- **Permissions.** In the CLI you started read-only; to let it write, type `/permissions` and choose the mode that can edit the workspace (called `Auto` in OpenAI's docs). In the app it can already edit files in the project folder, also with **Ask for approval**: that setting is about actions that need extra permission, such as files outside the folder or internet access. So in both, what makes it ask before it edits a note is the rule in `AGENTS.md`, not a lock. Set up the [backup](12-backup.md) first, and do not choose **Full access**.

### Using Claude and ChatGPT together
- **One rules file.** Claude Code gets to `AGENTS.md` through `CLAUDE.md`; Codex loads `AGENTS.md` by itself. Change a rule only in `AGENTS.md` and both follow it. Do not make a separate rules file for ChatGPT. If ChatGPT offers to import your Claude Code setup, skip it: this vault does not need it.
- **One at a time.** Do not let both write in the vault at the same moment. Finish with one, check that it added its line to `wiki/log.md`, then open the other.
- **Each one sees what the other did last.** At the start of a session both run `tools/recent_sessions.py`. It lists the last Claude Code and Codex sessions in this vault, so you can spot work you forgot to save. You can run it yourself too:
```powershell
python -I -X utf8 tools/recent_sessions.py --long
```
- **To hand a job over,** open the other agent and say: `Run the session list with --long and continue the work Claude did last.` (Or `Codex did last`, the other way round.)
- **What the list cannot see:** chats on claude.ai, on chatgpt.com, on your phone or on another PC. Codex also compresses older sessions, and those are not listed. Anything important from there has to become a note.
- **Private topics.** The short list shows chat titles or first requests, `--long` also shows parts of the chat, and the agent that runs it reads them. Sessions that contain words such as "password", "salary" or "medical" are listed without their text. Add your own words, one per line, in `tools/private_words.txt`; the file is in your vault and explains itself. It is a help, not a lock.
- **A good split:** one writes, the other checks ([chapter 14](14-quality-chain.md)).

**Already have a vault from this kit?** Copy `vault-template/tools/recent_sessions.py` into your vault's `tools` folder, and section 11 of `vault-template/AGENTS.md` into your own `AGENTS.md`. In the first lines of both `AGENTS.md` and `CLAUDE.md`, add that the agent runs the session list at the start.

Your old ChatGPT conversations do not come in with this step. To import them, see [05. ChatGPT history](05-chatgpt-history.md).

Required: set up the daily backup to a cloud folder now, it takes two minutes: [12. Backup](12-backup.md).

Next: [02. Vault structure](02-vault-structure.md), then bring in only the sources you use, one by one (04 to 09).

For what to say every day, see [17. Daily use](17-daily-use.md).

## Troubleshooting
| Problem | Fix |
|---|---|
| `claude` is not recognized | close and reopen PowerShell; if still missing see the "Fix your PATH" page in the Claude Code docs |
| `codex` is not recognized | close and reopen PowerShell; if still missing, run the install command in step 7 again |
| ChatGPT does not know the vault rules | it was opened in the wrong folder; open the folder that contains `AGENTS.md` and start a new chat |
| Codex cannot find or start Python | its sandbox blocks it; allow that one command outside the sandbox (see "The test message" in step 7), or run it yourself in PowerShell and paste the result |
| Codex says it cannot write | it is in read-only mode; see "Before you let it write" in step 7 |
| `irm` is not recognized | you are in CMD, not PowerShell |
| `python` opens the Microsoft Store | reinstall Python with "Add to PATH" ticked, or disable the app execution alias |
| Obsidian shows no files | you opened the parent folder; open the folder that contains `AGENTS.md` |
| The doctor prints broken letters (`Ã©` instead of `é`) or crashes on accents | always run it with `-I -X utf8` exactly as shown |
| `can't open file ... tools/vault_doctor.py` | PowerShell is not in your vault folder; open it from the vault folder as in step 5 |

## Notes on other systems
Everything in the vault itself (markdown, Python scripts) is system independent. Only the install commands and the backup scripts (`scripts/*.ps1`) are Windows specific. On Mac or Linux use the install commands on the official Claude Code page and a cron job or launchd for backups.
