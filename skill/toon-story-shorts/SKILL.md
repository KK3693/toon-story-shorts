---
name: toon-story-shorts
description: Make 55-67 s vertical 3D cartoon story shorts in the measured Ricks Clips style with Blender: ideas, fact-checked script, build, render, finish, and a pass/fail style check.
---

# Toon Story Shorts (free skill)

Makes original 55-67 s vertical shorts that match the measured craft of the Ricks Clips style: script formula,
edit grammar, light arc, camera motion, one-word captions and loudness. Every target below is a number measured
on 20 viral shorts in that style (30 fps, frame by frame). Not affiliated with Ricks Clips.

Copy the craft, never the content: no reference stories, lines, characters, music or channel name in the user's
videos. True stories only, facts checked with opened sources; disputed stories are told as "legend says".

## Where things run
| Step | Where |
|---|---|
| Ideas, fact check, script, titles | this chat |
| Word timings, shot plan, episode build script | this chat (Python) |
| Build the .blend, render frames, run CHECK | the user's PC, Blender 4.5 only, by double-clicking the numbered .bat files |
| Grade, transitions, captions, sound mix, MP4 | this chat (`tools/bl/finish_ep.py`, `tools/captions.py`, `tools/mix.py`) |

The project folder (the GitHub download) holds the Blender pipeline in `tools/bl/`, the worked example in
`examples/ep01_hanoi/`, and the launchers `1-GET-ASSETS`, `2-DOCTOR`, `3-BUILD-EXAMPLE`, `4-RENDER-TEST`,
`5-RENDER-ALL`, `6-CHECK`. If the user added that folder to the chat, read and write files there directly;
otherwise ask them to upload what you need (voice file, frames as zip parts, the MP4 to check).

## First use (setup)
1. Ask the user to double-click `2-DOCTOR.bat` and paste its last line. Continue only on `ALL 8 CHECKS PASSED`;
   otherwise walk them through the printed fix lines one at a time.
2. Optional proof the pipeline works: `3-BUILD-EXAMPLE.bat`, then `4-RENDER-TEST.bat` (150 frames).

## Phase 1 - ten ideas
Exactly 10 numbered ideas in the user's niche. Each: title (4-8 words), hook line, twist, 2-3 big visual moments,
true / disputed / legend (search the facts BEFORE offering), and a 0-12 topic score. The best stories are an absurd act
with a hidden practical reason ("the city paid for rat tails"). The user picks a number or brings their own topic;
fact-check their topic the same way and show the sources.

## Phase 2 - script (the formula)
200-260 words for 55-67 s, numbers written as words, one narrator.
1. Hook (line 1, 0-3 s): the absurd act as a paradox, said as fact. No greeting, no question.
2. Setup (3-12 s): who, where, when, what everyone assumed.
3. Escalation (12-35 s): three beats, each bigger and more specific; one skeptic joke.
4. "You see," reveal (35-50 s): the hidden mechanism in plain words, one analogy.
5. Twist (50-62 s): the consequence nobody planned; the music stops on this line.
6. Button (last line): a short dry callback that lands on a picture.
Score it /20 (hook 4, clarity 4, escalation 4, reveal 4, twist 4); rewrite until 16+. Deliver the script in a copyable
block, word count, estimated length, the FACTS with source links, and recording tips. Save as `script.txt`.

## Phase 3 - voice and timing (lock it)
Voice: the user's own recording or ElevenLabs (a deep narrator voice, stability about 50, similarity about 75,
style 0, speed 1.05). Never edit, stretch or re-time the voice; if it is too long, shorten the script and re-record.
Word timings `words.json` (`[{"word","start","end"}]`) from faster-whisper; fix misheard words by hand.
`python tools/script_stats.py words.json`: 3.6-4.1 words/s, first word <= 0.15 s, longest pause <= 0.9 s.
Total frames = round(duration x 30). The timing is now locked.

## Phase 4 - shot plan (before any code)
18-28 shots, one row each: frames, the phrase it covers, cue words for mid-shot actions, set, light preset, camera move,
characters with pose/expression beats, cards, SFX. Every phrase covered once, in order; no shot under 6 frames.
Edit grammar (measured): a scene change every 2.75 s median; bursts of 0.6-1.5 s in action, one 6-12 s hold on the
reveal; continuous moves over cuts; place changes by a 3-9 frame dissolve or a 6-frame white flash into the payoff;
0-3 hard cuts. Shot menu: hook close-up on frame 0, one aerial wide, a two-shot for the skeptic joke, an insert on the
key object, one POV, one cutaway for the reveal, a physical payoff on the final word. Light arc: bright setup,
dark/teal tension, warm interiors, a night trough, golden/dusk turn, snap-bright payoff. Faces and key props stay out
of the caption band (58-70 % of the height).

