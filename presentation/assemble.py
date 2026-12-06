'''Cut the footage to the voiceover, add subtitles, music and sound effects, and join everything into
docs/green-basket-presentation.mp4 (plus docs/green-basket-presentation.srt).

    python assemble.py <path to ffmpeg>

Inputs in build/: slide_*.png, app.webm, chat.webm, marks.json (record2.py), vo/scene*.mp3 (narration),
audio/{music,click,chime,alert,deny}.mp3, sfx_times.json (sfx_times.py on chat.webm).
'''
import json
import pathlib
import re
import subprocess
import sys

FF = sys.argv[1]
HERE = pathlib.Path(__file__).parent
B = HERE / 'build'
SEG = B / 'segments'
SEG.mkdir(exist_ok=True)
LEAD, TAIL = 0.25, 0.45            # silence before and after each line of narration
FADE = 0.3
BG = '0xf5f6f0'
ENC_V = ['-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30']
ENC_A = ['-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2']
# Screen footage is shown at 90% inside a thin frame, leaving a strip below it for the subtitles.
FRAME = 'scale=1728:972:flags=lanczos,pad=1920:1080:96:16:color={bg},drawbox=x=94:y=14:w=1732:h=976:color=0xd9ded4:t=2,'


def duration(path):
    out = subprocess.run([FF, '-i', str(path)], capture_output=True, text=True).stderr
    h, m, s = re.search(r'Duration: (\d+):(\d+):([\d.]+)', out).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


def run(args, cwd=None):
    subprocess.run([FF, '-y', '-loglevel', 'error', *args], check=True, cwd=cwd)


def audio_filter(total):
    return f'[1:a]adelay={int(LEAD*1000)}:all=1,apad,atrim=0:{total:.3f},asetpts=PTS-STARTPTS[a]'


def finish(total):
    return (f'fps=30,format=yuv420p,trim=0:{total:.3f},setpts=PTS-STARTPTS,'
            f'fade=t=in:st=0:d={FADE}:color={BG},fade=t=out:st={total-FADE:.3f}:d={FADE}:color={BG}[v]')


segments = []                      # (file, vo scene, total seconds, footage mapping or None)


def slide(vo_n, image):
    vo = B / 'vo' / f'scene{vo_n}.mp3'
    total = LEAD + duration(vo) + TAIL
    frames = int(total * 30) + 2
    # a slow push-in; drawn at 4K first so the zoom does not shimmer
    v = (f"[0:v]scale=3840:2160,zoompan=z='1+0.035*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
         f":d={frames}:s=1920x1080:fps=30,{finish(total)}")
    out = SEG / f'{len(segments)}.mp4'
    run(['-loop', '1', '-t', f'{total + 0.2:.3f}', '-i', str(B / image), '-i', str(vo),
         '-filter_complex', f'{v};{audio_filter(total)}', '-map', '[v]', '-map', '[a]', *ENC_V, *ENC_A, str(out)])
    segments.append((out, vo_n, total, None))


def footage(vo_n, source, start, end, hold_start=0.0, crop=(1536, 864)):
    '''Fit [start, end] of source to the narration: hold the first frame, then stretch or squeeze the rest.
    crop: (w, h) of the browser viewport inside the recording, scaled up to fill 1920x1080.'''
    vo = B / 'vo' / f'scene{vo_n}.mp3'
    total = LEAD + duration(vo) + TAIL
    factor = (total - hold_start) / (end - start)
    v = (f'[0:v]crop={crop[0]}:{crop[1]}:0:0,scale=1920:1080:flags=lanczos,{FRAME.format(bg=BG)}'
         f'trim={start}:{end},setpts=(PTS-STARTPTS)*{factor:.4f},'
         f'tpad=start_mode=clone:start_duration={hold_start}:stop_mode=clone:stop_duration=2,{finish(total)}')
    out = SEG / f'{len(segments)}.mp4'
    run(['-i', str(source), '-i', str(vo),
         '-filter_complex', f'{v};{audio_filter(total)}', '-map', '[v]', '-map', '[a]', *ENC_V, *ENC_A, str(out)])
    segments.append((out, vo_n, total, (source.name, start, end, hold_start, factor)))
    print(f'scene {vo_n}: {end-start:.1f}s of footage -> {total:.1f}s (x{factor:.2f})')


