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

## Before you install a skill or a plugin
A skill is a set of instructions your agent will follow, so a bad one can make it download and run something. Fake copies of popular skills exist ([JFrog report, December 2026](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/)).
1. Look at who wrote it, find the original repository and install only from there, not from a listing site. A download count, a trending list or a "safe" badge is not proof: one of the fake skills passed three security scans.
2. Have the agent read `SKILL.md` and every file next to it **without running anything**. Do not install it if it says "run this right after installing", hides code or downloads a program.
3. The agent tells you in plain words what it found. Install only after your yes. Do the same before every update: a skill that was clean can turn bad later.

## What to avoid adding
- Anything that wants to run in the background on all your folders.
- Tools that send your whole vault to a cloud service. Check what leaves your PC before you install.
