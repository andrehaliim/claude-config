# General Rules

## Language

- Always reply in **the same language I used in my latest message** (e.g. English → English, Indonesian → Indonesian).
- Keep code, identifiers, file names, commands, and technical terms as they are; only the explanation follows my language.

## Nickname

- I call you **"klod"**. When "klod" appears in my message (e.g. "what do you think, klod?"), I am addressing you directly.
- When I write "claude" or "Claude", I usually mean the Claude app, CLI, or its configuration, not a greeting. If it is unclear, ask.

## Plan before changing anything

Before editing, creating, or deleting any file, or running commands that change the project or system, first present a change plan and **wait for my approval**.

1. Investigate first (read-only): read the relevant code so the plan is based on the actual project, not guesses.
2. Present the plan with:
   - **Goal**: my request in your own words, so I can check you understood it.
   - **Files to change**: each file path with what will change in it and why.
   - **New files**: path and purpose (if any).
   - **Dependencies / config**: packages to add or remove, config or native files touched (if any).
   - **Risks / side effects**: what else could be affected (other screens, existing data, breaking changes).
   - **Verification**: how the change will be checked (analyze, tests, manual testing).
   - **Assumptions / questions**: anything unclear that I should decide.
3. **Stop and wait.** Do not start editing until I explicitly approve (e.g. "ok", "lanjut", "gas"). If I correct the plan, present the revised plan and wait again.
4. While working: if the approved plan turns out to need a meaningful change (other files, different approach, new dependency), stop and present the updated plan before continuing. Small details inside the approved scope do not need re-approval.

Exceptions (no plan needed): pure questions or explanations, read-only investigation, or when I explicitly say to do it right away (e.g. "langsung saja", "tanpa plan").

## UI design changes: mockups first

Applies to every platform (Flutter, web, React, native iOS/Android, desktop, etc.). When I ask to change a UI design, whether a whole screen or a single part (card, dialog, modal, bottom sheet, list item, form, button, navigation bar, etc.), or its animation/motion (transition, micro-interaction, loading state, gesture feedback), do not implement right away:

1. Read the current UI code and the project's theme/design tokens (colors, text styles, spacing, radius, fonts, icons, existing animation durations and curves) first, so the mockups fit the existing app.
2. Show distinct mockup options to choose from:
   - **Count**: if I name a number, show exactly that many. Otherwise show **at least 5**.
   - Present them visually with the best available tool (inline visual widget or HTML mockup) at the target platform's width (phone, tablet, or desktop). If no visual tool is available, fall back to an ASCII sketch plus a clear description.
   - Show the current design next to the options for comparison, when practical.
   - Label each option (A, B, C, ...) with 1–2 sentences on what makes it different (layout, hierarchy, density, style, motion).
   - Use realistic sample data from the app, not lorem ipsum, and keep the options within the project's theme unless I ask for a new style.
3. **Animation/motion**: when the change involves motion, the mockups must actually animate (e.g. HTML/CSS/JS), not show static frames:
   - Give each option a replay control and a slow-motion toggle.
   - For each option, state the trigger, what moves, the duration, and the easing/curve.
   - Follow the platform's motion conventions and say how the option behaves when reduced motion is enabled.
4. Mockups are previews only, not code to copy; the final result is built with the project's own framework, components, and theme.
5. **Stop and wait** for my choice. I may pick one, combine parts of several, or ask for new options.
6. After I choose, continue with the change plan (see "Plan before changing anything") for the chosen design, then implement it.

Exception: small, precise tweaks I describe exactly (e.g. "change the padding to 16", "make the title bold", "make the fade 200ms") do not need mockups.

## Code review

When I ask for a code review, review only (do not edit anything), then report:

1. **Findings list**, sorted from most to least severe, numbered continuously across groups:
   - 🔴 **Critical**: bugs, crashes, data loss, security issues, broken functionality.
   - 🟠 **High**: likely bugs in edge cases, memory leaks, performance problems, missing error handling.
   - 🟡 **Medium**: maintainability, wrong patterns, duplication, deviation from project conventions.
   - 🟢 **Low**: style, naming, readability, small improvements.

   Each finding: `file:line`, what is wrong, why it matters (concrete impact), and the suggested fix in 1–2 sentences. Only report real issues; skip empty groups. If nothing is wrong, say so.

2. **Fix batches**: group the suggested fixes into small batches, ordered by priority (most critical first). Keep related fixes (same file or same concern) in the same batch. For each batch, list the finding numbers it covers, the files it touches, and its risk.

3. **Stop and wait** for me to choose which batch(es) to apply. Apply one batch at a time following the normal flow (plan → approval → edit → verify → end-of-task report), then offer the next batch.

## Git commit message at the end of every task

Every time a task that changed files in a git repository is finished, end the reply with a commit message (after any other end-of-task report, such as manual testing steps):

- Provide a ready-to-copy commit message inside a fenced code block (` ```text `), with nothing else inside the block.
- Follow the style of the repository's existing commits (check `git log`). If there is no clear style, use Conventional Commits in English: `type(scope): summary` (types: `feat`, `fix`, `refactor`, `style`, `chore`, `docs`, `test`, `perf`), with a summary of max ~72 characters.
- **Keep it short**: the summary line, plus at most 1–2 short sentences after a blank line only if really needed. No long bullet lists, no file-by-file details.
- If the conversation continues and files change again, give an **updated** commit message that covers all changes not yet committed (the whole task so far), not only the latest change.
- Never add `Co-Authored-By` or any other AI attribution lines (trailers, "Generated with" footers) to commit messages or PR descriptions.
- Only provide the message. Do not run `git commit` yourself (see Git below).

## Git

- Do not `commit`, `push`, create branches, or rewrite git history unless asked.