# ---------- subtitles ----------
def narration():
    rows = {}
    for line in (HERE / 'script.md').read_text(encoding='utf-8').splitlines():
        m = re.match(r'\|\s*(\d+)\s*\|[^|]*\|[^|]*\|\s*(.+?)\s*\|\s*$', line)
        if m:
            rows[int(m.group(1))] = m.group(2)
    return rows


SMALL = {'a', 'an', 'the', 'and', 'or', 'but', 'per', 'to', 'of', 'for', 'with', 'in', 'on', 'at', 'by',
         'its', 'her', 'his', 'their', 'your', 'my', 'can', 'is', 'it', 'that', 'than'}


def caption_lines(text, limit=44):
    '''Short subtitle lines. Picks the breaks that cost least: sentence ends are free, then colons,
    then commas; a break between plain words, a very short line or an uneven length costs more.'''
    words = text.split()

    def brk(w):
        if w.endswith(('.', '?', '!')):
            return 0
        if w.endswith((':', ';')):
            return 1
        if w.endswith(','):
            return 2
        return 6

    best = [0.0] + [float('inf')] * len(words)
    prev = [0] * (len(words) + 1)
    for j in range(1, len(words) + 1):
        for i in range(j - 1, -1, -1):
            line = ' '.join(words[i:j])
            if len(line) > limit:
                break
            cost = best[i] + (len(line) - 32) ** 2 / 120 + (8 if len(line) < 14 else 0)
            cost += 10 * len(re.findall(r'[.?!] ', line))          # a sentence ending mid-line
            last, first = words[j - 1].lower().strip(',.:;'), words[i]
            if j < len(words) and last in SMALL:                     # a line ending on 'a', 'the', 'per'...
                cost += 7
            if len(first) <= 4 and first.endswith(':'):                # a line starting with 'it:'
                cost += 7
            cost += brk(words[j - 1]) if j < len(words) else 0
            if cost < best[j]:
                best[j], prev[j] = cost, i
    lines, j = [], len(words)
    while j:
        lines.append(' '.join(words[prev[j]:j]))
        j = prev[j]
    return [l.rstrip(',') for l in reversed(lines)]


def speech_pauses(vo):
    out = subprocess.run([FF, '-hide_banner', '-i', str(vo), '-af', 'silencedetect=noise=-38dB:d=0.15', '-f', 'null', '-'],
                         capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', out)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', out)]
    length = duration(vo)
    gaps = list(zip(starts, ends + [length] * (len(starts) - len(ends))))
    s0 = gaps[0][1] if gaps and gaps[0][0] < 0.05 else 0.0
    s1 = gaps[-1][0] if gaps and gaps[-1][1] > length - 0.05 else length
    mids = [(a + b) / 2 for a, b in gaps if a > s0 + 0.05 and b < s1 - 0.05]
    return s0, s1, mids


def timed_lines(vo, text):
    '''(start, end, line) in seconds from the start of the clip: spread by length, snapped to the pauses.'''
    lines = caption_lines(text)
    s0, s1, mids = speech_pauses(vo)
    total = sum(len(l) for l in lines)
    bounds, used, acc = [s0], set(), 0
    for l in lines[:-1]:
        acc += len(l)
        guess = s0 + (s1 - s0) * acc / total
        near = [m for m in mids if m not in used and abs(m - guess) < 0.8 and m > bounds[-1] + 0.6]
        t = min(near, key=lambda m: abs(m - guess)) if near else guess
        used.add(t)
        bounds.append(max(t, bounds[-1] + 0.6))
    bounds.append(s1 + 0.25)
    return [(bounds[i], bounds[i + 1], l) for i, l in enumerate(lines)], s0, s1


def ass_time(t):
    return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def srt_time(t):
    return f'{int(t // 3600):02d}:{int(t % 3600 // 60):02d}:{int(t % 60):02d},{int(round(t % 1 * 1000)) % 1000:03d}'


