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
    hits = [w['id'] for w, vector in zip(words, values) if sentence.match_sequence(vector, bank)]
    print('Single word vectors accepted by the sequence decoder:', hits)
    assert not hits
    # Replay each distinct path from its own isolated poses. This checks the
    # decoder, not generalisation to a continuous recording or a new signer.
    parts = {f'{signer}:{label}': motion.observations(pose.decode(clip.binary.read_bytes()))[0]
             for (signer, label), clip in singles.items()}
    split_words = []
    for name, frames in parts.items():
        for step in (1, 2, 3):
            try:
                options = sentence.decode(frames[::step], np.arange(len(frames[::step])) * step / 30, bank)
            except ValueError:  # too few tracked hands at this rate
                continue
            if options:
                split_words.append((name, step, options[0]['text']))
    print('Isolated ViSign clips split into sentences:', split_words)
    assert not split_words
    rejected, wrong = [], []
    checked_alternatives = False
    for readings in bank.paths.values():
        refs = next(iter(readings.values()))['references']
        frames = np.concatenate([parts[name] for name in refs])[::2]
        options = sentence.decode(frames, np.arange(len(frames)) / 15, bank)
        if not options:
            rejected.append(refs)
        elif options != list(readings.values()):
            wrong.append((refs, options))
        if refs == ['S010:TÔI', 'S010:BIẾT', 'S010:KHÔNG']:
            print('ViSign #281 (concatenated):', options)
            assert {o['text'] for o in options} == {'Tôi không biết.', 'Tôi không biết à?'}
            checked_alternatives = True
    print(len(bank.paths) - len(rejected) - len(wrong), 'matched;', len(rejected), 'rejected:', rejected)
    print('Incorrect:', wrong)
    assert checked_alternatives and not wrong and len(rejected) < len(bank.paths)


if __name__ == '__main__':
    main()
