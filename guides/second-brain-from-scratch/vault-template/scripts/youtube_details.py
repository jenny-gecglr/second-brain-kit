#!/usr/bin/env python3
"""youtube_details.py: upload dates, description links and chapter titles, without a model.

Run scripts/youtube_list.py first; this script reads the videos.json it wrote in <out_dir>.

  python -I -X utf8 scripts/youtube_details.py pick <out_dir>
      Proposes which videos to take and writes chosen_videos.txt:
      80 videos or fewer: all of them. More than 80: the 80 most viewed of the last 6 months plus
      the 50 most viewed of all time, without duplicates. You may delete lines you do not want.
  python -I -X utf8 scripts/youtube_details.py links <out_dir>
      Reads the description of every video in chosen_videos.txt and writes
      video_links.txt (the links, under the title of their video) and
      video_chapters.txt (the chapter lines, for example "2:14 Setup").

What was fetched is kept in video_details.json, so a run that stopped goes on where it was.
A video that is private, for members only or removed is remembered and skipped. After 3 other
failures in a row the script stops, because YouTube is then usually refusing requests: wait and
run the same command again.
Requires: pip install yt-dlp
"""
import datetime, json, os, re, subprocess, sys

ALL_UP_TO, RECENT, EVER, MONTHS_IN_DAYS = 80, 80, 50, 183


REFUSED = re.compile(r'try again later|\b429\b|not a bot|timed out|getaddrinfo|failed to resolve', re.I)
GONE = re.compile(r'private video|members[- ]only|join this channel|video unavailable|has been removed|no longer available'
                  r'|account .{0,40}terminated|available in your country|video is not available|confirm your age|requires payment', re.I)
NOT_YET = re.compile(r'premieres? in|premiere will|live event will begin|will begin in', re.I)


class Stopped(Exception):
    pass


def urls_in(text):
    found = []
    for u in re.findall(r'https?://[^\s<>\[\]"]+', text):
        while u[-1] in ".,;:!?'*" or (u[-1] == ')' and u.count(')') > u.count('(')):
            u = u[:-1]
        if re.match(r'https?://\w', u):
            found.append(u)
    return list(dict.fromkeys(found))


class Details:
    """Fetches one video at a time and remembers it in video_details.json."""

    def __init__(self, out_dir):
        self.path = os.path.join(out_dir, 'video_details.json')
        self.failed, self.in_a_row, self.data = [], 0, {}
        if os.path.exists(self.path):
            with open(self.path, encoding='utf-8') as fh:
                self.data = json.load(fh)

    def get(self, vid):
        if vid in self.data:
            if 'unavailable' in self.data[vid]:
                self.failed.append(vid)
                return None
            return self.data[vid]
        cmd = [sys.executable, '-m', 'yt_dlp', '--skip-download', '--no-warnings', '--dump-single-json',
               '--', 'https://www.youtube.com/watch?v=' + vid]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            if res.returncode:
                raise ValueError((res.stderr or '').strip())
            v = json.loads(res.stdout)
        except ValueError as e:
            why = str(e)
            if 'No module named' in why:
                raise Stopped('yt-dlp is not installed. Run: pip install yt-dlp')
            print('cannot read', vid + ':', why[:200])
            self.failed.append(vid)
            if not REFUSED.search(why) and GONE.search(why):
                self.data[vid] = {'unavailable': why[:200]}
                self.save()
            elif REFUSED.search(why) or not NOT_YET.search(why):
                self.in_a_row += 1
                if self.in_a_row >= 3:
                    raise Stopped('Stopped after 3 failures in a row. Wait, then run the same command again; '
                                  'finished videos are not repeated.')
            return None
        self.in_a_row = 0
        self.data[vid] = {'title': v.get('title'), 'upload_date': v.get('upload_date'),
                          'description': v.get('description') or ''}
        self.save()
        print('read', vid, v.get('upload_date'))
        return self.data[vid]

    def save(self):
        with open(self.path + '.part', 'w', encoding='utf-8') as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1)
        os.replace(self.path + '.part', self.path)


def write(out_dir, name, lines):
    with open(os.path.join(out_dir, name), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('\n'.join(lines) + '\n')


def most_viewed(videos, n):
    return sorted(videos, key=lambda v: -(v.get('views') or 0))[:n]


def pick(out_dir, details):
    with open(os.path.join(out_dir, 'videos.json'), encoding='utf-8') as fh:
        videos = json.load(fh)
    if len(videos) <= ALL_UP_TO:
        chosen, why = videos, 'all videos'
    else:
        # a channel lists its newest video first, so the first old one ends the search
        limit = (datetime.date.today() - datetime.timedelta(days=MONTHS_IN_DAYS)).strftime('%Y%m%d')
        recent = []
        for v in videos:
            d = details.get(v['id'])
            if d and d['upload_date']:
                if d['upload_date'] < limit:
                    break
                recent.append(v)
        first = most_viewed(recent, RECENT)
        ids = {v['id'] for v in first}
        open_to_all = [v for v in videos if 'unavailable' not in details.data.get(v['id'], {})]
        ever = [v for v in most_viewed(open_to_all, EVER) if v['id'] not in ids]
        chosen = first + ever
        why = '%d of the last 6 months, %d more of all time' % (len(first), len(ever))
    lines = ['# video id | views | title. Delete the lines you do not want, then run: links']
    lines += ['%s | %s | %s' % (v['id'], v.get('views') or '?', ' '.join(str(v.get('title') or '?').split())) for v in chosen]
    write(out_dir, 'chosen_videos.txt', lines)
    print('chosen_videos.txt:', len(chosen), 'videos (' + why + ')')


def links(out_dir, details):
    with open(os.path.join(out_dir, 'chosen_videos.txt'), encoding='utf-8-sig') as fh:
        ids = [x.split('|')[0].strip() for x in fh if x.strip() and not x.startswith('#')]
    found, chapters, n_links, n_chapters = [], [], 0, 0
    try:
        for vid in ids:
            d = details.get(vid)
            if not d:
                continue
            head = '## ' + ' '.join(str(d['title']).split()) + ' (' + vid + ')'
            urls = urls_in(d['description'])
            marks = [ln.strip() for ln in d['description'].splitlines() if re.match(r'\W{0,4}\d{1,2}:\d{2}(:\d{2})?\b', ln)]
            found += [head] + (urls or ['(no links)']) + ['']
            chapters += [head] + (marks or ['(no chapters)']) + ['']
            n_links += len(urls)
            n_chapters += len(marks)
    finally:  # also after a stop: what was read so far is written
        write(out_dir, 'video_links.txt', found)
        write(out_dir, 'video_chapters.txt', chapters)
        print('video_links.txt:', n_links, 'links | video_chapters.txt:', n_chapters, 'chapter lines')


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ('pick', 'links'):
        print(__doc__)
        return 2
    job, out_dir = sys.argv[1:]
    need = 'videos.json' if job == 'pick' else 'chosen_videos.txt'
    if not os.path.exists(os.path.join(out_dir, need)):
        print(need, 'not found in', out_dir + '. Run', 'youtube_list.py' if job == 'pick' else '"pick"', 'first.')
        return 1
    details = Details(out_dir)
    try:
        (pick if job == 'pick' else links)(out_dir, details)
    except Stopped as e:
        print(e)
        return 1
    if details.failed:
        print('Not read:', ', '.join(details.failed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