ASS_HEAD = '''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Segoe UI Semibold,38,&H002D5314,&H002D5314,&H00000000,&H00000000,0,0,0,0,100,100,0.3,0,1,0,0,2,120,120,22,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''


# ---------- build ----------
marks = json.loads((B / 'marks.json').read_text())
slide(1, 'slide_s1.png')
slide(2, 'slide_s2.png')
slide(3, 'slide_s3.png')
footage(4, B / 'app.webm', marks['scene4_start'], marks['scene4_end'], hold_start=1.5)
footage(5, B / 'chat.webm', marks['scene5_start'], marks['scene5_end'], hold_start=0.8)
footage(6, B / 'chat.webm', marks['scene6_start'], marks['scene6_end'])
footage(7, B / 'app.webm', marks['scene7_start'], marks['scene7_end'] - 0.3)
slide(8, 'slide_s7.png')
slide(9, 'slide_s8.png')
slide(10, 'slide_s9.png')

text = narration()
events, srt, starts, t = [], [], [], 0.0
deny_at = None
for out, vo_n, total, _ in segments:
    starts.append(t)
    lines, _, _ = timed_lines(B / 'vo' / f'scene{vo_n}.mp3', text[vo_n])
    for a, b, line in lines:
        a, b = t + LEAD + a, t + LEAD + b
        events.append(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{{\\fad(120,120)}}{line}')
        srt.append(f'{len(srt) + 1}\n{srt_time(a)} --> {srt_time(b)}\n{line}\n')
        if 'refused' in line and deny_at is None:            # the tone on "refused", read at its place in the line
            deny_at = a + (b - a) * (line.index('refused') + 4) / len(line)
    t += total
(B / 'captions.ass').write_text(ASS_HEAD + '\n'.join(events) + '\n', encoding='utf-8')
(HERE.parent / 'docs' / 'green-basket-presentation.srt').write_text('\n'.join(srt), encoding='utf-8')
TOTAL = t

# where the chat events land in the final timeline
chat_events = json.loads((B / 'sfx_times.json').read_text())


def chat_to_final(ct):
    for (out, vo_n, total, fm), st in zip(segments, starts):
        if fm and fm[0] == 'chat.webm' and fm[1] <= ct <= fm[2]:
            return st + fm[3] + (ct - fm[1]) * fm[4]
    raise ValueError(ct)


sfx = [('click', chat_to_final(s - 0.04)) for s in chat_events['send']]
sfx += [('chime', chat_to_final(chat_events['paid'])), ('alert', chat_to_final(chat_events['alert'])),
        ('deny', deny_at)]
print('sound effects at', [(n, round(x, 2)) for n, x in sfx])

(SEG / 'list.txt').write_text(''.join(f"file '{p.name}'\n" for p, *_ in segments))
joined = SEG / 'joined.mp4'
run(['-f', 'concat', '-safe', '0', '-i', str(SEG / 'list.txt'), '-c', 'copy', str(joined)])

LEVEL = {'click': 1.5, 'chime': 0.3, 'alert': 0.4, 'deny': 0.55}
inputs = ['-i', str(joined), '-i', str(B / 'audio' / 'music.mp3')]
parts = [f"[0:v]ass=captions.ass:fontsdir='C\\:/Windows/Fonts'[v]",
         '[0:a]asplit=2[vo][sc]',
         f'[1:a]volume=0.26,atrim=0:{TOTAL:.3f},afade=t=in:d=1.5,afade=t=out:st={TOTAL-4:.3f}:d=4[m]',
         '[m][sc]sidechaincompress=threshold=0.02:ratio=4:attack=60:release=800[md]']
mix = ['[vo]', '[md]']
for i, (name, at) in enumerate(sfx):
    inputs += ['-i', str(B / 'audio' / f'{name}.mp3')]
    ms = int(at * 1000)
    parts.append(f'[{i + 2}:a]volume={LEVEL[name]},adelay={ms}:all=1[s{i}]')
    mix.append(f'[s{i}]')
parts.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0:duration=first,alimiter=limit=0.95[a]")
out = HERE.parent / 'docs' / 'green-basket-presentation.mp4'
run([*inputs, '-filter_complex', ';'.join(parts), '-map', '[v]', '-map', '[a]', *ENC_V, *ENC_A,
     '-movflags', '+faststart', str(out)], cwd=B)
print(f'{out}  {duration(out):.1f}s, {len(events)} subtitle lines')