## Phase 5 - build (Blender pipeline, `tools/bl/`)
Copy `tools/bl/ep01.py` and `tools/bl/ep01_cams.py` to a new episode name and rewrite SHOTS, CAMS, the cast, props and
`scene(f)` for the new story; keep the library calls. Files: `lib.py` (Eevee Next, AgX Punchy, toon shader, ink
outline, cameras, sky), `chars.py` + `faces.py` (bean toon cast; a new protagonist needs 3+ signature traits that differ
from the reference look), `sets.py` (street, tunnel, bath, office, village, stage), `props.py` (props and printed
cards), `ph.py` (Poly Haven photo materials, props, four HDRI skies keyed to the light arc, finish). The example's
`examples/ep01_hanoi/ep01_upgrade.py` shows the final look pass. Faces and cards are painted with Pillow here in
the chat; copy the new `faces/` and `cards/` PNGs to the PC, because Blender on the PC has no Pillow.
Coordinates are authored three.js style: `P(x, y, z) = (x, -z, y)`; character front = +z.

## RULE BOOK - tick every box before any long render
A box is ticked only by a script's PASS output or a picture you looked at, never by opinion.
- Gate 0, inputs: script approved, voice final and untouched, `words.json` locked, shot list complete.
- Gate 1, 5-second test first: build only frames 1-150, render on the PC, finish with sound and captions, send it.
  Wait for the user's "go" before the full episode.
- Gate 2, camera (`python tools/bl/gate_camera.py`, FAILS: none): moving >= 2 px/f at 720 wide on 50-94 % of frames;
  median speed 2.4-8 px/f; peaks <= 25 px/f except impact kicks; no static shot; push-in 0.10-0.40 %/f.
- Gate 3, look stills (`ep01.py --preview 270 480 8 "<one frame per shot>"`, then `gate_look.py`, FAILS: none):
  median luma 105-125, contrast 47-60, shadow <= 17 %, saturation 41-52 %; a night trough (luma < 85) between 30 and
  95 % of the runtime; no camera inside walls; subject not cut; labels readable; no pure-black limbs.
- Gate 4, final: `6-CHECK.bat` on the finished MP4 must print PASSED.

## Phase 6 - render (PC)
The user double-clicks the episode's RENDER launcher (copy `5-RENDER-ALL.bat`, change the folder and .blend name).
It is resumable: finished frames are skipped. An Intel laptop GPU does about 4-6 s per frame at 1080x1920, 24
samples (a 66 s episode is about 2-3 hours). Bring the frames back as zip parts of 500 frames.

## Phase 7 - sound, captions, finish (this chat)
- Mix: `python tools/mix.py voice.mp3 music.wav sfx.wav --music-db -9 --sfx-db -9 --out mix.wav` (bed 5-10 dB under
  the voice). Music stops on the twist line.
- Captions: `python tools/captions.py words.json captions.ass`: one word per card, white Nunito Black, black stroke,
  centred at 63 % height.
- Finish: `python tools/bl/finish_ep.py <frames> mix.wav captions.ass tools/fonts out.mp4` (the measured grade, 5-frame
  dissolves, 6-frame white flash into the payoff, loudness about -14 LUFS, true peak below -1 dB, H.264 CRF 17).
- Check: `python tools/check_short.py out.mp4 --words words.json` here, or `6-CHECK.bat` on the PC. Both print the
  same PASS and FAIL lines. Fix every FAIL before delivering.

## Targets (pass/fail; measured medians of the 20 reference shorts)
| Check | Target |
|---|---|
| Length | 55-67 s |
| Narration | 200-260 words, 3.6-4.1 words/s |
| Brightness (median luma) | 105-125 |
| Contrast (luma SD) | 47-60 |
| Saturation | 41-52 % |
| Shadow (luma < 40) | <= 17 % of pixels |
| Crushed frames outside the night trough | <= 0.5 s |
| Night/tension trough | >= 1 s of luma < 85 between 30 and 95 % of runtime |
| Camera moving | 50-94 % of frames |
| Loudness / true peak | -15 to -13 LUFS / <= -1.0 dB |
| Black frames | none |
| Format | 1080x1920, 30 fps |

## Publish and learn
Title formula: the paradox in 4-8 words. One-line description with the source. 0-3 hashtags. No intro, outro or
subscribe ask inside the short. Log every upload (views at 24 h, 72 h, 7 d, viewed vs swiped, average % viewed) and
compare the top 3 with the bottom 3 every 10 uploads.
