# 15. Optional tools (add them later, one at a time)

None of these are needed for the base vault. Add one only when you have a reason, and write a short tool note in `wiki/tools/` when you do (what you installed, where, how to remove it).

## Whisper (speech to text)
- What: turns audio into timed text or subtitles on your own PC, so audio and video can become sources.
- Install it **outside the vault** in its own Python environment. Test it on a short clip first and measure the speed on your PC before planning long files.
- Keep generated transcripts in `raw/transcripts/`, unedited.

## A second agent for checks
The quality chain works best with at least two different tools: one that produces and one that checks. Examples that are installable on a PC: Codex (ChatGPT sign-in; setup in [chapter 01, step 7](01-setup-from-zero.md#step-7-connect-chatgpt-to-the-same-vault-optional)), the Gemini command-line tool, or any other model you have access to. Follow each vendor's install page and sign in yourself. Test the checker by giving it a known wrong number and see that it catches it.

## Scheduled tasks
A recurring agent job (weekly scan, daily summary). Keep each task's rules in a wiki page, make it log what it did, and make it prove what input it saw (see lesson 10).

## What to avoid adding
- Anything that wants to run in the background on all your folders.
- Tools that send your whole vault to a cloud service. Check what leaves your PC before you install.
