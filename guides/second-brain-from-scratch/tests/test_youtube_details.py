#!/usr/bin/env python3
"""Self-test for vault-template/scripts/youtube_details.py, with an invented yt_dlp. No network."""
import datetime, json, os, pathlib, subprocess, sys, tempfile

TOOL = pathlib.Path(__file__).resolve().parent.parent / 'vault-template' / 'scripts' / 'youtube_details.py'
FAKE = '''import json, os, sys
vid = sys.argv[-1].split('v=')[1]
open(os.environ['FAKE_LOG'], 'a').write(vid + '\\n')
d = json.load(open(os.environ['FAKE_DATA'], encoding='utf-8')).get(vid)
if not isinstance(d, dict):
    sys.exit('ERROR: ' + (d or 'HTTP Error 403: Forbidden'))
print(json.dumps(d))
'''
fails = []


def check(name, ok):
    print(('ok    ' if ok else 'FAIL  ') + name)
    if not ok:
        fails.append(name)


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    (tmp / 'yt_dlp.py').write_text(FAKE, encoding='utf-8')
    out, log = tmp / 'channel', tmp / 'calls.txt'
    out.mkdir()
    env = dict(os.environ, PYTHONPATH=str(tmp), FAKE_LOG=str(log), FAKE_DATA=str(tmp / 'data.json'))

    def run(job):
        log.write_text('')
        r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(TOOL), job, str(out)], capture_output=True, encoding='utf-8', env=env)
        return r.returncode, r.stdout, log.read_text().split()

    def setup(n, **changes):
        """Video 0 is the newest; one video every 2 days; the older, the more views."""
        for f in out.iterdir():
            f.unlink()
        today, data, videos = datetime.date.today(), {}, []
        for i in range(n):
            vid = 'v%03d' % i
            videos.append({'id': vid, 'title': 'Video %d' % i, 'views': 1000 + i, 'duration': 60})
            data[vid] = {'title': 'Video %d' % i, 'upload_date': (today - datetime.timedelta(days=2 * i)).strftime('%Y%m%d'), 'description': ''}
        data.update(changes)
        (out / 'videos.json').write_text(json.dumps(videos), encoding='utf-8')
        (tmp / 'data.json').write_text(json.dumps(data), encoding='utf-8')

    def chosen():
        return [x.split(' |')[0] for x in (out / 'chosen_videos.txt').read_text(encoding='utf-8').splitlines() if not x.startswith('#')]

    check('without videos.json: a clear message', run('pick')[0] == 1)
    setup(80)
    code, text, calls = run('pick')
    check('80 videos: all taken, nothing fetched', code == 0 and len(chosen()) == 80 and not calls)
    setup(200)
    code, text, calls = run('pick')
    ids = chosen()
    check('200 videos: 80 recent and 50 of all time, no duplicates', code == 0 and len(ids) == len(set(ids)) == 130)
    check('the recent ones are the most viewed of 6 months', set(ids[:80]) == {'v%03d' % i for i in range(12, 92)})
    check('it stops at the first video older than 6 months', len(calls) == 93)
    check('a second run fetches nothing again', run('pick')[2] == ['v092'] or not run('pick')[2])

    about = 'Docs: https://example.com/a, and (https://example.com/b). See https://example.com/Bread_(food). Write https://...\nAgain https://example.com/a\n0:00 Intro\n- 2:14 Setup\nAt 5 we stop'
    setup(3, v001={'title': 'Two  words', 'upload_date': '20260101', 'description': about}, v002=None)
    run('pick')
    code, text, calls = run('links')
    links = (out / 'video_links.txt').read_text(encoding='utf-8')
    marks = (out / 'video_chapters.txt').read_text(encoding='utf-8')
    check('links once each, without the punctuation', '## Two words (v001)\nhttps://example.com/a\nhttps://example.com/b\nhttps://example.com/Bread_(food)\n\n' in links)
    check('chapter lines', '## Two words (v001)\n0:00 Intro\n- 2:14 Setup\n\n' in marks)
    check('a video that cannot be read is named', code == 0 and 'Not read: v002' in text)
    (out / 'chosen_videos.txt').write_text('# note\nv001 | 5 | x\n', encoding='utf-8-sig')
    run('links')
    check('only the videos left in chosen_videos.txt', 'v000' not in (out / 'video_links.txt').read_text(encoding='utf-8'))
    setup(6, v001=None, v002=None, v003=None)
    run('pick')
    code, text, calls = run('links')
    check('3 failures in a row: stop and say so', code == 1 and 'Stopped after 3' in text and len(calls) == 4)
    check('what was read before the stop is kept', '(v000)' in (out / 'video_links.txt').read_text(encoding='utf-8'))

    # yt-dlp adds this hint to every message that says "sign in"
    hint = ('. Use --cookies-from-browser or --cookies for the authentication. See https://github.com/yt-dlp/yt-dlp/wiki/FAQ '
            'for how to manually pass cookies. Also see https://github.com/yt-dlp/yt-dlp/wiki/Extractors '
            'for tips on effectively exporting YouTube cookies')
    gone = 'Join this channel to get access to members-only content'
    private = 'Private video. Sign in if you have been granted access to this video' + hint
    setup(93, v000=gone, v001=private, v002=private, v003=private, v004='Premieres in 2 days',
          v005='Sign in to confirm your age. This video may be inappropriate for some users' + hint)
    code, text, calls = run('pick')
    check('videos that are never readable do not stop the run', code == 0 and 'v000' in text and 'v000' not in chosen())
    check('they are remembered, a premiere is asked again', [c for c in run('pick')[2] if c < 'v010'] == ['v004'])
    setup(93, **{'v%03d' % i: 'Video unavailable. This content is not available, try again later' for i in range(9)})
    check('refused requests still stop the run and are not remembered', run('pick')[0] == 1 and run('pick')[2][:1] == ['v000'])
    setup(93, **{'v%03d' % i: "Sign in to confirm you're not a bot" + hint for i in range(9)})
    check('the same for the question whether you are a bot', run('pick')[0] == 1)
    (tmp / 'yt_dlp.py').write_text("import sys; sys.exit('No module named yt_dlp')", encoding='utf-8')
    code, text, calls = run('pick')
    check('without yt-dlp: says how to install it', code == 1 and 'pip install yt-dlp' in text)

print('PASSED' if not fails else 'FAILED: ' + ', '.join(fails))
sys.exit(1 if fails else 0)
