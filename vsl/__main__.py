"""Run from the project root: python3 -m vsl --help."""

import argparse
import csv
import http.client
import json
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

from . import assets, catalog, news, video


def arguments():
    cli = argparse.ArgumentParser(prog='python3 -m vsl', description='Xem thử ký hiệu Thái Nguyên')
    commands = cli.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare', help='Tải phần còn thiếu và kiểm tra kho mẫu')
    review = commands.add_parser('review', help='Xuất hàng đợi duyệt và ưu tiên xin mẫu')
    lookup = commands.add_parser('lookup', help='Tra nguyên câu tiếng Việt')
    for command in (prepare, review, lookup):
        command.add_argument('--data', type=Path, default=Path('.vsl'), help='Thư mục bộ đệm')
    for command in (review, lookup):
        command.add_argument('--news', type=Path, help='Bảng CSV chứa mẫu ký liền cục bộ')
    lookup.add_argument('text', help='Câu giữ nguyên dấu tiếng Việt và dấu hỏi')
    lookup.add_argument('--output', type=Path, help='Xuất MP4 kèm JSON truy nguyên')
    review.add_argument('--output', type=Path, help='Ghi báo cáo vào tệp JSON mới')
    return cli.parse_args()


def emit(data: dict) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False))


def run(args) -> int:
    root = args.data
    if args.command == 'prepare':
        state = assets.prepare(root)
        issues = {name: issue for name, issue in state.items() if issue}
        emit({'data': str(root), 'valid_clips': len(state) - len(issues), 'issues': issues})
        return 2 if issues else 0

    rows = []
    if not args.news or ((root / 'Vie10k.txt').exists() and (root / 'ViSign-v1.dir').exists()):
        rows = catalog.isolated(root, assets.sentences(root), assets.inventory(root))
    if args.news:
        rows.extend(news.read_news(args.news))

    if args.command == 'review':
        report = catalog.report(rows)
        if args.output:
            if args.output.suffix.lower() != '.json':
                raise ValueError('Báo cáo phải là tệp .json')
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open('x', encoding='utf-8') as out:
                json.dump(report, out, indent=2, ensure_ascii=False, allow_nan=False)
                out.write('\n')
            emit({'summary': report['summary'], 'output': str(args.output)})
        else:
            emit(report)
        return 0

    result = catalog.lookup(rows, args.text)
    if result['status'] not in ('preview', 'approved'):
        emit(result)
        return 1
    if args.output:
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
