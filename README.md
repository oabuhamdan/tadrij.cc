# Masar (مسار)

A learning platform built around illustrated roadmaps, in Arabic and English with full right-to-left layout. Visitors browse paths, courses, live trainings and trainers; learners follow a path at a chosen depth and track progress; trainers curate the paths they own and review contributions; platform staff oversee everything.

Status: development environment only. The app is built screen by screen by the agent loop described below; `docs/roadmap.md` shows what is done.

## Design
The designs are not in this repo. They are read from the published canvas: https://claude.ai/artifact/1AT7WjaeHpCpwztak2bgfY (open it, use the pages menu, press Play to click through). `docs/design.md` maps each screen code to its file and summarises tokens and behaviour.

## Prerequisites
- [Claude Code](https://claude.com/claude-code), signed in to the account that can open the design link
- Docker (runs Postgres), Python 3.12 or newer, Node.js with npm, Google Chrome (end-to-end tests drive the installed Chrome)

## One-time Claude Code setup
The agents use skills from plugins. Install them once per machine (project settings already enable them):
```
/plugin marketplace add anthropics/claude-plugins-official
/plugin install superpowers@claude-plugins-official
/plugin install mattpocock-skills@claude-plugins-official
/plugin install frontend-design@claude-plugins-official
/plugin install code-review@claude-plugins-official
/plugin install code-simplifier@claude-plugins-official
/plugin install security-guidance@claude-plugins-official
/plugin install context7@claude-plugins-official
```
Then confirm the `mattpocock-skills` files the agents read exist: `ls ~/.claude/plugins/cache/claude-plugins-official/mattpocock-skills/*/skills/engineering/{to-spec,to-tickets,implement,tdd}`.

## Build it
```
git init            # the loop needs a git repo (one commit per feature side)
claude              # then type /orchestrate
```
`/orchestrate` runs up to four independent roadmap items at once, each in its own git worktree (`../masar-wt/<slug>`, branch `item/<slug>`) and slot, so agents never share files, databases or ports. Per item it plans, then builds the backend and the frontend, judging (including a security review) and reviewing each side, and merges the finished branch into `main`. It pauses after items 2, 7, 17 and 21. Hand-written project rules are in `CLAUDE.md`; the domain glossary is `CONTEXT.md`; decisions are in `docs/adr/`.

## Run it (after roadmap item 1)
```
make setup   # copies .env.example to .env if missing, starts the database, installs, migrates, seeds
make dev     # API on http://127.0.0.1:8100, web app on http://127.0.0.1:5273 (Ctrl-C stops both)
```
Checks: `make check-backend`, `make check-frontend`, `make e2e`, `make check`, `make gen-api` (see `CLAUDE.md`).

## Rules agents follow
In `CLAUDE.md`: parallel work, production and security, media (third-party URLs only, never stored here), readable code. Decisions: `docs/adr/`.

## Layout (target)
- `backend/`: FastAPI service, migrations and seed
- `frontend/`: React and TypeScript web app, Playwright suite in `frontend/e2e/`
- `docs/`: `roadmap.md`, `design.md`, architecture decisions in `adr/`, agent configuration in `agents/`
- `.scratch/`: specs and tickets per roadmap item
- `.claude/`: project settings, the build-loop agents and the `orchestrate` and `design-source` skills
