"""Reproducible local check against the optional, verified QIPEDC and ViSign stores."""

from pathlib import Path

import numpy as np

from vsl import api, assets, catalog, lexicon, motion, pose, qipedc, sentence


def main():
    root = Path('.vsl')
    rows = catalog.isolated(root, assets.sentences(root), None)
    entries = qipedc.load(root)
    media = api.dictionary_clips(root, entries)
    singles = api.visign_clips(root, lexicon.load(root))
    words, values = motion.load(root, singles, media, entries)
    bank = sentence.build(rows, words, values, entries, media)
    assert 'D0140' not in {code for _, refs, *_ in bank.roles for code in refs}
    assert 'D0140' not in {w['id'] for w in words}
    print(len(words), 'word samples;', len(bank.paths), 'paths;', len({x[0] for x in bank.roles}), 'role pairs')
    for code, expected in [('D0140', 'Bạn ấy yêu tôi.'), ('D0142', 'Bạn ấy yêu bạn.'),
                           ('D0138', 'Bạn yêu tôi.'), ('W02110', None), ('D0151B', None)]:
        clip = media[code]
        frames, times = motion.observations(pose.decode(lexicon.checked_bytes(clip.binary, clip.pose_digest)))
        for step in (1, 2, 3):
            options = sentence.decode(frames[::step], times[::step], bank)
            print(code, step, options)
            assert [o['text'] for o in options] == ([expected] if expected else [])
    hits = [w['id'] for w, vector in zip(words, values) if sentence.recognize(vector, bank.roles)]
    print('Single words accepted by the directional decoder:', hits)
    assert not hits
    # End-to-end sequence control using separate recordings, not continuous VSL.
    row = next(r for r in rows if r.id == 281)
    parts = [motion.observations(pose.decode(singles[row.signer, label].binary.read_bytes()))[0] for label in row.labels]
    frames = np.concatenate(parts)[::2]
    options = sentence.decode(frames, np.arange(len(frames)) / 15, bank)
    print('ViSign #281 (concatenated):', options)
    assert any(o['text'] == 'Tôi không biết.' for o in options)


if __name__ == '__main__':
    main()
