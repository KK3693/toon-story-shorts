# Toon Story Shorts — free Claude skill

Make 60-second vertical 3D cartoon story shorts in the measured **Ricks Clips style** with Claude and Blender.
Every style target is a number measured frame by frame on 20 viral shorts, and a free check blocks your video until
it matches. Not affiliated with Ricks Clips; it copies the craft, never the content.

## What it makes

- A true, fact-checked story script in the paradox-hook formula (hook, escalation, "You see" reveal, twist).
- A Blender 4.5 build of the whole short: toon characters, photo-real sets from free Poly Haven assets, a light arc,
  moving cameras, one-word captions.
- A pass/fail **CHECK** on any finished MP4: brightness, contrast, saturation, dark frames, night trough, camera
  motion, loudness, true peak, length, format.
- A worked example: the 1902 Hanoi rat bounty, from first build to final look.

**You install one program: Blender.** No Python, no FFmpeg, no command line.

## Install (about 15 minutes)

1. **Download this folder.** On this page: **Code → Download ZIP**.
2. **Unblock it.** Right-click the zip → **Properties** → tick **Unblock** → **OK**.
   (Windows blocks scripts that came from the internet; this one click allows them.)
3. **Extract it.** Right-click the zip → **Extract All** → choose your Desktop.
4. **Get Blender 4.5 LTS.** Open [blender.org/download/lts/4-5](https://www.blender.org/download/lts/4-5/) →
   **Windows – Portable (.zip)**. Unblock it the same way, then **Extract All** into the `tools\blender` folder
   inside the extracted folder. If Windows Security says *"Part of this app has been blocked"*, Smart App
   Control is blocking a brand-new build: get the previous one (`blender-4.5.16-windows-x64.zip` from
   [download.blender.org/release/Blender4.5](https://download.blender.org/release/Blender4.5/)) and extract
   that instead. The `.bat` files tell you if this happens.
5. **Get the free assets.** Double-click **`1-GET-ASSETS.bat`** (about 175 MB from Poly Haven, CC0).
6. **Run the doctor.** Double-click **`2-DOCTOR.bat`**. Every line should say PASS, ending with
   `ALL 8 CHECKS PASSED`. Any FAIL line tells you the fix.
7. **Add the skill to Claude.** In Claude: **Customize → Skills → + → Create skill → Upload a skill** → choose
   **`toon-story-shorts.zip`** from this folder. (Code execution must be on: Settings → Capabilities.)
   Or simply attach `toon-story-shorts.zip` to a new chat.
8. **Connect the folder.** In the Claude desktop app, start a chat → **+** → **Add folder** → choose this folder.
   Type: `Set up the toon story shorts skill from this folder.`

## Make a short

In that chat:
1. `Give me 10 ideas in the money niche.` (or bring your own topic: `Use my topic: ... Check every fact first.`)
2. `Write the script.` Claude scores it against the formula and shows the sources.
3. Record the voice (your own, or ElevenLabs). Upload it. Claude locks the timing and plans every shot.
4. Claude writes the build. You double-click the build and render launchers it gives you. A 5-second test comes first.
5. Claude adds sound, captions and the grade, then runs the check. Only a PASSED video is delivered.

## Check any video

Put one or more `.mp4` files in the `check` folder and double-click **`6-CHECK.bat`**.
Each video gets PASS or FAIL per line and a final **PASSED** or **BLOCKED**.

## Try the example

`3-BUILD-EXAMPLE.bat` builds the Hanoi episode (about 2 minutes). `4-RENDER-TEST.bat` renders its first 5 seconds
into `episodes\hanoi\ep01_frames`. `5-RENDER-ALL.bat` renders all 1,991 frames (2-3 hours on a laptop; safe to stop
and start again).

## What's inside

| Path | What |
|---|---|
| `1-…6-*.bat` | the launchers (each one runs Blender in the background) |
| `tools/bl/` | the Blender pipeline: render setup, toon shader and outline, cast, faces, sets, props, cameras, gates |
| `tools/check.py` | the style check (runs inside Blender) |
| `tools/check_short.py` | the same check for Claude's own workspace (FFmpeg + OpenCV) |
| `examples/ep01_hanoi/` | the final-look pass, camera and story fixes, our crown and coin assets |
| `toon-story-shorts.zip` | the skill to upload to Claude |

## Licences

- Code in `tools/` (except `tools/bl/`) and the skill text: MIT (`LICENSE`).
- `tools/bl/` (Blender Python scripts): GPL-3.0-or-later (`tools/bl/LICENSE`), as Blender add-on code.
- Caption font Nunito Black: SIL Open Font License (`tools/fonts/OFL.txt`).
- Poly Haven assets are CC0 and are downloaded by `1-GET-ASSETS.bat`, not stored here.
- Faces, cards, crown and coin art in this repo are original and covered by the MIT licence.
