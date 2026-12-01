# Preset keys (shorts-editor)

A preset is a JSON file. Any key you leave out falls back to `bold-pop.json`. Colours are `#RRGGBB`.
Fonts: a file name in `assets/fonts/` (or a path relative to the preset) + the font's family name as the system sees it.

| Key | Default | What it does |
|---|---|---|
| `font_file`, `font_name` | Poppins-Black.ttf, "Poppins Black" | caption font |
| `font_size` | 100 | caption size (px on a 1080×1920 frame) |
| `style` | "outline" | "outline" (text with a thick outline) or "box" (text on a box, `box_color`) |
| `uppercase` | true | ALL CAPS captions |
| `strip_punctuation` | true | drop trailing commas / full stops (keeps ? and !) |
| `text_color`, `outline_color`, `outline`, `shadow` | white, black, 7, 3 | base caption look |
| `highlight_color` | #FFE14D | the word being spoken |
| `emphasis_color` | #4DFF88 | emphasis words (`emph: true` in plan.json) |
| `emphasis_always` | true | emphasis words stay coloured for the whole line, not only while spoken |
| `pop` | 114 | % size of the spoken word (100 = no pop) |
| `chunk_pop` | true | each new caption line pops in from 70 % |
| `words_per_chunk`, `max_chars` | 3, 16 | how many words are on screen at once |
| `caption_margin` | 560 | distance of the caption line from the bottom edge (px) |
| `hook` | true | show the hook title at the start |
| `hook_font_file`, `hook_font_name`, `hook_size` | caption font, 80 | hook title font |
| `hook_text_color`, `hook_box_color`, `hook_margin` | #111111, #FFE14D, 230 | hook title colours and distance from the top |
| `zoom`, `zoom_level`, `zoom_focus_y` | true, 1.12, 0.4 | punch-in zooms, how far, and where the face is (0 top … 1 bottom) |
| `cut_pauses` | 0.7 | cut silences longer than this many seconds (null = only trim the start and end) |
| `fill` | "blur" | landscape footage: "blur" (blurred background) or "crop" |
| `sfx`, `whoosh_db`, `pop_db` | true, −14, −20 | sound effects and their levels |
| `music`, `music_db` | null, −20 | a music file (ducks under the voice) and its level |
| `denoise` | true | light background-noise reduction on the voice |
| `progress_bar`, `progress_color` | false, #FFE14D | a thin progress bar along the bottom |
| `keywords` | [] | words that are always emphasised (brand names, catchphrases) |
| `whisper_model`, `language` | "small", null | transcription model and language (null = detect) |
| `crf`, `x264_preset` | 18, "medium" | video quality / encode speed |
