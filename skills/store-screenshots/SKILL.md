---
name: store-screenshots
description: Set up store screenshot generation for an app project. Analyzes the app to pick the features worth showing, writes captions for every locale, matches the app's colors and fonts, and installs a generator that renders framed Play Store / App Store screenshots and a landscape banner from manual screenshots. Use when the user asks for store screenshots, promo frames, screenshot mockups, a store banner, or runs /store-screenshots.
argument-hint: [init|render|update]
---

# Store screenshots

Sets up `<project>/screenshots/` so the user only has to take the
screenshots by hand and run one command:

```
python screenshots/generate.py
```

For every store target this writes
`screenshots/framed/<target>/<locale>/<name>.png` at that store's size,
plus the target's banners as `screenshots/framed/<target>/<banner>_<locale>.png`.

## Mode

Arguments given: `$ARGUMENTS`

| First word | Do |
|---|---|
| `init` | Set up a project: sections 1 to 5. |
| `render` | Render and check: section 7. |
| `update` | Refresh the generator in a project: section 8. |
| anything else, or nothing | `init` when `<project>/screenshots/config.json` is missing, `render` when it exists. Say which one you picked. |

`init` in a project that already has `screenshots/config.json` changes
nothing: tell the user it is set up and offer `render` or `update`.

The skill's files: `init.py` installs the generator into a project, and
`generator/` is what gets installed. Read `generator/generate.py`,
`generator/config.example.json` and the templates in
`generator/templates/` before writing a config: every template
placeholder and CSS variable you can set is documented there.

## 1. Choose the targets and frames

Ask this first, before looking at the app, as one multi-select question:
where will the screenshots be used? Offer Play Store, App Store, and
another store the user names.

A target is a store with its own image size, its own `raw/` folder and its
own output folder. Two are built in:

| Target | Size | Layout | Frame | Banners |
|---|---|---|---|---|
| `playstore` | 1080x1920 | `phone` | Android | `feature_graphic` 1024x500, `banner` 1920x1080 |
| `appstore` | 1320x2868 | `phone` | iPhone | `banner` 1920x1080 |

The App Store accepts only exact sizes and the list changes. When
`appstore` is chosen, check
https://developer.apple.com/help/app-store-connect/reference/screenshot-specifications
and, if 1320x2868 is no longer listed for iPhone, use the largest
portrait iPhone size that is.

For any other store:

1. Look up that store's own screenshot requirements on the web: accepted
   sizes, aspect ratio, file format, how many screenshots.
2. Show the user what you found, with the source URL, and the size you
   propose. Wait for their confirmation. If the requirements cannot be
   found or read with certainty, ask the user for the size.
3. Give the target a short lowercase name (`microsoft`, `appgallery`) and
   a layout: `phone` when the store shows phone screenshots, `plain`
   (no device frame) for desktop, tablet or TV.

Then ask, for each `phone` target, which frame to draw. This becomes the
target's `device`:

| Frame | `device` |
|---|---|
| Android, plain screen | `android` |
| Android, punch-hole camera | `android-punch` |
| iPhone, plain screen | `iphone` |
| iPhone, notch | `iphone-notch` |
| iPhone, Dynamic Island | `iphone-island` |

Play Store gets an Android frame and App Store an iPhone frame; for
another phone store ask which family too. A plain frame trims the status
bar off the screenshot. A frame with a camera draws a clean status bar
in its place, so the camera never covers the app.

## 2. Understand the app

Look at the project before proposing anything:

- **Name and icon**: launcher icon source (e.g. `assets/icon/`,
  `flutter_launcher_icons` config), display name.
- **Locales**: the app's own localization. For Flutter read `l10n.yaml`
  and the `.arb` files in its `arb-dir`; elsewhere look for `values-xx/`,
  `*.lproj`, i18n JSON. One caption per locale the app ships.
- **Theme**: primary, secondary/accent and surface colors (Flutter:
  `ThemeData`, `ColorScheme`, color constants; elsewhere the design
  tokens). Note the dark shades usable for a background gradient.
- **Fonts**: the font families the app uses and the `.ttf`/`.otf` files in
  the repo (`pubspec.yaml` fonts, `assets/fonts`, `assets/google_fonts`).
  The templates need a body font in weights 500 and 700, and a brand font
  for the app name on the banner. If the app loads fonts at runtime
  (e.g. `google_fonts` without bundled files), tell the user which files
  are needed and ask before downloading anything.
- **Features**: pages/routes, navigation, README, store listing text, home
  screen widgets, dark mode, onboarding. Figure out what the app is for
  and who it is for.
