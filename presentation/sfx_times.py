'''Find when things happen in the chat footage: send clicks, the paid receipt, the approval card.'''
import json, sys, numpy as np, imageio_ffmpeg
W, H, FPS = 384, 216, 20
gen = imageio_ffmpeg.read_frames(sys.argv[1], output_params=['-vf', f'crop=1536:864:0:0,scale={W}:{H},fps={FPS}'], pix_fmt='rgb24')
next(gen)
def near(a, c, tol): return (np.abs(a.astype(int) - c).max(axis=-1) < tol)
rows = []
for i, raw in enumerate(gen):
    f = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
    col = f[:, 30:265]
    send = f[791 // 4, 1005 // 4].astype(int).tolist()
    rows.append((i / FPS, send, int(near(col, (21, 128, 61), 22).sum()), int(near(col, (180, 83, 9), 25).sum())))
events = {'send': [], 'paid': None, 'alert': None}
prev_dark = True
for t, s, g, a in rows:
    dark = sum(s) < 620
    if prev_dark and not dark: events['send'].append(round(t, 2))
    prev_dark = dark
    if events['paid'] is None and g > 300: events['paid'] = round(t, 2)
    if events['alert'] is None and a > 150: events['alert'] = round(t, 2)
print(json.dumps(events))

