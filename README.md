# さかさことば(Androidアプリ)

言葉を3秒で覚えて、うしろから声で答える、逆さま言葉の脳トレです。
ネット接続なしで動きます。

## ダウンロード

スマホかタブレットのブラウザで次のリンクを開くと、最新版のAPKをダウンロードできます。

https://github.com/dfground/sakasa-kotoba/releases/latest/download/sakasa-kotoba.apk

カメラでこのQRコードを読み取っても、同じリンクが開きます。

<img src="docs/latest-apk-qr.png" width="240" alt="最新版APKのQRコード">

自分で追加した言葉は端末の中だけにあり、アプリをアンインストールすると消えます。

## 署名鍵

Settings > Secrets and variables > Actions に次の2つを登録します。登録するまで、mainの最新版APKは作られません。

- `SIGNING_KEYSTORE_BASE64`: keystoreファイルをbase64にした文字列
- `SIGNING_STORE_PASSWORD`

仕様は [CLAUDE.md](CLAUDE.md) にあります。
