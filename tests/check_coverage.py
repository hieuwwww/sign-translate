"""Exercise the running Compose stack against the pinned corpus, not the resolver."""

import json
from http.client import HTTPConnection
from pathlib import Path

from pose_format import Pose

from vsl import assets, catalog, lexicon, pose, video


def inventory(root):
    corpus = assets.sentences(root)
    sentences, labels = {}, {}
    clips = set()
    for ids, signer, sequence in assets.sequences():
        for label in sequence:
            clips.add((signer, label))
            key = catalog.key(label.replace('_', ' '))
            if key not in labels or signer == 'S010':
                labels[key] = dict(ids=[], kind='label', signer=signer, labels=[label])
        for idx in ids:
            if idx == 4202:
                continue
            key = catalog.key(corpus[idx - 1])
            expected = sentences.setdefault(key, dict(ids=[], kind='sentence', signer=signer, labels=sequence))
            assert (expected['signer'], expected['labels']) == (signer, sequence), key
            expected['ids'].append(idx)

    shared = sentences.keys() & labels.keys()
    assert (len(sentences), len(labels), len(shared)) == (158, 84, 3)
    assert shared == {'lạnh', 'làm ơn', 'có'} and len(clips) == 94
    return sentences, labels, shared, clips, corpus[4202 - 1]


def check(http, text, expected, playback=None):
    headers = {'Content-Type': 'application/json'}
    if playback:
        headers['X-VSL-Playback'] = playback
    http.request('POST', '/api/translate', json.dumps({'text': text}), headers)
    with http.getresponse() as response:
        payload = response.read()
        if expected is None:
            assert response.status == 409 and json.loads(payload)['code'] == 'blocked', response.status
            return
        assert response.status == 200, (response.status, payload[:300].decode(errors='replace'))
        assert response.headers.get_content_type() == 'application/pose'
        header = response.headers['X-VSL-Metadata']
        assert header and header.isascii()
        meta = json.loads(header)
        for name, value in dict(expected, region='Thái Nguyên', status='preview',
                                attribution=video.VISIGN_CREDIT).items():
            assert meta[name] == value, (name, meta[name], value)
        result = Pose.read(payload)
        pose.validate(result)
        assert len(result.body) == meta['frames'] > 1 and result.body.fps == meta['fps'] == 30
        if not playback or len(expected['labels']) > 1:
            assert result.header.dimensions.width == result.header.dimensions.height
            assert 'video_id' not in meta
            return
    signer, label = meta['signer'], meta['labels'][0]
    raw = Path('.vsl/lexicon/region_03') / signer / f'{label}.pose'
    assert raw.read_bytes() == payload and meta['coverage']['face'] == 0
    http.request('GET', f"/api/videos/{meta['video_id']}.mp4", headers={'Range': 'bytes=0-255'})
    with http.getresponse() as response:
        assert response.status == 206, response.status
        assert response.read() == (Path('.vsl') / assets.member(signer, label)).read_bytes()[:256]


def main():
    root = Path('.vsl')
    sentences, labels, shared, clips, blocked = inventory(root)
    missing = clips - lexicon.load(root).keys()
    for signer, label in sorted(missing):
        print('Thiếu hoặc lỗi:', signer, label)

    # A shared key must return the sentence, never the label fallback.
    failures = set()
    http = HTTPConnection('127.0.0.1', 8080, timeout=15)
    try:
        http.request('GET', '/api/health')
        with http.getresponse() as response:
            health = json.loads(response.read())
            print('API:', health)
        for text, expected in (labels | sentences | {blocked: None}).items():
            try:
                check(http, text, expected)
                check(http, text, expected, 'paired')
                check(http, text, expected, 'compose')
            except Exception as exc:
                http.close()
                failures.add(text)
                print(f'{text!r}: {type(exc).__name__}: {exc}')
    finally:
        http.close()

    print(f'Pose: {len(clips - missing)}/94, nhãn có pose ưu tiên: '
          f'{sum((v["signer"], v["labels"][0]) not in missing for v in labels.values())}/84')
    print(f'HTTP B2, paired và compose: {len(sentences.keys() - failures)}/158 câu, '
          f'{len(labels.keys() - shared - failures)}/81 nhãn riêng, '
           f'{len(shared - failures)}/3 trùng ưu tiên câu, dòng 4202: {"lỗi" if blocked in failures else "409 blocked"}')
    passed = [v for k, v in (labels | sentences).items() if k not in failures]
    print(f"Cặp video–pose: {sum(len(v['labels']) == 1 for v in passed)}/94; "
          f"câu nhiều clip: {sum(len(v['labels']) > 1 for v in passed)}/145")
    ready = health == {'status': 'ready', 'usable': 94, 'total': 94}
    return int(bool(missing or failures or not ready))


if __name__ == '__main__':
    raise SystemExit(main())
