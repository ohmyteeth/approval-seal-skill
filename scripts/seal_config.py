"""押印スキルの設定（名前・印の文言・公開鍵）を読み込む。setup.py が config.json を作る。"""
import html
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.json"
PRIVATE_KEY_PATH = ROOT / "keys" / "private_key.pem"
PUBLIC_KEY_PATH = ROOT / "keys" / "public_key.pem"


def load() -> dict:
    if not CONFIG_PATH.exists():
        raise SystemExit(
            "まだセットアップされていません。先に次を実行してください:\n"
            f"  python3 {ROOT / 'scripts' / 'setup.py'} --name \"あなたの名前\""
        )
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def tooltip(cfg: dict) -> str:
    return cfg["tooltip"].replace("{name}", cfg["name"])


def name_attrs(name: str) -> str:
    """下段の名前の文字サイズ。長い名前でも円からはみ出さないよう縮め、それでも収まらなければ字間を詰める。"""
    units = sum(1.0 if unicodedata.east_asian_width(c) in "WF" else 0.56 for c in name) or 1
    width = 52  # 下段で文字を置ける幅（viewBox単位。円の下側は狭いため控えめにする）
    size = min(17.0, width / units)
    if size >= 10:
        return f'font-size="{size:.1f}" letter-spacing="0.4"'
    return f'font-size="10" textLength="{width}" lengthAdjust="spacingAndGlyphs"'


def fill(template: str, cfg: dict) -> str:
    """テンプレートの名前・文言の部分を埋める（HTMLとして安全な形にエスケープする）。"""
    e = lambda s: html.escape(s, quote=True)
    return (template.replace("{NAME_ATTRS}", name_attrs(cfg["name"]))
            .replace("{NAME}", e(cfg["name"]))
            .replace("{LABEL}", e(cfg["label"]))
            .replace("{TOOLTIP}", e(tooltip(cfg))))
