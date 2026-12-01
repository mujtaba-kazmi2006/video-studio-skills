# Third-party software and assets in this repo

| Folder | Project | Licence |
|---|---|---|
| `skills/paper-reel/` | paper-reel — Haider Farooq, github.com/haiderfarooq3/paper-reel (vendored from cth9191/animate) | MIT (`skills/paper-reel/LICENSE`, `NOTICE.md`) |
| `skills/lemo-opuscar/` | Lemo-Opuscar skill — LemoLab, github.com/lemomo-ai/lemo-opuscar (library downloaded at runtime) | MIT |
| `skills/huashu-motion/`, `vendor/huashu-motion/` | huashu-motion 0.3.1 — Huashu, github.com/alchaincyf/huashu-motion | MIT (`vendor/huashu-motion/LICENSE`, `THIRD_PARTY.md`) |
| `skills/bang-motion/` | bang-motion — Bang Tutorial, github.com/bangtutorial/bang-motion | MIT (`skills/bang-motion/LICENSE`) |
| `shared/fonts/` | Barlow, IBM Plex Mono, Plus Jakarta Sans, Outfit | SIL OFL 1.1 (`shared/fonts/OFL.txt`, `LICENSES.md`) |
| `skills/shorts-editor/assets/fonts/` | Poppins, Anton, Bebas Neue (Google Fonts) | SIL OFL 1.1 (`OFL.txt`) |
| `skills/shorts-editor/assets/sfx/` | "Swosh swoosh whoosh" by qubodup, "Pop Click" by GameAudio, "Bubble Pop" by Mafon2 (Freesound) | CC0 (`CREDITS.md` there) |
| Python: faster-whisper (installed by install.sh) | SYSTRAN | MIT |

Changes made here: huashu `bin/om` looks in `vendor/`; `tools/sounds/openverse.py` writes to the current project;
`tools/bang/render.sh` uses the voiceover skill. Everything else is as published.
The paper-reel engine's default box character belongs to its original project's style — re-skin it with your own character
before publishing (see `skills/video-director/references/engines.md`).
