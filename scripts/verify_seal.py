#!/usr/bin/env python3
"""HTML文書の確認印が、セットアップした鍵で押されたもので、押した後に変更されていないかを検証する。

使い方:
  python3 verify_seal.py doc.html [doc2.html ...]

すべて検証に通れば終了コード0、1つでも通らなければ1。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seal_sig  # noqa: E402

DATE_RE = re.compile(r'class="seal-btn"[^>]*aria-label="[^"]*（(\d{4}年\d{1,2}月\d{1,2}日)）"')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    all_ok = True
    for name in sys.argv[1:]:
        data = Path(name).read_bytes()
        ok, why = seal_sig.verify(data)
        m = DATE_RE.search(data.decode("utf-8", "replace"))
        date = f"（印の日付：{m.group(1)}）" if (ok and m) else ""
        print(f"{'OK' if ok else 'NG'}  {name}: {why}{date}")
        all_ok &= ok
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
