# approval-seal

AIが作ったHTML文書に、人が確認したことを示す朱色の「確認済」データ印を押す Claude 用スキルです。印には Ed25519 の電子署名が入り、押した後の改ざんや、別の鍵で押された偽の印を検出できます。

## セットアップ

```bash
pip install cryptography
python3 scripts/setup.py --name "あなたの名前"
```

`keys/`（秘密鍵・公開鍵）、`config.json`、`assets/verify.html`、`assets/seal.svg` ができます。

- `keys/private_key.pem` は秘密鍵です。公開したり、他人に渡したりしないでください。
- claude.ai でスキルとして使う場合は、セットアップ後のフォルダを zip にまとめてアップロードします。セットアップ前のものをアップロードした場合は、Claude が初回にセットアップしてセットアップ済みのスキルファイルを返します。
- 印の文言を変える：`--label "承認" --tooltip "この文書は{name}が承認しました"`
- 鍵を作り直す：`--rekey`（以前の印は検証に通らなくなります）

## 使い方

```bash
python3 scripts/apply_seal.py doc.html --date 2026-12-05   # 押す
python3 scripts/apply_seal.py doc.html --remove            # 外す
python3 scripts/verify_seal.py doc.html                    # 検証する
```

Python を使わない人は、`assets/verify.html` をブラウザで開いてファイルをドロップすると検証できます。