- **Visual assets**: the shapes in the icon, illustrations, patterns and
  the icons the UI uses. Section 5 draws decorations from them.

## 3. Propose the shot list

Pick the screens that sell the app, in store order. Eight at most: the
Play Store takes no more than 8 phone screenshots (the App Store 10).
Fewer is right when the app has fewer distinct things to show.

- The first 2 or 3 carry the core promise: most people never scroll
  further.
- One clear benefit per screen; no two screens about the same thing.
- Include a home screen widget (as `"layout": "widget"`) and a dark mode
  shot when the app has them.
- Name the files `NN_short_name` (`01_home`, `02_quran`, ...).
- A screen that exists on only some targets (an Android home screen
  widget) lists them in `"targets"`.

Captions, written natively per locale (not word-for-word translations):

- Title: a benefit, at most ~26 characters so it stays on one line.
- Subtitle: what the screen offers, at most ~55 characters (two lines).
- Match the app's tone and the wording its own UI uses.

Present the list to the user as a table (file, screen, how to set it up,
caption per locale) and let them change it before writing files.

## 4. Install the generator

1. Run the installer with the locales from section 2 and the targets from
   section 1 (`python3` on macOS/Linux):

   ```
   python "${CLAUDE_SKILL_DIR}/init.py" <project>/screenshots --locales en id --targets playstore appstore microsoft=1920x1080:plain
   ```

   A built-in target is passed by name, any other as
   `name=WIDTHxHEIGHT:layout`. It copies `generate.py` and `templates/`,
   creates `raw/<target>/<locale>/` for every pair, ignores `raw/`,
   `framed/` and `preview/` in `screenshots/.gitignore`, and writes a
   `config.json` with `locales` and `targets` filled in. If `screenshots/`
   already holds something else, ask for another folder name.
2. Fill in the rest of `screenshots/config.json`, replacing the example
   values:
   - `targets.<name>.device`: the frame chosen in section 1.
   - `targets.<name>.source_width`: screenshot width in pixels on the
     device used for that target; `crop_top`: status bar height in those
     pixels (around 100 at 1080). The device is not known yet, so keep
     the installer's values and correct both in section 7, once the real
     screenshots are in.
   - `vars.app_name`, `images.icon`: paths are relative to `screenshots/`.
   - `vars.tagline_1`, `tagline_2`, `tagline_sub` per locale, for the
     banners: a two-line tagline (the second line is the key benefit,
     shown in `accent`), each line at most ~20 characters, and a one
     sentence subtitle of at most ~90 characters.
   - `fonts` and `theme`: map the app's theme onto every CSS variable in
     the example. Background gradient from the darkest brand shades,
     `accent` from the brand's highlight color, `blob-*` as faint
     tints (alpha under 0.12) for the default decorations, `glow-*` from
     accent/primary with alpha, `title`/`subtitle` with strong contrast
     on the background. For a light brand, a light gradient with dark
     text is fine; keep the contrast. `brand-style` and `brand-weight`
     style the app name on the banner (`normal` or `italic`, and a
     weight the brand font has). When the app bundles no font files,
     leave `fonts` empty and name system fonts in `font-body` and
     `font-brand`; tell the user the text then follows the fonts
     installed on the machine that renders.
   - `banner.shots`: two app screens (not widget shots), back then
     front; the front phone is the strongest screen. A target without
     `banners` renders none.
   - `captions`: from section 3, in store order: the order is the order
     of the frames in the panorama. Widget entries get
     `"layout": "widget"` and `"crop": [top, bottom]`, or
     `"crop": {"<target>": [top, bottom]}` when the targets' screenshots
     differ in size; adjust the crop once the real screenshot is in.
3. Write `screenshots/SHOTLIST.md` for the user, in the language they
   write to you in, one section per target:
   the device to capture on (Android phone, iPhone or simulator,
   desktop), the folder `screenshots/raw/<target>/<locale>/`, and one row
   per screenshot with file name, screen and setup (data to show,
   light/dark, scroll position). Add these capture tips:
   - Same device for every shot of a target: the phone in the frame is as
     tall as the screenshot, so mixed devices give mixed heights.
   - No notifications, full battery or clean status bar (Android demo
     mode).
   - Realistic demo data, no personal data.
   - Widget shots on a plain #00FF00 wallpaper.
   - Save as `<name>.png` (jpg/webp also fine), switching the app
     language for each locale.
   - Every target is filled on its own: the generator never borrows a
     screenshot from another target's folder.

