#!/usr/bin/env python3
"""Fingerprint self-check for the agent browser (services/browser).

Run ON homelab-notebook with any Python that has `websockets` (Hermes' env does):
  sudo -u hermes /nix/store/*-hermes-agent-env/bin/python3 fpcheck.py [url] [out.png]
Opens a new tab in the CDP browser at 127.0.0.1:9333, loads the URL, prints the
values bot detectors look at, saves a screenshot, closes the tab. Only uses
Target/Page/Runtime.evaluate on the new tab, nothing persistent.
"""
import asyncio, base64, json, sys, urllib.request

import websockets

CDP = "http://127.0.0.1:9333"
URL = sys.argv[1] if len(sys.argv) > 1 else "https://example.com/"
OUT = sys.argv[2] if len(sys.argv) > 2 else "/tmp/fpcheck.png"

PROBE = r"""
(async () => {
  const gl = document.createElement('canvas').getContext('webgl');
  const dbg = gl && gl.getExtension('WEBGL_debug_renderer_info');
  const uad = navigator.userAgentData;
  let devices = [];
  try { devices = (await navigator.mediaDevices.enumerateDevices()).map(d => d.kind); } catch (e) {}
  let notif = null;
  try { notif = (await navigator.permissions.query({name: 'notifications'})).state; } catch (e) {}
  return {
    userAgent: navigator.userAgent,
    brands: uad && uad.brands.map(b => b.brand + ' ' + b.version),
    platform: navigator.platform,
    webdriver: navigator.webdriver,
    languages: navigator.languages,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    hardwareConcurrency: navigator.hardwareConcurrency,
    deviceMemory: navigator.deviceMemory,
    screen: [screen.width, screen.height, screen.colorDepth],
    window: [outerWidth, outerHeight, innerWidth, innerHeight],
    plugins: navigator.plugins.length,
    webglVendor: dbg && gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL),
    webglRenderer: dbg && gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL),
    mediaDevices: devices,
    notificationPermission: notif,
    chromeObject: typeof window.chrome,
    title: document.title,
  };
})()
"""


async def main():
    ver = json.load(urllib.request.urlopen(CDP + "/json/version"))
    async with websockets.connect(ver["webSocketDebuggerUrl"], max_size=64 << 20) as ws:
        n = 0

        async def call(method, params=None, session=None):
            nonlocal n
            n += 1
            msg = {"id": n, "method": method, "params": params or {}}
            if session:
                msg["sessionId"] = session
            await ws.send(json.dumps(msg))
            while True:
                r = json.loads(await ws.recv())
                if r.get("id") == n:
                    if "error" in r:
                        raise RuntimeError(r["error"])
                    return r["result"]

        tid = (await call("Target.createTarget", {"url": "about:blank"}))["targetId"]
        sid = (await call("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
        try:
            await call("Page.navigate", {"url": URL}, sid)
            await asyncio.sleep(12)  # let challenges/JS settle
            res = await call("Runtime.evaluate", {"expression": PROBE, "awaitPromise": True,
                                                  "returnByValue": True}, sid)
            print(json.dumps(res["result"].get("value", res), indent=2))
            shot = await call("Page.captureScreenshot", {"format": "png"}, sid)
            open(OUT, "wb").write(base64.b64decode(shot["data"]))
            print("screenshot:", OUT)
        finally:
            await call("Target.closeTarget", {"targetId": tid})


asyncio.run(main())
