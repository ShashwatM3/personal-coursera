"""WebVTT captions anchored to measured speech segments or word timestamps."""
import html
import json
import math
import re
import textwrap


def caption_cues(segments):
    cues = []
    for segment in segments:
        start, end = float(segment['start']), float(segment['end'])
        if not math.isfinite(start) or not math.isfinite(end) or start < 0 or end <= start:
            continue
        words = segment.get('words')
        if words:
            tokens = [(float(w['start']), float(w['end']), w['word']) for w in words if w['word'].strip()]
        else:
            # shortcut: legacy caches have phrase times; re-transcribe with word timestamps for finer alignment.
            text = segment['text'].split()
            total = sum(len(w) for w in text)
            offset = 0
            tokens = []
            for word in text:
                a = start + (end-start)*offset/total
                offset += len(word)
                tokens.append((a, start+(end-start)*offset/total, ' ' + word))
        chunk = []
        for a, b, word in tokens:
            if not math.isfinite(a) or not math.isfinite(b) or b <= a or a < 0:
                continue
            if chunk and (len(textwrap.wrap(''.join([w[2] for w in chunk] + [word]).strip(), width=42, break_long_words=False, break_on_hyphens=False)) > 2 or b-chunk[0][0] > 6 or a-chunk[-1][1] > .7):
                cues.append((chunk[0][0], chunk[-1][1], ''.join(w[2] for w in chunk).strip()))
                chunk = []
            chunk.append((a, b, word))
            if re.search(r'[.!?]["\u201d\u2019\x27]?$', word):
                cues.append((chunk[0][0], chunk[-1][1], ''.join(w[2] for w in chunk).strip()))
                chunk = []
        if chunk:
            cues.append((chunk[0][0], chunk[-1][1], ''.join(w[2] for w in chunk).strip()))
    cues.sort(key=lambda c: c[0])
    result = []
    for k, (a, b, text) in enumerate(cues):
        if k+1 < len(cues):
            b = min(b, cues[k+1][0])
        if round(b*1000) <= round(a*1000):
            continue
        result.append((a, b, text))
    return result


def vtt_timestamp(seconds):
    ms = round(seconds*1000)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'


def webvtt(segments):
    lines = ['WEBVTT', '']
    for k, (start, end, text) in enumerate(caption_cues(segments), 1):
        lines.extend([str(k), f'{vtt_timestamp(start)} --> {vtt_timestamp(end)} line:78% position:50% align:center size:75%',
                      html.escape('\n'.join(textwrap.wrap(text, width=42, break_long_words=False, break_on_hyphens=False)), quote=False), ''])
    return '\n'.join(lines) + '\n'
