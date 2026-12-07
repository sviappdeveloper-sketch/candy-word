# Architecture — Candy Word

> Owned by the architect (Claude). Implementers (Gemini / Jules) read this, but do not edit it.
> Detailed history and current state: `CLAUDE.md` (Turkish).

## Purpose
Casual Turkish word puzzle game with clans.

## Platforms and technology
- Web game in one HTML file, wrapped in an Android WebView (Java).
- Firebase Auth (anonymous) + Firestore for clans.

## Repository layout
- `app/src/main/assets/index.html` → game.
- `app/src/main/assets/fb/` → Firebase SDK + config.
- `app/src/main/java/...` → Android wrapper.
- `firestore.rules` → database rules.

## Data and backend
- Firestore, anonymous sign-in; clan data. Rules in `firestore.rules`.

## Build and release
- `build-apk.yml` builds a signed APK on every push to `main`. The signing key is only in GitHub secrets (`CANDYWORD_KEYSTORE_B64`, `CANDYWORD_KEYSTORE_PASSWORD`).
- Not yet published to Play / App Store.

## Product requirements (must not regress)
- Existing levels, clan features and progress must keep working.

## Decisions
- Old signing key was exposed and replaced (2026-12-07); keys must never be committed again.

## Workflow: architect → implementer
1. The owner tells Claude what they want (in Turkish).
2. Claude updates this file if the design changes and opens small GitHub issues labelled `gemini-task` (in English).
3. The owner asks Jules / Gemini to implement an issue. The implementer works on a `gemini/...` branch and opens a pull request.
4. Claude reviews the PR against the issue, `AGENTS.md` and this file. The owner merges only after review.
5. Merging to `main` may start builds or store uploads (see "Build and release"); version bumps and releases are done deliberately, not inside feature PRs.
