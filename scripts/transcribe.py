#!/usr/bin/env python3
"""Write an actual speech transcript. Requires the optional openai-whisper package."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from library import atomic_json, transcript


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('media'); p.add_argument('output'); p.add_argument('--model', default='base'); p.add_argument('--language', default='en')
    args = p.parse_args()
    output = Path(args.output)
    if output.exists():
        sys.exit('The transcript already exists and was preserved.')
    import whisper
    result = whisper.load_model(args.model).transcribe(args.media, language=args.language, word_timestamps=True, fp16=False)
    result['source'] = 'Whisper measured speech timestamps'
    result['segments'] = [s for s in result['segments'] if s['end'] > s['start']]
    atomic_json(output, result)
    transcript(output)
    print(output)


if __name__ == '__main__':
    main()
