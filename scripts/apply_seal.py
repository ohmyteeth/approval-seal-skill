#!/usr/bin/env python3
"""HTML文書の右上に確認印を押す（または外す）。

使い方:
  python3 apply_seal.py doc.html --date 2026-11-26
  python3 apply_seal.py doc.html --remove
  python3 apply_seal.py doc.html --date 2026-11-26 -o stamped.html

押すときは、keys/private_key.pem で文書全体に電子署名し、印に埋め込む。
検証は verify_seal.py か assets/verify.html で行う。
事前に setup.py で名前と鍵を設定しておくこと。
"""
import argparse
import datetime as dt
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seal_config  # noqa: E402
import seal_sig  # noqa: E402

ASSETS = seal_config.ROOT / "assets"

MARKUP_RE = re.compile(r"\s*<!-- approval-seal:start -->.*?<!-- approval-seal:end -->", re.S)
CSS_RE = re.compile(r"\s*/\* approval-seal:start \*/.*?/\* approval-seal:end \*/", re.S)
LEGACY_RE = re.compile(r'\s*<button[^>]*class="seal-btn"[^>]*>.*?</button>', re.S)  # 目印のない印
HOST_CLASS_RE = re.compile(r'\s?\bseal-host(?:-body)?\b')


def remove(html: str) -> str:
    html = MARKUP_RE.sub("", html)
    html = LEGACY_RE.sub("", html)
    html = CSS_RE.sub("", html)

    def strip_cls(m):
        cls = HOST_CLASS_RE.sub("", m.group(2)).strip()
        return f'{m.group(1)} class="{cls}"' if cls else m.group(1)
    html = re.sub(r'(<(?:header|body)\b[^>]*?)\s+class="([^"]*\bseal-host(?:-body)?\b[^"]*)"', strip_cls, html)
    return html


def add_class(tag_open: str, cls: str) -> str:
    m = re.search(r'class="([^"]*)"', tag_open)
    if m:
        return tag_open[:m.start()] + f'class="{m.group(1)} {cls}"' + tag_open[m.end():]
    return tag_open[:-1] + f' class="{cls}">'


def pick_angle() -> float:
    """本物の判子のように、押すたびに少しずつ傾きを変える。ほぼまっすぐは避ける。"""
    while True:
        a = round(random.uniform(-11, 7) * 2) / 2
        if abs(a) >= 2:
            return a


def apply(html: str, date: dt.date, angle: float, cfg: dict) -> str:
    html = remove(html)
    markup = seal_config.fill((ASSETS / "seal-template.html").read_text(encoding="utf-8"), cfg)
    markup = (markup.replace("{KEYID}", cfg["key_id"])
              .replace("{ANGLE}", f"{angle:g}")
              .replace("{DATE_SHORT}", date.strftime("'%y.%m.%d"))
              .replace("{DATE_LONG}", f"{date.year}年{date.month}月{date.day}日"))
    css = (ASSETS / "seal.css").read_text(encoding="utf-8")

    if "</style>" in html:
        html = html.replace("</style>", "\n" + css + "\n</style>", 1)
    elif "</head>" in html:
        html = html.replace("</head>", "<style>\n" + css + "\n</style>\n</head>", 1)
    else:
        html = "<style>\n" + css + "\n</style>\n" + html

    # <header> があればその右上、なければ <body> の右上
    m = re.search(r"<header\b[^>]*>", html)
    host_cls = "seal-host"
    if not m:
        m = re.search(r"<body\b[^>]*>", html)
        host_cls = "seal-host-body"
    if not m:
        sys.exit("header も body も見つからないため、印を押せませんでした。")
    tag = add_class(m.group(0), host_cls)
    return html[:m.start()] + tag + "\n" + markup + html[m.end():]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--date", help="確認した日 (YYYY-MM-DD)。省略時は今日")
    ap.add_argument("--remove", action="store_true", help="印を外す")
    ap.add_argument("--angle", type=float, help="傾き（度）。省略時は押すたびにランダム")
    ap.add_argument("-o", "--output", help="出力先（省略時は上書き）")
    a = ap.parse_args()

    cfg = None if a.remove else seal_config.load()  # 未セットアップなら、ここで案内して止まる
    src = Path(a.file)
    # 改行コードやBOMを変えないよう、バイト列のまま読んでデコードする（署名はバイト単位で行うため）
    html = src.read_bytes().decode("utf-8")
    if a.remove:
        out = remove(html)
        msg = "印を外しました"
    else:
        d =dt.date.fromisoformat(a.date) if a.date else dt.date.today()
        angle = a.angle if a.angle is not None else pick_angle()
        out = apply(html, d, angle, cfg)
        msg = f"印を押しました（{d.isoformat()}、傾き{angle:g}度、電子署名付き）"
    data = out.encode("utf-8")
    if not a.remove:
        data = seal_sig.sign(data)
        ok, why = seal_sig.verify(data)
        if not ok:
            sys.exit(f"署名の自己検証に失敗しました: {why}")
    Path(a.output or src).write_bytes(data)
    print(msg, "->", a.output or src)


if __name__ == "__main__":
    main()
