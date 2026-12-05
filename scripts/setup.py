#!/usr/bin/env python3
"""押印スキルの初期設定。印に入れる名前を決め、自分専用の署名鍵を作る。

使い方:
  python3 setup.py --name "Taro"
  python3 setup.py --name "山田" --label "承認" --tooltip "この文書は{name}が承認しました"
  python3 setup.py --name "Taro" --rekey   # 鍵を作り直す（以前の印は検証に通らなくなる）

作るもの:
  keys/private_key.pem   秘密鍵（他人に渡さない・公開しない）
  keys/public_key.pem    公開鍵
  config.json            名前・印の文言・公開鍵・鍵ID
  assets/verify.html     ブラウザ用の検証ページ（公開鍵と名前を埋め込み済み）
  assets/seal.svg        HTML以外の文書に貼る静的な印の画像
"""
import argparse
import base64
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seal_config  # noqa: E402
import seal_sig  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True, help="印の下段に入れる名前（例: Taro、山田）")
    ap.add_argument("--label", default="確認済", help="印の上段の文言（既定: 確認済）")
    ap.add_argument("--tooltip", default="この文書は一字一句{name}が確認しました",
                    help="印にホバーしたときの吹き出し。{name} が名前に置き換わる")
    ap.add_argument("--rekey", action="store_true", help="既存の鍵を捨てて作り直す")
    a = ap.parse_args()

    _, serialization, _ = seal_sig._crypto()
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    priv_path, pub_path = seal_config.PRIVATE_KEY_PATH, seal_config.PUBLIC_KEY_PATH
    priv_path.parent.mkdir(parents=True, exist_ok=True)

    if priv_path.exists() and not a.rekey:
        key = serialization.load_pem_private_key(priv_path.read_bytes(), password=None)
        print("既存の鍵をそのまま使います（作り直すときは --rekey）")
    else:
        key = Ed25519PrivateKey.generate()
        priv_path.write_bytes(key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        try:
            os.chmod(priv_path, 0o600)
        except OSError:
            pass
        print("新しい鍵を作りました")

    pub = key.public_key()
    pub_raw = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    pub_path.write_bytes(pub.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))

    cfg = {
        "name": a.name,
        "label": a.label,
        "tooltip": a.tooltip,
        "public_key": base64.b64encode(pub_raw).decode(),
        "key_id": seal_sig.key_id(pub_raw),
    }
    seal_config.CONFIG_PATH.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    assets = seal_config.ROOT / "assets"
    # 検証ページ：公開鍵・鍵ID・名前を埋め込む（JSの文字列はjson.dumpsで、HTMLの本文はエスケープして入れる）
    page = (assets / "verify.template.html").read_text(encoding="utf-8")
    page = (page.replace("{PUBLIC_KEY_JS}", json.dumps(cfg["public_key"]))
            .replace("{NAME_JS}", json.dumps(cfg["name"], ensure_ascii=False))
            .replace("{KEYID}", cfg["key_id"]))
    page = seal_config.fill(page, cfg)
    (assets / "verify.html").write_text(page, encoding="utf-8")

    svg = seal_config.fill((assets / "seal.template.svg").read_text(encoding="utf-8"), cfg)
    (assets / "seal.svg").write_text(svg, encoding="utf-8")

    print(f"名前: {cfg['name']} / 印の文言: {cfg['label']} / 鍵ID: {cfg['key_id']}")
    print("keys/private_key.pem は秘密鍵です。公開したり他人に渡したりしないでください。")


if __name__ == "__main__":
    main()
