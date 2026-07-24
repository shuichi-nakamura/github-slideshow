# MusicXML Harmonizer

メロディーラインだけが入った MusicXML ファイルをアップロードすると、
以下の3パートを自動生成して追加した MusicXML を返す Web アプリです。

- **コード進行** (メロディーから推定した各小節のダイアトニックコード。メロディー譜にコードシンボルとして表示)
- **対旋律** (メロディーに対して協和音程・反行を優先しつつ、平行5度/8度を避けて生成する副次的な旋律)
- **ベースパート** (各小節のコードのルート音を中心としたリズムパターン)

生成はすべてルールベースの伝統的な音楽理論(ダイアトニックコード、機能和声の遷移、対位法の基本規則)によるもので、
外部の機械学習モデルは使用していません。

## 構成

```
music-app/
  backend/    FastAPI + music21 によるハーモナイズ処理
  frontend/   アップロード・プレビュー用の静的 Web UI (OpenSheetMusicDisplay)
```

## セットアップ

### バックエンド

```bash
cd music-app/backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

`http://localhost:8000/api/health` が `{"status": "ok"}` を返せば起動成功です。

### フロントエンド

`frontend/index.html` をブラウザで直接開くか、簡易サーバーで配信してください。

```bash
cd music-app/frontend
python3 -m http.server 5173
```

バックエンドを `http://localhost:8000` 以外で動かす場合は、`index.html` を開く前に
ブラウザのコンソール等で `window.MUSICXML_HARMONIZER_API_BASE` を設定するか、
`app.js` 先頭の `API_BASE` を変更してください。

## テスト

```bash
cd music-app/backend
pip install -r requirements.txt
python3 -m pytest tests/
```

## サンプル

`examples/twinkle_twinkle_melody.musicxml` にメロディーのみのサンプルを用意しています。
動作確認にお使いください。

## API

### `POST /api/harmonize`

- リクエスト: `multipart/form-data`、フィールド名 `file` に MusicXML (`.xml` / `.musicxml`)
- レスポンス: 生成後の MusicXML ファイル (3パート: Melody / Counter Melody / Bass)
  - レスポンスヘッダー `X-Detected-Key`: 検出したキー
  - レスポンスヘッダー `X-Chord-Progression`: 小節ごとのコード(ローマ数字)をカンマ区切りで列挙

## アルゴリズムの概要

1. **キー検出**: music21 の Krumhansl-Schmuckler アルゴリズムでメロディー全体からキーを推定。
2. **コード進行**: 各小節について、鳴っている音符の長さで重み付けしたダイアトニックコード(I〜vii)への
   適合度を計算し、さらに機能和声(トニック/サブドミナント/ドミナント)の自然な遷移にボーナスを与える
   Viterbi 探索で、小節ごとの最適なコード列を選びます。最終小節はトニックに強く誘導し、終止感を出します。
3. **ベース**: 各小節のコードのルート音・第5音を拍数に応じたリズムパターンで配置します。
4. **対旋律**: メロディー音符1つに対し1つの音を選ぶ、1:1対位法に近い方式です。現在の小節のコード構成音・
   スケール音から候補を作り、メロディーとの協和音程・反行優先・平行5度/8度の回避・自身の滑らかな進行を
   スコアリングして最良のものを選びます。

## 既知の制約 (MVP)

- 入力は単声(メロディーのみ)の最初のパートを対象とします。
- 対位法は簡略化した1:1(第1species相当)のみで、経過音・掛留音などは扱いません。
- 転調や複雑な借用和音(セカンダリードミナント等)には対応していません。
