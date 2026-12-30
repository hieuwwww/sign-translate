"""Run from the project root: python3 -m vsl --help."""

import argparse
import csv
import http.client
import json
import os
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from . import assets, catalog, news, qipedc, video


def arguments():
    cli = argparse.ArgumentParser(prog='python3 -m vsl', description='Xem thử ký hiệu Thái Nguyên')
    commands = cli.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare', help='Tải phần còn thiếu và kiểm tra kho mẫu')
    dictionary = commands.add_parser('prepare-qipedc', help='Chuẩn bị danh mục QIPEDC, không tải video')
    dictionary.add_argument('--source', type=Path, help='Đọc JSON gốc trên máy thay vì tải danh mục')
    media = commands.add_parser('prepare-qipedc-poses', help='Nhập cặp QIPEDC được phép sử dụng nội bộ')
    media.add_argument('--rights-ref', required=True, help='Căn cứ quyền tải và trích pose')
    media.add_argument('--code', action='append', default=[], help='Chỉ nhập mã này (có thể lặp)')
    media.add_argument('--refresh', action='store_true', help='Tải và trích lại kể cả cặp còn đúng')
    media.add_argument('--jobs', type=int, default=1, choices=range(1, 5))
    prepare_poses = commands.add_parser('prepare-poses', help='Trích và kiểm tra từ điển pose cục bộ')
    motion = commands.add_parser('prepare-motion', help='Tạo bản nháp SignWriting và chỉ mục nhận dạng từ, câu')
    grammar = commands.add_parser('prepare-grammar', help='Tải VnCoreNLP và trích các cặp cấu trúc Việt–VSL')
    gloss = commands.add_parser('gloss', help='Thử trật tự ký hiệu theo ngữ pháp, không cần video')
    pairs = commands.add_parser('prepare-pairs', help='Nhập bảng MP4 và trích pose toàn đoạn')
    pairs.add_argument('--source', required=True, type=Path, help='Bảng CSV đầy đủ các bản quay')
    review = commands.add_parser('review', help='Xuất hàng đợi duyệt và ưu tiên xin mẫu')
    lookup = commands.add_parser('lookup', help='Tra nguyên câu tiếng Việt')
    pose = commands.add_parser('pose', help='Xuất khung xương từ các clip ký hiệu rời')
    for command in (prepare, dictionary, media, prepare_poses, motion, grammar, gloss, pairs, review, lookup, pose):
        command.add_argument('--data', type=Path, default=Path('.vsl'), help='Thư mục bộ đệm')
    for command in (review, lookup):
        command.add_argument('--news', type=Path, help='Bảng CSV chứa mẫu ký liền cục bộ')
    for command in (lookup, pose, gloss):
        command.add_argument('text', help='Câu giữ nguyên dấu tiếng Việt và dấu hỏi')
    pose.add_argument('--output', type=Path, required=True, help='Tệp .pose mới kèm JSON truy nguyên')
    lookup.add_argument('--output', type=Path, help='Xuất MP4 kèm JSON truy nguyên')
    review.add_argument('--output', type=Path, help='Ghi báo cáo vào tệp JSON mới')
    return cli.parse_args()


def emit(data: dict) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


def _candidates(root: Path, table: Path | None, text: str | None) -> list[catalog.Candidate]:
    segments = news.read_news(table, text) if table else []
    # A match (or several competing matches) needs no isolated-sign fallback.
    if text is not None and any(not row.issues for row in segments):
        return segments
    if table and (not (root / 'Vie10k.txt').exists() or not (root / 'ViSign-v1.dir').exists()):
        return segments
    return catalog.isolated(root, assets.sentences(root), assets.inventory(root)) + segments


def run(args) -> int:
    root = args.data
    if args.command == 'prepare-grammar':
        from . import vncorenlp
        emit(vncorenlp.prepare(root))
        return 0

    if args.command == 'gloss':
        from . import grammar, vncorenlp
        analyze = vncorenlp.load(root)
        if not analyze:
            raise ValueError('Chưa bật được VnCoreNLP. Hãy chạy prepare-grammar và kiểm tra môi trường Java.')
        result = grammar.convert(args.text, analyze)
        emit(dict(rule=result.rule, gloss=result.gloss, status='preview'))
        return 0

    if args.command == 'prepare-motion':
        from . import motion
        report = motion.prepare(root)
        emit(report)
        return 0 if report['usable'] else 2

    if args.command == 'prepare-qipedc':
        emit(qipedc.prepare(root, args.source))
        return 0

    if args.command == 'prepare-qipedc-poses':
        from . import qmedia
        report = qmedia.prepare(root, args.rights_ref, args.code, refresh=args.refresh, jobs=args.jobs)
        emit(report)
        return 2 if report['issues'] else 0

    if args.command == 'prepare':
        state = assets.prepare(root)
        issues = {name: issue for name, issue in state.items() if issue}
        emit({'data': str(root), 'valid_clips': len(state) - len(issues), 'issues': issues})
        return 2 if issues else 0

    if args.command == 'prepare-pairs':
        try:
            from . import pairs
        except ImportError as exc:
            raise ValueError(f'Cần môi trường pose: uv sync --locked --python 3.11 ({exc})') from exc
        report = pairs.prepare(root, args.source)
        emit(report)
        return 2 if report['issues'] else 0

    if args.command == 'prepare-poses':
        try:
            from . import lexicon
        except ImportError as exc:
            raise ValueError(f'Cần môi trường pose: uv sync --locked --python 3.11 ({exc})') from exc
        report = lexicon.prepare(root)
        emit(report)
        return 2 if report['issues'] else 0

    rows = _candidates(root, getattr(args, 'news', None), getattr(args, 'text', None))
    if args.command == 'review':
        report = catalog.report(rows)
        if args.output:
            if args.output.suffix.lower() != '.json':
                raise ValueError('Báo cáo phải là tệp .json')
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=args.output.parent) as folder:
                tmp = Path(folder) / 'queue.json'
                with tmp.open('w', encoding='utf-8') as out:
                    json.dump(report, out, indent=2, ensure_ascii=False, allow_nan=False)
                    out.write('\n')
                os.link(tmp, args.output)
            emit({'summary': report['summary'], 'output': str(args.output)})
        else:
            emit(report)
        return 0

    result = catalog.lookup(rows, args.text)
    if result['status'] != 'preview' and not (args.command == 'lookup' and result['status'] == 'approved'):
        emit(result)
        return 1
    if args.output:
        if args.command == 'pose':
            try:
                from . import pose
            except ImportError as exc:
                raise ValueError(f'Cần môi trường pose: uv sync --locked --python 3.11 ({exc})') from exc
            pose.render(result, args.output)
        else:
            video.render(result, args.output)
        result.update(output=str(args.output), metadata=str(args.output.with_suffix('.json')))
    emit(result)
    return 0


def main() -> int:
    args = arguments()
    try:
        return run(args)
    except (OSError, ValueError, csv.Error, zipfile.BadZipFile, zlib.error,
            http.client.HTTPException, subprocess.TimeoutExpired) as error:
        print(f'Lỗi: {error}', file=sys.stderr)
        if args.command == 'prepare':
            print('Chạy lại prepare để tiếp tục từ các tệp đã kiểm tra.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
