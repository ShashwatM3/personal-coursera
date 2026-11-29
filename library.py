"""Course manifests are the only source of catalog, lesson and download metadata."""
import copy
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SLUG = re.compile(r'[a-z0-9][a-z0-9_-]{0,79}\Z')
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,99}\Z')
LABELS = {'video': 'Video', 'audio': 'Audio', 'reading': 'Reading', 'quiz': 'Practice Assignment'}


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temp.replace(path)


def safe_file(folder, relative):
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError('Files must use relative paths inside the course folder.')
    path = (folder / relative).resolve()
    if not path.is_relative_to(folder.resolve()) or path == folder.resolve():
        raise ValueError('A file escapes its course folder.')
    return path


def transcript(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    segments = data.get('segments') if isinstance(data, dict) else None
    if not isinstance(segments, list) or not segments:
        raise ValueError('A timed transcript needs speech segments.')
    for s in segments:
        if not isinstance(s, dict) or not isinstance(s.get('text'), str):
            raise ValueError('A transcript segment needs text.')
        a, b = s.get('start'), s.get('end')
        if any(type(t) not in (int, float) or not math.isfinite(t) for t in (a, b)) or a < 0 or b <= a:
            raise ValueError('Transcript times must be finite, nonnegative and increasing.')
    return data


class Course:
    def __init__(self, folder):
        self.C = folder
        self.slug = folder.name
        if not SLUG.fullmatch(self.slug):
            raise ValueError('Invalid course slug.')
        self.data = json.loads((folder / 'course.json').read_text(encoding='utf-8'))
        self.validate()

    def validate(self):
        d = self.data
        if not isinstance(d, dict) or not isinstance(d.get('title'), str) or not d['title'].strip():
            raise ValueError('A course needs a title.')
        if not isinstance(d.get('parts'), list) or not d['parts']:
            raise ValueError('A course needs at least one part.')
        modules, items = set(), set()
        for part in d['parts']:
            if not isinstance(part, dict) or not isinstance(part.get('title'), str) or not isinstance(part.get('modules'), list) or not part['modules']:
                raise ValueError('Each part needs a title and modules.')
            for m in part['modules']:
                self.check_id(m, modules)
                if not isinstance(m.get('title'), str) or not isinstance(m.get('items'), list):
                    raise ValueError('Each module needs a title and items.')
                for it in m['items']:
                    self.check_id(it, items)
                    kind = it.get('type')
                    if kind not in LABELS or not isinstance(it.get('title'), str):
                        raise ValueError('Each item needs a title and a supported type.')
                    mins = it.get('mins', 1)
                    if type(mins) not in (int, float) or not math.isfinite(mins) or mins <= 0:
                        raise ValueError('Item minutes must be positive.')
                    if kind != 'quiz':
                        path = safe_file(self.C, it.get('file'))
                        if kind in ('video', 'audio') and (not it['file'].startswith('media/') or path.suffix.lower() not in ('.mp4', '.webm', '.m4a', '.mp3', '.wav', '.ogg')):
                            raise ValueError('Media must be in media/ with a supported extension.')
                        if kind == 'reading' and path.suffix.lower() not in ('.md', '.txt'):
                            raise ValueError('Readings must be Markdown or text.')
                        if kind == 'reading' and not path.is_file():
                            raise ValueError('A reading file is missing.')
                    else:
                        questions = it.get('quiz')
                        if not isinstance(questions, list) or not questions or any(not isinstance(q, dict) or any(not isinstance(q.get(k), str) or not q[k].strip() for k in ('q', 'a')) for q in questions):
                            raise ValueError('A quiz needs questions and model answers.')
                    if it.get('transcript_file'):
                        transcript(safe_file(self.C, it['transcript_file']))
        return self

    @staticmethod
    def check_id(value, seen):
        if not isinstance(value, dict) or not isinstance(value.get('id'), str) or not ID.fullmatch(value['id']) or value['id'] in seen:
            raise ValueError('Module and item IDs must be unique letters, numbers, underscores or hyphens.')
        seen.add(value['id'])

    def course(self):
        d = copy.deepcopy(self.data)
        number = 0
        from urllib.parse import quote
        for n, p in enumerate(d['parts'], 1):
            p['num'] = f'Part {n}'
            for m in p['modules']:
                number += 1
                m.update(num=number, heading=m.get('heading', m['title']), goals=m.get('goals', ''), pending=[])
                ready = []
                for it in m['items']:
                    it['label'] = LABELS[it['type']]
                    it.setdefault('mins', 1)
                    if it['type'] in ('video', 'audio'):
                        path = safe_file(self.C, it['file'])
                        if not path.is_file():
                            m['pending'].append(dict(it, state=it.get('state', 'planned')))
                            continue
                        it['src'] = '/media/' + quote(it['file'][6:], safe='/')
                        it['downloads'] = [{'name': path.name, 'href': it['src']}]
                        it['source'] = it.get('source', 'NotebookLM ' + ('explainer video' if it['type'] == 'video' else 'audio deep dive'))
                        if it.get('transcript_file'):
                            ts = transcript(safe_file(self.C, it['transcript_file']))
                            it['transcript'] = [s['text'] for s in ts['segments']]
                            it['transcript_times'] = [s['start'] for s in ts['segments']]
                            it['transcript_ends'] = [s['end'] for s in ts['segments']]
                            it['downloads'].append({'name': 'Timed transcript (.json)', 'href': '/files/' + quote(it['transcript_file'])})
                        else:
                            it['transcript'] = []
                    elif it['type'] == 'reading':
                        it['md'] = safe_file(self.C, it['file']).read_text(encoding='utf-8')
                        it['downloads'] = [{'name': 'Lesson text (.md)', 'href': '/files/' + quote(it['file'])}]
                    ready.append(it)
                m['items'] = ready
        d.update(overview=None, status={'lastRun': d.get('updated', '')})
        return d

    def files(self):
        allowed = {}
        for p in self.data['parts']:
            for m in p['modules']:
                for i in m['items']:
                    for k in ('file', 'transcript_file'):
                        if i.get(k):
                            allowed[i[k]] = safe_file(self.C, i[k])
        return allowed


def get_course(slug, root=ROOT):
    if not isinstance(slug, str) or not SLUG.fullmatch(slug):
        raise ValueError('Invalid course slug.')
    folder = root / 'courses' / slug
    if folder.is_symlink():
        raise ValueError('Course folders must not be symlinks.')
    return Course(folder)


def catalog(root=ROOT):
    result = []
    for path in sorted((root / 'courses').glob('*/course.json')):
        c = get_course(path.parent.name, root)
        result.append({'slug': c.slug, 'title': c.data['title'], 'description': c.data.get('description', ''), 'provider': c.data.get('provider', 'Your learning library'), 'modules': sum(len(p['modules']) for p in c.data['parts'])})
    return result
