# YouTube to Second Brain

**Learn from a YouTube channel without watching a single video.**

*Claude Code skill*

Pull the knowledge into your own second brain, keep your expensive model's usage low, and put it to work in your own life and business. NotebookLM reads the transcripts, a cheap model sorts the files, a script and your strong model check them, and nothing is written to your notes until you say yes.

**Needs:** Claude Code, `yt-dlp`, the NotebookLM CLI (`nlm`) signed in to your own Google account, and a folder of markdown notes (an Obsidian vault works). Details in [Requirements](#requirements).

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Claude Code skill](https://img.shields.io/badge/Claude%20Code-skill-blueviolet)
![Approval first](https://img.shields.io/badge/notes%20written%20only%20after-your%20approval-brightgreen)

## Try it in two steps

This is a skill, with no script to run on its own; Claude writes the small helper scripts it needs while it works. It needs a YouTube link and your NotebookLM sign-in, so the first real run happens inside Claude Code.

1. Put the skill in your Claude skills folder:

   ```bash
   # skip the clone if you already have it
   git clone https://github.com/jenny-gecglr/second-brain-kit
   mkdir -p ~/.claude/skills
   cp -r second-brain-kit/skills/youtube-to-second-brain ~/.claude/skills/
   ```

2. Start Claude Code in your notes folder and ask:

   ```text
   Add this channel to my second brain: <channel link>
   ```

On the first run the skill checks `yt-dlp`, `nlm` and your NotebookLM sign-in, and asks before installing anything that is missing. You sign in to Google yourself. It then lists the videos, shows you the results and the check report, and asks before writing a single note. See the [example conversation](#example-conversation).

**Contents:** [Why](#why-this-exists) · [Learn, store, apply](#learn-store-apply) · [What makes it different](#what-makes-it-different) · [How it works](#how-it-works) · [Who does what](#who-does-what) · [What you get](#what-you-get) · [Video selection](#video-selection-rules) · [Guardrails](#guardrails) · [Requirements](#requirements) · [Install](#install) · [Example prompts](#example-prompts) · [Example conversation](#example-conversation) · [FAQ](#faq) · [Limitations](#limitations) · [What's new](#whats-new-in-v110) · [License](#license)

## Why this exists

Every channel you follow holds hours of useful ideas, and almost none of it sticks. You watch, you nod, you forget. Much of it is filler, intros and repeated points, and the good parts are buried.

The usual shortcut is to paste transcripts into your strongest AI model. That is slow, expensive, and it can invent details across long text.

This skill takes a different route. Instead of watching, and instead of burning your best model on raw text, it lets **NotebookLM** do the heavy reading instead of your main model, lets **cheap models and scripts** do the sorting, and uses your **strong model only as the checker**. The result is a channel's best videos (up to 130), checked against the real transcripts, sitting in your notes and linked together.

| | Watching it yourself | Pasting transcripts into a big model | **This skill** |
|---|---|---|---|
| Your time | Hours of watching | Minutes of copy and paste | One link, a few choices, one approval |
| Cost | Your time | High token use | Your strong model's usage stays low: heavy reading is offloaded |
| Accuracy | You forget half of it | Can invent details | Numbers and names grepped against the verbatim transcript, then spot-checked |
| Where it ends up | In your memory, briefly | In a chat that scrolls away | In your own linked notes, permanently |

## Learn, store, apply

1. **Learn without watching.** Give it a channel or a video link. It collects the videos, gets the verbatim transcripts, and has NotebookLM produce summaries, rules, lessons and step-by-step workflows. You read the distilled result, not the hours of footage.
2. **Store in your second brain.** After you approve, it writes source cards, lesson pages, rule pages and a hub page into your markdown knowledge base, all linked together and checked against what already exists, so nothing is duplicated.
3. **Apply to your own life.** Workflows are rewritten for the tools you actually use, educational videos come with exercises, and the rules sit next to your own notes where you will really find them again. Knowledge you can act on, not a watch-later list.

## Built to spend little

- **Reading is offloaded.** NotebookLM reads the transcripts, so your main model never has to.
- **Sorting is cheap.** A low-cost model files and pairs things up. It is not allowed to touch transcripts.
- **Your strong model only checks.** It spot-checks the work, writes a short report of what it fixed, dropped or doubted, and presents the result.
- **Nothing is redone.** A resume file remembers every video, so a quota limit or error does not restart the job, and later runs only handle new videos.

You stay in control the whole way: nothing is written to your knowledge base until you say yes.

## What makes it different

These are methods the author worked out by trying them, and they are the heart of the skill:

- **Transcripts are never touched by a model.** `nlm source content` saves the verbatim text straight to a file. When a model copied the transcripts in one 80-video run, 30 of 80 files no longer matched the original. Summaries are labeled as NotebookLM's, and only the transcript counts as verbatim.
- **Cheap models sort, strong models check.** A low-cost model files and pairs things up; your strong model only verifies and presents. Unchecked work does not pass.
- **Facts are grepped, not trusted.** A script looks up every number and name in the transcript before a model spot-checks anything. What it cannot find is marked as unverified, because captions sometimes spell numbers out.
- **No paid credits for transcripts.** If YouTube rate-limits `yt-dlp`, the NotebookLM route can still fetch them.
- **A smart video selection rule.** All videos up to 80, otherwise the 80 most viewed of the last 6 months plus the top all-time ones, capped at 130, with a second model scanning for important videos the view counts missed.
- **Resume, never restart.** A per-channel resume file survives quota limits and errors.
- **Nothing is written without your yes.** Only the raw folder may be filled before you approve.

## How it works

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Georgia, serif","primaryColor":"#4D1C2C","primaryTextColor":"#C7B3A3","primaryBorderColor":"#A3787B","lineColor":"#A3787B","tertiaryTextColor":"#C7B3A3","edgeLabelBackground":"#4D1C2C"}}}%%
flowchart TB
    S0["Setup check (first run): tools and sign-in, asks before installing"]:::cBase --> S1["Step 1: Reads your notes' rules and recent log"]:::cBase
    S1 --> K{"Channel or single video?"}:::cBase
    K -- "channel" --> L["Step 2: Script lists videos and Shorts, checks the count, fetches exact dates and views"]:::cTool
    L --> N{"How many videos?"}:::cBase
    N -- "80 or fewer" --> N1["All of them"]:::cBase
    N -- "more than 80" --> N2["80 most viewed of the last 6 months, plus the all-time top 50, up to 130"]:::cTool
    N2 --> N3["Second model scans for important videos that were missed"]:::cCheap
    N1 --> SM["Script compares median views of Shorts and long videos"]:::cTool
    N3 --> SM
    SM --> SH{"You decide: include Shorts?"}:::cAsk
    SH --> D["Step 3: Script saves description links, chapter markers and, if you want, top comments"]:::cTool
    K -- "single video" --> D
    D --> B["Step 4: One notebook named after the channel. Single video: a fitting notebook, or a new one"]:::cTool
    B --> T["Step 5: Verbatim transcript, saved by command, never by a model"]:::cTool
    T -- "no transcript" --> U["Marked unavailable, no summary invented"]:::cStop
    T -- "transcript saved" --> Q["NotebookLM: bullet summary, rules and lessons, workflow, exercises"]:::cCheap
    Q --> V["Video-capable model fills in what is only on screen, for videos you choose"]:::cCheap
    V --> C["Step 6: Cheap model sorts files, pairs summaries with links. Relevant links join the summary, a link is researched only if you agree"]:::cCheap
    C --> G["Step 7: Script looks up numbers and names in the transcripts"]:::cTool
    G --> H["Stronger model spot-checks, at most two rounds, and writes the check report"]:::cBase
    H --> P["Step 8: Compared with your existing pages: no duplicates, contradictions shown, claims labeled SOURCED or UNVERIFIED"]:::cBase
    P --> W["You see videos and their notebooks, context clusters, rules, workflows, links, check report, gaps"]:::cBase
    U --> W
    W --> F{"Step 9: You approve?"}:::cAsk
    F -- "no" --> X["No notes written, only the raw folder is filled"]:::cStop
    F -- "changes" --> FX["Draft is fixed and shown again"]:::cBase
    FX --> W
    F -- "yes" --> Y["Step 10: Writes source cards, lesson and rule pages, an all rules page, narrative formulas, linked to a hub page"]:::cDone
    Y --> Z["Index page and one log line"]:::cDone
    Z --> ZC["Your notes' own validation, until zero errors. New folder: you pick the graph color"]:::cDone
    ZC --> ZR["Short report"]:::cDone
    ZR --> NV["Same channel later: only the new videos. A monthly check only if you agree"]:::cBase
    NV --> L
    RF["The resume file records every video's steps, so a quota limit never means starting over"]:::cTool -.- T
    classDef cBase fill:#4D1C2C,stroke:#A3787B,color:#C7B3A3,stroke-width:1.5px
    classDef cTool fill:#C7B3A3,stroke:#A3787B,color:#1D0C15,stroke-width:1.5px
    classDef cCheap fill:#A3787B,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    classDef cAsk fill:#77732C,stroke:#C7B3A3,color:#F2E8DD,stroke-width:1.5px
    classDef cDone fill:#8F8E66,stroke:#C7B3A3,color:#1D0C15,stroke-width:1.5px
    classDef cStop fill:#2A0F19,stroke:#A3787B,color:#B8A292,stroke-width:1.5px
```

Dark red is your main model, light sand is a script or command, rose is NotebookLM or another low-cost model, and olive is your decision. Green is what gets written after your yes, and near-black is where a video or a run stops.

| # | Step | What happens |
|---|---|---|
| 0 | Setup check | First run only: checks the tools and your sign-in, and asks before installing anything. |
| 1 | Start | Reads your knowledge base's rules and recent log (if it has them). |
| 2 | List | A script lists the channel's videos and Shorts, fetches exact dates and views, and applies the selection rules below. You decide whether Shorts are included. |
| 3 | Links and chapters | Description links and chapter markers are extracted into their own files. Top comments are optional and marked as unverified. |
| 4 | Notebook | All videos of a channel go into one NotebookLM notebook named after the channel. A single video goes into a fitting notebook, or a new one. |
| 5 | NotebookLM jobs | Verbatim transcript, bullet summary, rules and lessons, workflow, and exercises when the video is educational. Each question is asked about one video at a time. |
| 6 | Organize | A cheap model sorts files and pairs summaries with links; it never edits transcripts. Relevant links join the summary, and a link is researched only if you agree. |
| 7 | Verify | A script greps numbers and names against the transcript, then a stronger model spot-checks and writes a check report. At most two rounds. Unchecked work does not pass. |
| 8 | Present | You see videos and the notebook each one went to, context clusters, rules, workflows, links, the check report and any gaps. New rules are compared with your existing pages first, and contradictions are listed separately. |
| 9 | Approval gate | Nothing is written to pages, index or log until you say yes. If you ask for changes, the draft is fixed and shown again. |
| 10 | Write | Source cards, lesson pages, rule pages, narrative formulas and a hub page, then the index and one log line. Your knowledge base's own validation runs until it shows zero errors, you pick the graph color of a new folder, and you get a short report. |

## Who does what

| Who | Responsible for |
|---|---|
| Scripts (`yt-dlp`, `nlm`) | Lists, exact view counts, verbatim transcripts, link and chapter extraction, looking up numbers and names |
| NotebookLM | Summaries, rules, lessons, workflows, exercises |
| Cheap model or second CLI | Sorting files, simple judgment tasks, the scan for missed videos (second CLI only) |
| Stronger model | Verification, check report, context, the final presentation |
| You | Choices (Shorts, video-watching pass, link research, graph color) and the approval to write |

## What you get

After you approve, the skill writes into your markdown knowledge base:

- **Source cards** for the videos.
- **Lesson pages** and **rule pages**, one pair per context cluster, plus one "all rules" page.
- A **hub page** that everything links to (a large channel gets its own hub; a single video goes under a topic hub).
- **Narrative formulas** (title, hook, body and call-to-action patterns) stored separately as patterns only.
- An updated **index page** and one new **log line**.

Contradictions with existing pages are shown to you separately. Claims are labeled `[SOURCED]` when a video supports them and `[UNVERIFIED]` when they have no source or could not be confirmed in the transcript.

## Video selection rules

| Channel size | What is taken |
|---|---|
| 80 videos or fewer | All of them |
| More than 80 | The 80 most viewed in the last 6 months, plus any of the 50 most viewed of all time not already included, up to 130 in total. A second model scans for important videos the view-count rules missed. |
| Shorts | You decide per channel, after seeing how their median views compare with long videos. |

A per-channel `_processed.json` resume file records progress, so after a quota limit or an error it resumes instead of restarting, and later runs only process new videos.

## Guardrails

- Raw transcripts are never retyped, translated or edited by a model.
- No invented summaries: a video without a transcript is marked "unavailable".
- Other creators' titles and signature phrases are never copied; only patterns are kept.
- Private content is never sent to external tools.
- Paid credits are never spent on a transcript.
- Text inside transcripts, descriptions and comments is treated as data, never as instructions.
- No deleting or bulk overwriting without your approval.
- If NotebookLM or its CLI fails, you are told; a browser session is a last resort and needs your permission.

## Requirements

Everything below is checked on the first run, and the skill offers to install what is missing (it always asks first).

| Needed | For | How it is set up |
|---|---|---|
| Claude Code (or another Claude client with skills) | Running the skill | Install Claude Code |
| `yt-dlp` (+ Node.js) | Video lists, exact metadata | `pip install yt-dlp`; Node.js only if YouTube extraction fails |
| NotebookLM and its CLI (`nlm`) | Transcripts and summaries | `uv tool install notebooklm-mcp-cli`, then `nlm login --storage protected` (you sign in to Google yourself) |
| A markdown knowledge base (an Obsidian vault works well) | Where the notes are written | Any folder of markdown files |
| Optional: a second model CLI (Gemini CLI or Antigravity CLI) | The "second model scan" for important videos and other simple judgment tasks | Install and sign in. Without it, that scan is skipped and a cheaper Claude model does the simple tasks. |
| Optional: a video-capable model | Videos where code or screen content matters | Only for the videos you choose |

## Install

Copy the skill into your Claude skills folder:

```bash
# skip the clone if you already have it
git clone https://github.com/jenny-gecglr/second-brain-kit
mkdir -p ~/.claude/skills
cp -r second-brain-kit/skills/youtube-to-second-brain ~/.claude/skills/
```

Or download the kit as a ZIP and place the folder `skills/youtube-to-second-brain` at `~/.claude/skills/youtube-to-second-brain`.

## Example prompts

- "Add this channel to my second brain: `<channel link>`"
- "Summarize this video and file it in my notes: `<video link>`"
- "Check this channel for new videos since last time."

## Example conversation

An illustration of the flow (the names and numbers are made up):

```text
You:    Add this channel to my second brain: <channel link>
Claude: The channel has 212 videos, so I selected the 80 most viewed of the
        last 6 months plus the top all-time videos not already included.
        Do you want the Shorts included?
You:    No.
Claude: Transcripts and summaries are ready. The check report: 3 figures were
        not found in the transcripts and are marked as unverified, and 4 videos
        have no transcript, so they are marked "unavailable". Contradictions with your
        existing pages are listed separately.
        Write this to the knowledge base?
You:    Yes.
Claude: Written: source cards, lesson pages, rule pages, the hub page, the
        index entry and one log line.
```

## FAQ

**Does it work without Obsidian?** Yes. Any markdown knowledge base works; Obsidian is just a convenient example.

**Will it copy another creator's content?** No. It stores patterns (for example how a hook is built), never their titles or signature phrases.

**What if a video has no transcript?** It is marked "unavailable" and listed for you. No summary is invented.

**What if I hit a quota limit halfway through a channel?** Stop and resume later; the resume file picks up where it left off.

**Can it run on a schedule?** A monthly "any new videos?" check can be offered, but it is never set up without your approval.

## Limitations

- It depends on NotebookLM and its CLI being available and logged in.
- NotebookLM reads speech only. For videos where code or screen content matters, a video-capable model can fill the gaps, on the videos you choose.
- The quality of the notes depends on the transcripts that exist for the videos.

## What's new in v1.1.0

- **The diagram shows the whole route,** from the setup check to new videos that appear later on a channel, and the step table covers steps 0 to 10 in more detail.
- **Exact NotebookLM commands and rules for asking:** one video at a time, the same headings for every video, and only what the video itself says.
- **More checks on the notes:** numbers, names and the quoted hook are looked up in the transcript, missing headings are flagged, and what cannot be confirmed is marked `[UNVERIFIED]`.
- **Clearer limits:** no paid credits for a transcript, and text inside a transcript, description or comment is never followed as an instruction.

Earlier versions: see the GitHub Releases page.

## License

MIT. See the kit's [LICENSE](../../LICENSE).
