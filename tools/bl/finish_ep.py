# finish_ep.py — grade + transitions + captions + audio -> final MP4, then QA.
# Usage: python3 finish_ep.py <frames_dir (f0001.jpg..)> <mix.wav> <captions.ass> <fontsdir> <out.mp4>
import sys, os, subprocess, numpy as np
from PIL import Image
import ep01_cams as K
from finish_grade import grade_frame
from concurrent.futures import ProcessPoolExecutor

SRC, MIX, ASS, FONTS, OUT = sys.argv[1:6]
TMP = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'graded'); os.makedirs(TMP, exist_ok=True)
DIS = 5      # cross-dissolve length (reference: 3-9 frames)

def load(f): return np.asarray(Image.open(os.path.join(SRC, f'f{f + 1:04d}.jpg')).convert('RGB'))
def g(f): return grade_frame(load(f), K.shot_at(f)[3]).astype(np.float32)

def work(f):
    s = K.shot_at(f); a = s[1]; img = g(f)
    if s[4] == 'dis' and a > 0 and f - a < DIS:            # dissolve from the held last frame of the outgoing shot
        w = (f - a + 1) / (DIS + 1); img = img * w + g(a - 1) * (1 - w)
    if s[4] == 'flash' and f - a < 6:                       # white flash into the payoff
        w = (1 - (f - a) / 6) * 0.7; img = img * (1 - w) + 255 * w
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(TMP, f'g{f:04d}.jpg'), quality=95)
    return f

if __name__ == '__main__':
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as ex:
        for f in ex.map(work, range(K.NF), chunksize=16):
            if f % 200 == 0: print('graded', f, flush=True)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-start_number', '0', '-i', os.path.join(TMP, 'g%04d.jpg'), '-i', MIX,
           '-vf', f'ass={ASS}:fontsdir={FONTS}', '-frames:v', str(K.NF), '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p',
           '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT]
    subprocess.run(cmd, check=True); print('WROTE', OUT)
