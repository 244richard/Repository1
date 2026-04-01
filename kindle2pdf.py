#!/usr/bin/env python3
"""Kindle等の電子書籍ファイル（EPUB/MOBI/AZW3）をPDFに変換するスクリプト。
CalibreのCLIツール（ebook-convert）を使用する。

注意: DRM保護されたファイルは変換できません。
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys


SUPPORTED_EXTENSIONS = {".epub", ".mobi", ".azw", ".azw3", ".kfx", ".fb2", ".txt", ".html", ".docx"}


def find_ebook_convert() -> str:
    """ebook-convertコマンドのパスを検出する。"""
    # PATHから検索
    path = shutil.which("ebook-convert")
    if path:
        return path

    # macOSのCalibreデフォルトパス
    mac_path = "/Applications/calibre.app/Contents/MacOS/ebook-convert"
    if os.path.isfile(mac_path):
        return mac_path

    print("エラー: Calibreが見つかりません。", file=sys.stderr)
    print("インストール方法:", file=sys.stderr)
    print("  Mac:   brew install --cask calibre", file=sys.stderr)
    print("  Linux: sudo apt install calibre", file=sys.stderr)
    sys.exit(1)


def convert_to_pdf(input_path: str, output_path: str, ebook_convert: str,
                   paper_size: str, font_size: float | None) -> None:
    """電子書籍ファイルをPDFに変換する。"""
    cmd = [
        ebook_convert,
        input_path,
        output_path,
        "--paper-size", paper_size,
        "--pdf-page-margin-top", "36",
        "--pdf-page-margin-bottom", "36",
        "--pdf-page-margin-left", "36",
        "--pdf-page-margin-right", "36",
    ]

    if font_size:
        cmd.extend(["--pdf-default-font-size", str(int(font_size))])

    print(f"変換中: {os.path.basename(input_path)} -> {os.path.basename(output_path)}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"エラー: 変換に失敗しました", file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        sys.exit(1)

    print(f"完了: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="電子書籍ファイルをPDFに変換する")
    parser.add_argument("input", nargs="+",
                        help="入力ファイルパス (EPUB, MOBI, AZW3 など)。ワイルドカード対応")
    parser.add_argument("-o", "--output-dir", default=None,
                        help="出力先ディレクトリ (省略時は入力ファイルと同じ場所)")
    parser.add_argument("--paper-size", default="a4",
                        choices=["a4", "a5", "b5", "letter", "legal"],
                        help="用紙サイズ (デフォルト: a4)")
    parser.add_argument("--font-size", type=float, default=None,
                        help="PDFのフォントサイズ (デフォルト: Calibre既定)")
    args = parser.parse_args()

    # ワイルドカード展開
    input_files = []
    for pattern in args.input:
        expanded = glob.glob(pattern)
        if expanded:
            input_files.extend(expanded)
        else:
            input_files.append(pattern)

    # 対応拡張子のチェック
    valid_files = []
    for f in input_files:
        if not os.path.isfile(f):
            print(f"警告: ファイルが見つかりません: {f}", file=sys.stderr)
            continue
        ext = os.path.splitext(f)[1].lower()
        if ext not in SUPPORTED_EXTENSIONS:
            print(f"警告: 非対応の形式です: {f} ({ext})", file=sys.stderr)
            continue
        valid_files.append(f)

    if not valid_files:
        print("エラー: 変換可能なファイルがありません。", file=sys.stderr)
        sys.exit(1)

    ebook_convert = find_ebook_convert()
    print(f"Calibre: {ebook_convert}")
    print(f"用紙サイズ: {args.paper_size}")
    print(f"変換対象: {len(valid_files)} ファイル\n")

    output_dir = args.output_dir
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    success = 0
    for f in valid_files:
        basename = os.path.splitext(os.path.basename(f))[0] + ".pdf"
        if output_dir:
            output_path = os.path.join(output_dir, basename)
        else:
            output_path = os.path.join(os.path.dirname(f), basename)

        try:
            convert_to_pdf(f, output_path, ebook_convert, args.paper_size, args.font_size)
            success += 1
        except Exception as e:
            print(f"エラー: {f} の変換に失敗: {e}", file=sys.stderr)

    print(f"\n{success}/{len(valid_files)} ファイルの変換が完了しました。")


if __name__ == "__main__":
    main()