## 5. Choose the decorative elements

The background of a target's frames is one wide panorama cut into
slices, so a shape drawn across a frame's edge continues in the next
screenshot. What is drawn there is `decor.html`; the default in
`templates/` is a set of soft bubbles. The user picks the project's own
from six options:

1. Read the rules at the top of `templates/decor.html`, then write six
   options as `screenshots/decor-options/<letter>_<name>.html`
   (`a_crescents.html` ... `f_grid.html`), each built like that file:
   - Three from the app's own assets: redraw as SVG the shapes found in
     section 2 (the icon's outline, a pattern, an illustration's motif).
     Each distinct shape counts, so one icon with a ring and a check
     mark gives two.
   - Three drawn freely, not tied to the app's motifs, each in a
     different direction (for example geometric lines, organic curves, a
     minimal one).
   - When the app has fewer than three usable assets, draw the missing
     ones freely too; with no usable assets all six are free.
   - Every option is a different idea, not one idea in six colors, and
     all six take their colors from the theme's CSS variables.
2. Run `python screenshots/generate.py --preview-decor`. For each option
   it writes `screenshots/preview/decor_<option file name>.png`: the
   first three frames side by side and a banner, with stand-in screens
   where a screenshot is missing. The preview uses the first target, the
   first locale and that target's first banner; the other targets are
   checked in section 7.
3. Look at every preview yourself and fix the option until the shapes
   run on across the frame edges, the captions stay easy to read, and
   the banner works too.
4. Show the user the six preview images themselves (send or display the
   files, not only their paths), each with its letter, one line on what
   it is, and whether it comes from the app's assets or was drawn
   freely. Wait for them to pick the main one; they may ask for changes
   or new options.
5. Copy the chosen option to `screenshots/custom/decor.html`. Keep
   `decor-options/` so the user can switch later.

## 6. Extra styling

- Anything the templates do not cover goes into a project override:
  copy the template into `screenshots/custom/` and edit it there. The
  generator reads `custom/` before `templates/`.
- Extra text for a template: add it to `vars` (one string, or
  `{locale: string}`) or as an extra key on a caption entry, then use
  `{{key}}` in the template. Values are HTML-escaped. Extra images go in
  `images` and become data URIs.
- A layout of its own: `custom/<layout>.html` plus `"layout": "<layout>"`
  on the target, or on the caption entries that use it.
- The drawn status bar takes its color from the top of the screenshot.
  When that picks the wrong color, set `"statusbar_color": "#RRGGBB"` on
  the caption entry, or on the target for all of its frames.

## 7. Render and check

After the user has put the screenshots in `raw/<target>/<locale>/`:

1. Run `python screenshots/generate.py` (`python3` on macOS/Linux). It
   needs Chrome or Edge, lists missing screenshots and skips them, and
   stops if an image does not come out at exactly its target's size.
2. Look at every output image yourself, for every target. Check for
   wrapped or clipped titles, a status bar that is still visible, cropped
   too far or drawn in the wrong color, widget edges with green fringes
   or bad crops, and the banner composition at each banner size.
3. Look at `screenshots/preview/<target>_<locale>.png`, which shows a
   target's frames side by side: the decorations must run on from frame
   to frame, and the phones must sit at the same height and size.
4. Fix captions, a target's `crop_top`, widget `crop`, `statusbar_color`
   or theme values in `config.json` and render again until it looks
   right.

## 8. Update

Brings a project that is already set up to this skill's current
generator:

1. Run `python "${CLAUDE_SKILL_DIR}/init.py" <project>/screenshots --update`.
   It replaces `generate.py` and `templates/` and adds missing entries to
   `screenshots/.gitignore`; `config.json`, `custom/` and `raw/` stay as
   they are.
2. If it reports that `config.json` has no `targets`, the setup predates
   store targets. Tell the user what migrating changes, and after they
   agree: ask which store the existing screenshots were taken for, add
   `targets` to `config.json` (shape: `config.example.json`), move the
   top-level `source_width` and `crop_top` into that target, and move
   each `raw/<locale>/` folder to `raw/<target>/<locale>/`.
3. Compare the templates in `custom/` with the new ones in `templates/`
   and tell the user about overrides that no longer match. An older
   layout override keeps rendering, but without the device frames and
   the panorama background until it uses the `device` and `background`
   placeholders.
4. A target without `device` gets a plain Android frame: offer the
   frames of section 1. A project without `custom/decor.html` gets the
   default bubbles: offer section 5.
5. Continue with section 7.
