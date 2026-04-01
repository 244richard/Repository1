#!/usr/bin/env python3
"""MP4/動画ファイルを文字起こしするスクリプト。
FFmpegで音声を抽出し、OpenAI Whisperで文字起こしを行う。
"""

import argparse
import os
import subprocess
import sys
import tempfile

import whisper


def extract_audio(input_path: str, output_path: str) -> None:
    """動画ファイルからMP3音声を抽出する。"""
    cmd = [
        "ffmpeg", "-i", input_path,
        "-vn",            # 映像なし
        "-acodec", "libmp3lame",
        "-ab", "192k",
        "-ar", "16000",   # Whisper推奨のサンプルレート
        "-y",             # 上書き許可
        output_path,
    ]
    print(f"音声を抽出中: {input_path} -> {output_path}")
    subprocess.run(cmd, check=True, capture_output=True)
    print("音声の抽出が完了しました。")


def transcribe(audio_path: str, model_name: str, language: str | None) -> dict:
    """Whisperで音声を文字起こしする。"""
    print(f"Whisperモデル '{model_name}' を読み込み中...")
    model = whisper.load_model(model_name)
    print("文字起こし中...")
    result = model.transcribe(audio_path, language=language)
    return result


def main():
    parser = argparse.ArgumentParser(description="MP4/動画ファイルを文字起こしする")
    parser.add_argument("input", help="入力ファイルパス (MP4, MKV, AVI, MP3, WAV など)")
    parser.add_argument("-o", "--output", help="出力テキストファイルパス (省略時は標準出力)")
    parser.add_argument("-m", "--model", default="base",
                        choices=["tiny", "base", "small", "medium", "large"],
                        help="Whisperモデルサイズ (デフォルト: base)")
    parser.add_argument("-l", "--language", default=None,
                        help="言語コード (例: ja, en)。省略時は自動検出")
    parser.add_argument("--keep-audio", action="store_true",
                        help="抽出したMP3ファイルを残す")
    args = parser.parse_args()

    if not os.path.isfile(args.input):
        print(f"エラー: ファイルが見つかりません: {args.input}", file=sys.stderr)
        sys.exit(1)

    # 音声ファイルかどうかを拡張子で判定
    audio_extensions = {".mp3", ".wav", ".flac", ".ogg", ".m4a", ".aac"}
    ext = os.path.splitext(args.input)[1].lower()
    is_audio = ext in audio_extensions

    if is_audio:
        audio_path = args.input
        tmp_audio = None
    else:
        # 動画→MP3変換
        if args.keep_audio:
            audio_path = os.path.splitext(args.input)[0] + ".mp3"
        else:
            tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
            audio_path = tmp.name
            tmp.close()
            tmp_audio = audio_path
        extract_audio(args.input, audio_path)

    try:
        result = transcribe(audio_path, args.model, args.language)
        text = result["text"]

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            print(f"\n文字起こし結果を保存しました: {args.output}")
        else:
            print("\n=== 文字起こし結果 ===")
            print(text)
    finally:
        # 一時ファイルを削除
        if not is_audio and not args.keep_audio and tmp_audio:
            os.unlink(tmp_audio)


if __name__ == "__main__":
    main()
