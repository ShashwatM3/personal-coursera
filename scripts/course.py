#!/usr/bin/env python3
"""Create course scaffolds, validate manifests, and import generated media."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import library


def import_media(slug, item_id, source, timed=None, minutes=None):
    course = library.get_course(slug)
    item = next((i for p in course.data['parts'] for m in p['modules'] for i in m['items'] if i['id'] == item_id), None)
    if not item or item['type'] not in ('video', 'audio'):
        raise ValueError('Choose a planned audio or video item ID.')
    source = Path(source).resolve()
    if not source.is_file() or source.stat().st_size == 0:
        raise ValueError('The media file is missing or empty.')
    target = library.safe_file(course.C, item['file'])
    if source.suffix.lower() != target.suffix.lower():
        raise ValueError('The source and planned media extensions must match.')
    if target.exists():
        raise ValueError('Media already exists; it was preserved.')
    if minutes is None:
        if not shutil.which('ffprobe'):
            raise ValueError('Install ffmpeg for ffprobe, or provide measured --minutes.')
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'json', str(source)], capture_output=True, text=True, check=True, timeout=30)
        minutes = float(json.loads(r.stdout)['format']['duration']) / 60
    if type(minutes) not in (int, float) or not math.isfinite(minutes) or minutes <= 0:
        raise ValueError('Media duration must be positive and finite.')
    item['mins'] = max(1, round(minutes))
    if timed:
        data = library.transcript(Path(timed))
        relative = 'transcripts/' + item_id + '.json'
        ts_target = library.safe_file(course.C, relative)
        if ts_target.exists():
            raise ValueError('A transcript already exists; it was preserved.')
        item['transcript_file'] = relative
        library.atomic_json(ts_target, data)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + '.part')
    shutil.copyfile(source, temp)
    temp.replace(target)
    course.validate()
    library.atomic_json(course.C / 'course.json', course.data)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    new = sub.add_parser('new'); new.add_argument('slug'); new.add_argument('--title', required=True); new.add_argument('--modules', type=int, default=1)
    val = sub.add_parser('validate'); val.add_argument('slug')
    imp = sub.add_parser('import-media'); imp.add_argument('slug'); imp.add_argument('item'); imp.add_argument('source'); imp.add_argument('--transcript'); imp.add_argument('--minutes', type=float)
    args = parser.parse_args()
    try:
        if args.action == 'new':
            if not library.SLUG.fullmatch(args.slug) or not 1 <= args.modules <= 100:
                raise ValueError('Use a safe course slug and 1–100 modules.')
            folder = ROOT / 'courses' / args.slug
            folder.mkdir(exist_ok=False)
            (folder / 'lessons').mkdir(); (folder / 'media').mkdir(); (folder / 'transcripts').mkdir()
            modules = []
            for n in range(1, args.modules + 1):
                mid = f'M{n}'
                (folder / 'lessons' / (mid + '.md')).write_text('# Lesson in preparation\n\nThis written lesson is being prepared from your approved sources.\n')
                modules.append({'id': mid, 'title': f'Module {n}', 'goals': '', 'items': [{'id': mid+'-reading', 'type': 'reading', 'title': 'Written lesson in preparation', 'file': 'lessons/'+mid+'.md', 'mins': 1}]})
            library.atomic_json(folder / 'course.json', {'title': args.title, 'description': 'Course in preparation', 'perspective': 'End-to-end teaching', 'language': 'en', 'parts': [{'title': 'Course material', 'modules': modules}]})
            print(folder)
        elif args.action == 'validate':
            course = library.get_course(args.slug)
            print(json.dumps({'valid': True, 'slug': args.slug, 'modules': sum(len(p['modules']) for p in course.data['parts']), 'missing_media': [i['id'] for p in course.course()['parts'] for m in p['modules'] for i in m['pending']]}))
        else:
            print(import_media(args.slug, args.item, args.source, args.transcript, args.minutes))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as e:
        sys.exit(str(e))


if __name__ == '__main__':
    main()
