"""画面の確認。実行: python3 tests/ui_check.py [画像の保存先]
エラーがないこと、見切れないこと、録音して5問を終えること、追加した言葉が守られることを見る。
録音は Chromium の疑似マイク、読み上げは Android 側のまねで確かめる。"""
import functools, http.server, os, sys, threading, time
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../app/src/main/assets")
OUT = sys.argv[1] if len(sys.argv) > 1 else None

class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/index.html"
FAKE = """window.Android={getVersion:()=>'1.0.0',canSpeak:()=>true,stopSpeak(){},
 speak(t,id){window.said=t;setTimeout(()=>onSpeech(id,'start'),50);setTimeout(()=>onSpeech(id,'done'),900)}}"""

with sync_playwright() as pw:
    def launch(*args): return pw.chromium.launch(executable_path=os.environ.get("CHROME"), args=["--no-sandbox", *args])
    def page(b, w, h, init=None):
        ctx = b.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page(); pg.errs = []
        pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        pg.on("console", lambda m: pg.errs.append(m.text) if m.type == "error" and "favicon" not in m.location.get("url", "") else None)
        if init: pg.add_init_script(init)
        pg.goto(URL); return pg
    def look(pg, tag):
        over = pg.evaluate("""() => [...document.querySelectorAll('main *,#board,#quit,h1')].filter(e => e.getClientRects().length && (e.getBoundingClientRect().right > innerWidth + 1 || e.getBoundingClientRect().left < -1 || (e.matches('button,#board') && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1)))).map(e => e.outerHTML.slice(0, 90))""")
        assert not over, (tag, over)
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), tag
        if OUT: pg.wait_for_timeout(150); pg.screenshot(path=f"{OUT}/{tag}.png")

    mic = launch("--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream")
    for name, w, h in [("phone", 360, 740), ("portrait", 800, 1232), ("landscape", 1280, 752)]:
        pg = page(mic, w, h, FAKE); look(pg, name + "_home")
        pg.click('#lv [data-i="5"]'); pg.click("#start")
        pg.wait_for_selector("#bar"); t = time.time(); look(pg, name + "_show")
        for i in range(5):
            word, seen = pg.evaluate("[q().k, q().j]"); assert pg.inner_text("#board") == seen != word
            pg.wait_for_selector("[data-a=rec]")
            if i == 0:
                assert 2.8 < time.time() - t < 3.8, time.time() - t
                look(pg, name + "_answer"); pg.wait_for_timeout(700)
            assert pg.evaluate("!stream && !rec"), "押す前に録音が始まった"
            pg.click("[data-a=rec]"); pg.wait_for_selector("[data-a=stop]")
            assert seen not in pg.inner_text("#board")
            pg.wait_for_timeout(500)
            if i == 0: look(pg, name + "_rec")
            pg.click("[data-a=stop]"); pg.wait_for_selector("[data-a=play]")
            assert "".join(pg.locator(".row b").all_inner_texts()) == word[::-1]
            assert pg.inner_text("#board").split() == [seen, word]
            if i == 0:
                look(pg, name + "_open"); pg.click("[data-a=play]")
                pg.wait_for_function("player.currentTime > 0.05")
            assert pg.evaluate("!stream"), "マイクが開いたまま"
            pg.click("[data-a=yes]" if i else "[data-a=no]")
        assert "4問 正解" in pg.inner_text("#board"); look(pg, name + "_end")
        assert not pg.errs, pg.errs; pg.context.close()

    # 読み上げ、戻るボタン、画面を離れたとき
    pg = page(mic, 360, 740, FAKE)
    pg.click("summary >> nth=0"); look(pg, "settings"); pg.click('#ask [data-i="1"]'); pg.click("#start"); pg.click("[data-a=rec]"); pg.wait_for_selector("[data-a=stop]"); assert pg.evaluate("window.said")
    pg.evaluate("appPause()"); assert pg.evaluate("!stream && !rec"); pg.click("[data-a=rec]"); pg.wait_for_selector("[data-a=stop]")
    assert pg.evaluate("appBack()") and pg.is_visible("#home") and not pg.evaluate("appBack()"); assert pg.evaluate("!stream")
    # 言葉の追加、再起動後も残る、消せる
    pg.click("text=自分の言葉を追加")
    pg.fill("#draft", "漢字"); pg.click("#addf button"); assert "ひらがな" in pg.inner_text("#addmsg")
    pg.fill("#draft", "ねずみのおうち"); pg.click("#addf button"); pg.reload()
    assert pg.evaluate("own.length") == 1; pg.click("#start"); pg.wait_for_function("window.said==='ねずみのおうち'"); pg.click("#quit")
    pg.click("text=自分の言葉を追加"); look(pg, "own"); pg.click("#own button"); assert pg.evaluate("localStorage['sakasa.words.v1']") == '{"v":1,"words":[]}'
    # 前の版の設定(レベルの番号)を、近い長さに移す。移したあとは二度と動かさない
    for old, new in [('{"lv":1,"ask":"see","kanji":true}', "0"), ('{"lv":4}', "1"), ('{"lv":6}', "5")]:
        pg.evaluate("t => localStorage['sakasa.settings.v1']=t", old); pg.reload()
        pg.click("#start"); pg.click("#quit"); assert pg.get_attribute('#lv [aria-pressed=true]', "data-i") == new, (old, new)
    pg.click('#lv [data-i="1"]'); pg.reload(); assert pg.get_attribute('#lv [aria-pressed=true]', "data-i") == "1"
    # 前の版のひらがなは一度だけ漢字に切り替え、そのあと選んだひらがなは残す。長さは動かさない
    pg.evaluate("localStorage['sakasa.settings.v1']='{\"lv\":3,\"kanji\":false,\"lvVer\":2}'"); pg.reload()
    assert pg.evaluate("C.kanji && C.lv") == 3
    pg.click("summary >> nth=0"); pg.click('#kanji [data-i="1"]'); pg.reload(); assert pg.evaluate("!C.kanji && C.lv") == 3
    pg.click("#start"); assert pg.inner_text("#board") == pg.evaluate("q().k"); pg.click("#quit")
    # 読めないデータは上書きしない
    pg.evaluate("localStorage['sakasa.words.v1']='{broken'"); pg.reload(); pg.click("text=自分の言葉を追加")
    pg.fill("#draft", "てすと"); pg.click("#addf button"); assert pg.evaluate("localStorage['sakasa.words.v1']") == "{broken"
    assert not pg.errs, pg.errs; mic.close()

    # マイクなし・読み上げなしでも最後まで進める
    b = launch(); pg = page(b, 360, 740); assert pg.is_disabled('#ask [data-i="1"]')
    pg.click("#start"); pg.click("[data-a=rec]"); pg.wait_for_selector("[data-a=open]"); look(pg, "nomic"); pg.click("[data-a=open]"); pg.click("[data-a=yes]"); assert not pg.errs, pg.errs
    b.close()
print("OK")
