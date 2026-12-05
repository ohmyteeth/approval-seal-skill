"""確認印の電子署名（Ed25519）。apply_seal.py と verify_seal.py から使う。

署名の対象は「印を押した後のHTMLファイル全体のバイト列」から、署名の値
（data-seal-sig="..." の中身）だけを空にしたもの。本文、印の日付・傾き、CSS、
改行コードまで、署名の値以外の1バイトでも変われば検証に失敗する。

署名するメッセージ: b"approval-seal/v1\\n" + SHA-256(上記バイト列)の16進表記

検証では、文書の中に書かれた鍵ではなく、必ず config.json（setup.py が作る）の公開鍵を使う。
文書側の鍵を信じると、偽の鍵で押した印も通ってしまうため。
"""
import base64
import hashlib
import re

import seal_config

PREFIX = b"approval-seal/v1\n"
SIG_RE = re.compile(rb'data-seal-sig="([^"]*)"')


def _crypto():
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
        from cryptography.hazmat.primitives import serialization
        from cryptography.exceptions import InvalidSignature
    except ImportError:
        raise SystemExit("cryptography が必要です: pip install cryptography")
    return Ed25519PublicKey, serialization, InvalidSignature


def key_id(public_raw: bytes) -> str:
    """鍵ID = SHA-256(公開鍵の生バイト)の先頭16桁"""
    return hashlib.sha256(public_raw).hexdigest()[:16]


def message(data: bytes) -> bytes:
    """署名の値を空にしたバイト列から、署名するメッセージを作る。署名欄がちょうど1つでなければ例外。"""
    if len(SIG_RE.findall(data)) != 1:
        raise ValueError("署名欄（data-seal-sig）がちょうど1つではありません")
    canonical = SIG_RE.sub(b'data-seal-sig=""', data)
    return PREFIX + hashlib.sha256(canonical).hexdigest().encode()


def sign(data: bytes) -> bytes:
    """署名欄が空の状態のHTMLに署名し、署名を埋め込んだバイト列を返す。"""
    _, serialization, _ = _crypto()
    path = seal_config.PRIVATE_KEY_PATH
    if not path.exists():
        raise SystemExit(f"秘密鍵が見つかりません: {path}（setup.py を実行してください）")
    key = serialization.load_pem_private_key(path.read_bytes(), password=None)
    sig = base64.b64encode(key.sign(message(data))).decode()
    return SIG_RE.sub(f'data-seal-sig="{sig}"'.encode(), data)


def verify(data: bytes) -> tuple[bool, str]:
    """(検証に通ったか, 理由) を返す。"""
    Ed25519PublicKey, _, InvalidSignature = _crypto()
    cfg = seal_config.load()
    name = cfg["name"]
    sigs = SIG_RE.findall(data)
    if not sigs:
        return False, "署名がありません（印のない文書か、署名の入っていない印です）"
    if len(sigs) > 1:
        return False, "印が複数あります（改ざんの可能性があります）"
    try:
        sig = base64.b64decode(sigs[0], validate=True)
    except Exception:
        return False, "署名の形式が正しくありません"
    pub = Ed25519PublicKey.from_public_bytes(base64.b64decode(cfg["public_key"]))
    try:
        pub.verify(sig, message(data))
    except InvalidSignature:
        return False, f"署名が一致しません。印を押した後に変更されたか、{name}の鍵で押された印ではありません"
    return True, f"{name}の鍵で押された印で、押した後の変更はありません"
