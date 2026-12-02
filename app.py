from flask import Flask, jsonify, make_response, request
import requests
import os
import math
import logging
import re
from datetime import datetime, timedelta

app = Flask(__name__, static_folder=".")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("BulletAIBotEngine")

RENDER_SERVER_URL = os.environ.get("RENDER_SERVER_URL", "https://bullet-ai-bot.onrender.com").strip().rstrip("/")
BOT_ACCESS_KEY = os.environ.get("BOT_ACCESS_KEY", "RA-VIP-2026").strip()
MAX_CONSECUTIVE_SAME_SIDE = max(1, min(2, int(os.environ.get("MAX_CONSECUTIVE_SAME_SIDE", "2"))))
MIN_CONFLUENCE_SCORE = float(os.environ.get("MIN_CONFLUENCE_SCORE", "64.0"))
TIMEZONE_OFFSET = float(os.environ.get("QX_TZ", "6"))

BINANCE_REST_API = os.environ.get("BINANCE_REST_API", "https://api.api.binance.com/api/v3/klines")
QUANTEX_API_BASE_URL = os.environ.get("QUANTEX_API_BASE_URL", "https://api.quantexbot.pro")
QUANTEX_BOT_PRO_LIVE_KEY = os.environ.get(
    "QUANTEX_BOT_PRO_LIVE_KEY",
    "qx_live_sSoQiF7Q_q7m3UtNGyfzkCIOuEIueVVJUSABQsnbiJdF2dbCf"
)

GROQ_API_KEYS = [
    k.strip() for k in [
        os.environ.get("GROQ_API_KEY", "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"),
        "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",
        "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",
        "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",
        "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",
        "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",
        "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",
    ] if k and k.strip()
]

FINNHUB_API_KEYS = [
    k.strip() for k in [
        os.environ.get("FINNHUB_API_KEY", "dbcaa19r01qqr3s0pf60dbcaa19r01qqr3s0pf6g"),
        "db75m8pr01qptb5nip7gdb75m8pr01qptb5nip80",
        "dc17759r01qgfid6krp0dc17759r01qgfid6krpg",
        "dbvq9nhr01qgh2a6mad0dbvq9nhr01qgh2a6madg",
    ] if k and k.strip()
]

TWELVE_DATA_KEYS = [
    k.strip() for k in [
        os.environ.get("TWELVE_DATA_KEY", "8f5d4d4fce7f44e5bda54420591411c8"),
        "73210a56e5ae4383876090668d7bfa8d",
        "5356c24c905c44058b28f252ad633ee4",
        "3f5673d40cf540468854a69289a8f400",
        "06dbf58c093f48ff8dc364467902fa64",
        "7f999c08bf1442cfba08a8e1fd0cfd61",
    ] if k and k.strip()
]

ALPHA_VANTAGE_KEYS = [
    k.strip() for k in [
        os.environ.get("ALPHA_VANTAGE_KEY", "QOLV0110YZ1XMW3F"),
        "L8HPO9ECSCIB2JWQ",
        "WWVFS64EUE341DNK",
    ] if k and k.strip()
]

GEMINI_API_KEYS = [
    k.strip() for k in [
        os.environ.get("GEMINI_API_KEY", "AQ.Ab8RN6KAkgWImt-jXgH5LzmL1SM9rsZNShMcceP2C72IUp9eiw"),
        "AQ.Ab8RN6KvZGWI-KZg9FmyKNUhV40j-1lV5ltpQAvAuaVZNMMnXg",
        "AQ.Ab8RN6LLQA4gMK-lEukIzHMWUafiSfwu7AMRVT_HgaZ76okR4w",
        "AQ.Ab8RN6LJFMnf9zfvWRPOKipEO45YqyZBR2W1ZFWidbuJfBE23Q",
    ] if k and k.strip()
]

OPENROUTER_API_KEYS = [
    k.strip() for k in [
        os.environ.get("OPENROUTER_API_KEY", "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"),
        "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",
        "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",
    ] if k and k.strip()
]

http_session = requests.Session()
SESSION_STATE = {}


BOT_JS_CODE = r"""
(function () {
    const SERVER_URL = "https://bullet-ai-bot.onrender.com";

    try {
        ["bullet_bot_core", "bullet_mini_orb", "bullet_styles_8k", "bullet_shockwave_hud"].forEach(function (id) {
            const el = document.getElementById(id);
            if (el) el.remove();
        });

        const cfg = { time: 5, busy: false };
        let actx = null;

        function snd(t) {
            try {
                if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)();
                if (actx.state === "suspended") actx.resume();
                const n = actx.currentTime;
                const cp = actx.createDynamicsCompressor();
                cp.threshold.setValueAtTime(-6, n);
                cp.ratio.setValueAtTime(16, n);
                cp.connect(actx.destination);

                if (t === "fire") {
                    const mg = actx.createGain();
                    mg.gain.setValueAtTime(1.6, n);
                    mg.connect(cp);

                    const o1 = actx.createOscillator(), g1 = actx.createGain();
                    o1.type = "sine";
                    o1.frequency.setValueAtTime(360, n);
                    o1.frequency.exponentialRampToValueAtTime(30, n + 0.35);
                    g1.gain.setValueAtTime(0.9, n);
                    g1.gain.exponentialRampToValueAtTime(0.001, n + 0.35);
                    o1.connect(g1);
                    g1.connect(mg);
                    o1.start(n);
                    o1.stop(n + 0.35);

                    const o2 = actx.createOscillator(), g2 = actx.createGain();
                    o2.type = "sawtooth";
                    o2.frequency.setValueAtTime(2200, n);
                    o2.frequency.exponentialRampToValueAtTime(90, n + 0.25);
                    g2.gain.setValueAtTime(0.7, n);
                    g2.gain.exponentialRampToValueAtTime(0.001, n + 0.25);
                    o2.connect(g2);
                    g2.connect(mg);
                    o2.start(n);
                    o2.stop(n + 0.25);
                } else {
                    const o = actx.createOscillator(), g = actx.createGain();
                    o.type = "triangle";
                    o.frequency.setValueAtTime(1300, n);
                    o.frequency.setValueAtTime(1800, n + 0.06);
                    g.gain.setValueAtTime(0.32, n);
                    g.gain.linearRampToValueAtTime(0.01, n + 0.16);
                    o.connect(g);
                    g.connect(cp);
                    o.start(n);
                    o.stop(n + 0.16);
                }
            } catch (_) {}
        }

        function spk(t) {
            if (!window.speechSynthesis) return;
            try {
                window.speechSynthesis.cancel();
                const u = new SpeechSynthesisUtterance(t);
                u.rate = 1.12;
                window.speechSynthesis.speak(u);
            } catch (_) {}
        }

        function normalizeAssetText(raw) {
            const cleaned = String(raw || "").replace(/\s+/g, " ").trim();
            const fxMatch = cleaned.match(/\b([A-Z]{2,6}\s*\/\s*[A-Z]{2,6}(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
            if (fxMatch) return fxMatch[1].replace(/\s+/g, "").replace(/OTC/i, " OTC").trim();
            const cryptoMatch = cleaned.match(/\b((?:BTC|ETH|SOL|XRP|LTC|ADA|DOGE|BNB|AVAX|DOT|LINK|TON|TRX)(?:USDT|USD)?(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
            if (cryptoMatch) return cryptoMatch[1].replace(/\s+/g, "").replace(/OTC/i, " OTC").trim();
            const commMatch = cleaned.match(/\b((?:XAU|GOLD|XAG|SILVER|USCRUDE|USOIL|WTI)(?:\/USD)?(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/i);
            if (commMatch) return commMatch[1].replace(/\s+/g, "").replace(/OTC/i, " OTC").trim();
            return "";
        }

        function detectMarketSnapshot() {
            let asset = "";
            let payout = 85;
            try {
                const candidates = document.querySelectorAll('[class*="asset"],[class*="pair"],[class*="symbol"],[class*="market"],[data-testid*="asset"],header button,header span,header div');
                for (const el of candidates) {
                    if (el.closest("#bullet_bot_core") || el.closest("#bullet_mini_orb")) continue;
                    const txt = (el.innerText || el.textContent || "").trim();
                    if (!txt || txt.length > 35) continue;
                    const found = normalizeAssetText(txt);
                    if (found) {
                        asset = found;
                        break;
                    }
                }
                if (!asset) {
                    const m = (document.body ? document.body.innerText : "").match(/\b([A-Z]{3}\s*\/\s*[A-Z]{3}(?:\s*\(\s*OTC\s*\)|\s+OTC)?)\b/);
                    if (m) asset = m[1].replace(/\s+/g, "").replace(/OTC/i, " OTC").trim();
                }
                const bodyText = document.body ? document.body.innerText : "";
                const payoutMatch = bodyText.match(/(8\d|9\d)\s*%/);
                if (payoutMatch) payout = parseFloat(payoutMatch[1]);
            } catch (_) {}
            return { asset: asset || "EUR/USD", payout };
        }

        let lk = false;
        function clickTr(d) {
            if (lk) return false;
            lk = true;

            const selectors = d === "UP"
                ? [
                    "button.btn-call", ".btn-call", "a.btn-call", "div.btn-call",
                    "[data-action='call']", ".deal-form button.button--success",
                    "button.button--success", ".deal-button--call",
                    "#qa_trading_dealUpButton", "button[data-qa='deal-up']",
                    "button[data-test='deal-button-up']", "button.call-btn",
                    ".section-deal .btn-success", ".trading-panel .btn-up", ".order-form .btn-call"
                ]
                : [
                    "button.btn-put", ".btn-put", "a.btn-put", "div.btn-put",
                    "[data-action='put']", ".deal-form button.button--danger",
                    "button.button--danger", ".deal-button--put",
                    "#qa_trading_dealDownButton", "button[data-qa='deal-down']",
                    "button[data-test='deal-button-down']", "button.put-btn",
                    ".section-deal .btn-danger", ".trading-panel .btn-down", ".order-form .btn-put"
                ];

            let btn = null;
            for (let i = 0; i < selectors.length; i++) {
                const el = document.querySelector(selectors[i]);
                if (el && el.offsetParent !== null && !el.closest("#bullet_bot_core") && !el.closest("#bullet_mini_orb")) {
                    btn = el;
                    break;
                }
            }

            if (!btn) {
                const all = document.querySelectorAll("button,div[role='button'],a.btn");
                for (let j = 0; j < all.length; j++) {
                    const b = all[j];
                    if (b.closest("#bullet_bot_core") || b.closest("#bullet_mini_orb") || b.offsetParent === null) continue;
                    const txt = (b.innerText || b.textContent || "").trim().toLowerCase();
                    const cls = (b.className || "").toString().toLowerCase();
                    if (d === "UP" && (txt === "up" || txt === "call" || txt === "buy" || cls.indexOf("call") !== -1)) {
                        btn = b;
                        break;
                    } else if (d === "DOWN" && (txt === "down" || txt === "put" || txt === "sell" || cls.indexOf("put") !== -1)) {
                        btn = b;
                        break;
                    }
                }
            }

            if (btn) {
                const t = btn.closest("button") || btn;
                try { t.focus(); } catch (_) {}
                const r = t.getBoundingClientRect();
                const cx = r.left + r.width / 2;
                const cy = r.top + r.height / 2;
                const ev = { bubbles: true, cancelable: true, view: window, clientX: cx, clientY: cy, buttons: 1 };
                t.dispatchEvent(new PointerEvent("pointerdown", ev));
                t.dispatchEvent(new MouseEvent("mousedown", ev));
                t.dispatchEvent(new PointerEvent("pointerup", ev));
                t.dispatchEvent(new MouseEvent("mouseup", ev));
                if (typeof t.click === "function") t.click();
                setTimeout(function () { lk = false; }, 1000);
                return true;
            }

            lk = false;
            return false;
        }

        function formatModeParam(seconds) {
            return seconds === 60 ? "1m" : (seconds + "s");
        }

        function formatTimeLabel(seconds) {
            return seconds === 60 ? "1M" : (seconds + "S");
        }

        async function fetchAuthenticSignal(seconds) {
            const snap = detectMarketSnapshot();
            try {
                const controller = new AbortController();
                const tid = setTimeout(function () { controller.abort(); }, 1800);
                const modeParam = formatModeParam(seconds);
                const url = `${SERVER_URL}/signal?mode=${encodeURIComponent(modeParam)}&tf=${encodeURIComponent(modeParam)}&asset=${encodeURIComponent(snap.asset)}&payout=${encodeURIComponent(snap.payout)}&t=${Date.now()}`;
                const data = await fetch(url, { signal: controller.signal }).then(function (r) {
                    return r.ok ? r.json() : null;
                }).catch(function () { return null; });
                clearTimeout(tid);
                if (data) {
                    const sig = String(data.signal || data.direction || "").toUpperCase();
                    if (sig === "CALL" || sig === "UP") {
                        return { dir: "UP", asset: data.asset || snap.asset, conf: data.confidence || "" };
                    }
                    if (sig === "PUT" || sig === "DOWN") {
                        return { dir: "DOWN", asset: data.asset || snap.asset, conf: data.confidence || "" };
                    }
                    if (sig === "WAIT" || sig === "HOLD") {
                        return { dir: "WAIT", asset: data.asset || snap.asset, conf: "" };
                    }
                }
            } catch (_) {}
            return { dir: "WAIT", asset: snap.asset, conf: "" };
        }

        const st = document.createElement("style");
        st.id = "bullet_styles_8k";
        st.textContent =
            "@keyframes bGlowSoft{0%{box-shadow:0 0 18px rgba(0,240,255,0.28),0 0 34px rgba(120,80,255,0.16);border-color:rgba(0,240,255,0.72)}" +
            "25%{box-shadow:0 0 20px rgba(0,255,150,0.28),0 0 36px rgba(0,240,255,0.16);border-color:rgba(0,255,150,0.72)}" +
            "50%{box-shadow:0 0 20px rgba(192,80,255,0.28),0 0 36px rgba(255,170,0,0.16);border-color:rgba(192,80,255,0.72)}" +
            "75%{box-shadow:0 0 20px rgba(255,180,40,0.28),0 0 36px rgba(255,70,120,0.16);border-color:rgba(255,180,40,0.72)}" +
            "100%{box-shadow:0 0 18px rgba(0,240,255,0.28),0 0 34px rgba(120,80,255,0.16);border-color:rgba(0,240,255,0.72)}}" +
            "@keyframes bRotSlow{0%{transform:translate3d(0,0,0) rotate(0deg)}100%{transform:translate3d(0,0,0) rotate(360deg)}}" +
            "@keyframes bFlm{0%{transform:translate3d(0,0,0) scaleY(0.8);opacity:0.75}100%{transform:translate3d(0,0,0) scaleY(1.12);opacity:1}}" +
            "@keyframes bLaserSweep{0%{transform:translate3d(0,0,0);opacity:0}20%{opacity:0.85}80%{opacity:0.85}100%{transform:translate3d(0,92vh,0);opacity:0}}" +
            "@keyframes bPulseText{0%{opacity:0.75;transform:translate3d(0,0,0) scale(0.98)}100%{opacity:1;transform:translate3d(0,0,0) scale(1.03)}}" +
            "@keyframes bShockBlast{0%{transform:translate3d(-50%,-50%,0) scale(0.2);opacity:0.85}100%{transform:translate3d(-50%,-50%,0) scale(2.6);opacity:0}}" +
            "#bullet_bot_core{position:fixed;top:14%;right:14px;width:164px;border-radius:82px 82px 20px 20px;background:linear-gradient(180deg,#18140a 0%,#090d16 22%,#04060b 85%,#140d07 100%);border:2px solid rgba(0,240,255,0.72);z-index:2147483647;font-family:sans-serif;user-select:none;touch-action:none;padding:11px 9px 13px 9px;display:flex;flex-direction:column;align-items:center;box-sizing:border-box;cursor:grab;animation:bGlowSoft 11s ease-in-out infinite;will-change:transform,border-color,box-shadow}" +
            "#bullet_mini_orb{position:fixed;top:18%;right:16px;width:62px;height:62px;border-radius:50%;background:radial-gradient(circle,#ffffff 8%,#ffaa00 45%,#ff2200 92%);border:2.5px solid #fff;box-shadow:0 0 22px rgba(255,170,0,0.65),0 0 38px rgba(0,240,255,0.28);z-index:2147483647;cursor:grab;display:none;align-items:center;justify-content:center;font-size:27px;animation:bRotSlow 9s linear infinite;user-select:none;touch-action:none;will-change:transform}" +
            ".b-cone{width:42px;height:42px;border-radius:50%;background:radial-gradient(circle,#fff 10%,#ffaa00 40%,#ff2200 90%);display:flex;align-items:center;justify-content:center;animation:bRotSlow 9s linear infinite;pointer-events:none;will-change:transform}" +
            ".b-chamb{width:100%;height:74px;margin:7px 0;background:rgba(2,5,12,0.95);border:1.5px solid rgba(0,240,255,0.35);border-radius:10px;display:flex;align-items:center;justify-content:center;overflow:hidden;pointer-events:none}" +
            ".b-pill{flex:1;text-align:center;font-size:8.5px;font-weight:900;color:#9bb2d4;padding:6px 0;cursor:pointer;background:rgba(255,255,255,0.07);border-radius:6px;border:1px solid transparent;transition:background 0.2s,color 0.2s}" +
            ".b-pill.active{color:#041018;background:#ffcc00;border-color:#fff;box-shadow:0 0 10px rgba(255,204,0,0.65)}" +
            ".b-flm{width:54%;height:13px;background:linear-gradient(180deg,#ffaa00,#ff2200,transparent);border-radius:0 0 8px 8px;animation:bFlm 0.65s ease-in-out infinite alternate;margin-top:5px;pointer-events:none;will-change:transform,opacity}" +
            ".b-hud{position:fixed;inset:0;pointer-events:none;z-index:2147483640;display:none}" +
            ".b-laser-beam{position:absolute;top:2vh;left:0;width:100%;height:3px;background:linear-gradient(90deg,transparent,#00f0ff 30%,#ffffff 50%,#ffaa00 70%,transparent);box-shadow:0 0 18px #00f0ff;animation:bLaserSweep 1.2s ease-in-out infinite;will-change:transform,opacity}" +
            ".b-shock-ring{position:absolute;top:50%;left:50%;width:240px;height:240px;border-radius:50%;border:3px solid #ffcc00;animation:bShockBlast 0.9s ease-out forwards;will-change:transform,opacity}";
        document.head.appendChild(st);

        const hud = document.createElement("div");
        hud.id = "bullet_shockwave_hud";
        hud.className = "b-hud";
        hud.innerHTML = '<div class="b-laser-beam"></div><div class="b-shock-ring"></div>';
        document.body.appendChild(hud);

        const orb = document.createElement("div");
        orb.id = "bullet_mini_orb";
        orb.innerHTML = "🎯";
        document.body.appendChild(orb);

        const b = document.createElement("div");
        b.id = "bullet_bot_core";
        b.innerHTML =
            '<div style="width:100%;display:flex;justify-content:space-between;align-items:center;padding:0 2px;">' +
                '<div style="font-size:7.5px;color:#00f0ff;font-weight:900;">PRO AI</div>' +
                '<div id="b_hide" style="cursor:pointer;color:#000;font-size:8.5px;font-weight:900;padding:2px 7px;background:#ffaa00;border-radius:6px;border:1px solid #fff;">👁 HIDE</div>' +
            "</div>" +
            '<div class="b-cone"><span style="font-size:17px;">🎯</span></div>' +
            '<div style="text-align:center;margin-top:5px;pointer-events:none;">' +
                '<div style="color:#ffcc00;font-size:13px;font-weight:900;letter-spacing:2px;">BULLET</div>' +
                '<div id="b_stat" style="color:#00f0ff;font-size:7.5px;font-weight:900;">TARGET READY</div>' +
            "</div>" +
            '<div style="display:flex;width:100%;gap:4px;margin-top:7px;">' +
                '<div class="b-pill active" id="b_p5">5S</div>' +
                '<div class="b-pill" id="b_p10">10S</div>' +
                '<div class="b-pill" id="b_p1m">1M</div>' +
            "</div>" +
            '<div class="b-chamb" id="b_chamb">' +
                '<div style="color:rgba(255,170,0,0.9);font-size:8.5px;font-weight:900;letter-spacing:1px;">⚡ READY 5S</div>' +
            "</div>" +
            '<button id="b_btn" style="width:100%;background:linear-gradient(135deg,#ffaa00,#ff2a00,#880000);color:#fff;border:1.5px solid #ffdd44;border-radius:10px;padding:10px 0;font-size:11.5px;font-weight:900;letter-spacing:2px;cursor:pointer;box-shadow:0 0 18px rgba(255,60,0,0.55);text-shadow:0 0 5px #000;">🔥 SHOOT</button>' +
            '<div class="b-flm"></div>';
        document.body.appendChild(b);

        function drgAnywhere(el) {
            let isD = false, sx = 0, sy = 0, ix = 0, iy = 0;
            function s(x, y, target) {
                if (target && target.closest("#b_btn,.b-pill,#b_hide")) return;
                isD = true;
                const r = el.getBoundingClientRect();
                ix = r.left;
                iy = r.top;
                sx = x;
                sy = y;
            }
            function m(x, y, e) {
                if (!isD) return;
                if (e) e.preventDefault();
                let nx = ix + (x - sx);
                let ny = iy + (y - sy);
                nx = Math.max(5, Math.min(window.innerWidth - el.offsetWidth - 5, nx));
                ny = Math.max(5, Math.min(window.innerHeight - el.offsetHeight - 5, ny));
                el.style.left = nx + "px";
                el.style.top = ny + "px";
                el.style.right = "auto";
            }
            el.addEventListener("touchstart", function (e) { s(e.touches[0].clientX, e.touches[0].clientY, e.target); }, { passive: false });
            window.addEventListener("touchmove", function (e) { if (isD) m(e.touches[0].clientX, e.touches[0].clientY, e); }, { passive: false });
            window.addEventListener("touchend", function () { isD = false; });
            el.addEventListener("mousedown", function (e) { s(e.clientX, e.clientY, e.target); });
            window.addEventListener("mousemove", function (e) { if (isD) m(e.clientX, e.clientY); });
            window.addEventListener("mouseup", function () { isD = false; });
        }

        drgAnywhere(b);
        drgAnywhere(orb);

        document.getElementById("b_hide").onclick = function (e) {
            e.stopPropagation();
            b.style.display = "none";
            orb.style.display = "flex";
            orb.style.left = b.style.left || "auto";
            orb.style.top = b.style.top || "18%";
            spk("Bullet hidden");
        };

        orb.onclick = function () {
            orb.style.display = "none";
            b.style.display = "flex";
            b.style.left = orb.style.left || "auto";
            b.style.top = orb.style.top || "14%";
            spk("Bullet restored");
        };

        function setPill(sec, btn) {
            if (cfg.busy) return;
            [document.getElementById("b_p5"), document.getElementById("b_p10"), document.getElementById("b_p1m")].forEach(function (p) {
                p.classList.remove("active");
            });
            btn.classList.add("active");
            cfg.time = sec;
            const lbl = formatTimeLabel(sec);
            document.getElementById("b_stat").innerText = lbl + " CALIBER";
            document.getElementById("b_chamb").innerHTML =
                '<div style="color:rgba(255,170,0,0.9);font-size:8.5px;font-weight:900;letter-spacing:1px;">⚡ READY ' + lbl + '</div>';
            snd("lock");
        }

        document.getElementById("b_p5").onclick = function () { setPill(5, this); };
        document.getElementById("b_p10").onclick = function () { setPill(10, this); };
        document.getElementById("b_p1m").onclick = function () { setPill(60, this); };

        document.getElementById("b_btn").onclick = function () {
            if (cfg.busy) return;
            cfg.busy = true;
            const btn = this;
            const lbl = formatTimeLabel(cfg.time);
            btn.style.opacity = "0.5";
            btn.innerText = "SCANNING...";
            hud.style.display = "block";

            const ch = document.getElementById("b_chamb");
            ch.innerHTML =
                '<span style="color:#00f0ff;font-size:9px;font-weight:900;letter-spacing:1px;animation:bPulseText 0.8s ease-in-out infinite alternate;">⚡ IND SCAN ' + lbl + '...</span>';

            const signalPromise = fetchAuthenticSignal(cfg.time);

            setTimeout(async function () {
                hud.style.display = "none";
                const res = await signalPromise;
                const dir = res.dir;
                const stLabel = document.getElementById("b_stat");

                if (dir !== "UP" && dir !== "DOWN") {
                    ch.innerHTML =
                        '<div style="text-align:center;color:#ffcc00;font-weight:900;font-size:10px;letter-spacing:1px;">NO CLEAR EDGE<br><span style="font-size:7.5px;color:#9bb2d4;">WAIT</span></div>';
                    stLabel.style.color = "#ffcc00";
                    stLabel.innerText = "SAFE HOLD";
                    spk("Hold position");
                    setTimeout(function () {
                        stLabel.innerText = lbl + " READY";
                        stLabel.style.color = "#00f0ff";
                        btn.style.opacity = "1";
                        btn.innerText = "🔥 SHOOT";
                        cfg.busy = false;
                    }, 1200);
                    return;
                }

                const isUp = dir === "UP";
                const col = isUp ? "#00ffaa" : "#ff1e56";
                snd("fire");

                const h = isUp ? 34 : 30;
                const w = 6;
                ch.innerHTML =
                    '<div style="display:flex;align-items:center;gap:9px;color:' + col + ';">' +
                        '<div style="display:flex;flex-direction:column;align-items:center;">' +
                            '<div style="width:2px;height:' + w + 'px;background:' + col + ';"></div>' +
                            '<div style="width:15px;height:' + h + 'px;background:' + col + ';border-radius:3px;box-shadow:0 0 14px ' + col + ';"></div>' +
                            '<div style="width:2px;height:' + w + 'px;background:' + col + ';"></div>' +
                        "</div>" +
                        "<div>" +
                            '<div style="color:' + col + ';font-weight:900;font-size:14px;letter-spacing:1.2px;">' + dir + "</div>" +
                            '<div style="color:#ffcc00;font-size:7.5px;font-weight:bold;">' + lbl + (res.conf ? " • " + res.conf + "%" : " HIT") + "</div>" +
                        "</div>" +
                    "</div>";

                clickTr(dir);
                spk(isUp ? "Call confirmed" : "Put confirmed");

                let rem = cfg.time;
                stLabel.style.color = col;
                stLabel.innerText = rem + "S RUNNING";

                const cd = setInterval(function () {
                    rem--;
                    if (rem <= 0) {
                        clearInterval(cd);
                        stLabel.innerText = lbl + " READY";
                        stLabel.style.color = "#00f0ff";
                        btn.style.opacity = "1";
                        btn.innerText = "🔥 SHOOT";
                        cfg.busy = false;
                    } else {
                        stLabel.innerText = rem + "S RUNNING";
                    }
                }, 1000);
            }, 1950);
        };

        spk("Bullet Ready");
    } catch (e) {
        alert("Error: " + e.message);
    }
})();
"""


class APIPoolManager:
    def __init__(self, keys: list):
        self.keys = keys if keys else [""]
        self.index = 0

    def ordered_keys(self) -> list:
        total = len(self.keys)
        return [self.keys[(self.index + i) % total] for i in range(total)]

    def mark_active(self, key: str):
        if key in self.keys:
            self.index = self.keys.index(key)


groq_pool = APIPoolManager(GROQ_API_KEYS)
finnhub_pool = APIPoolManager(FINNHUB_API_KEYS)
twelvedata_pool = APIPoolManager(TWELVE_DATA_KEYS)
alphavantage_pool = APIPoolManager(ALPHA_VANTAGE_KEYS)
gemini_pool = APIPoolManager(GEMINI_API_KEYS)
openrouter_pool = APIPoolManager(OPENROUTER_API_KEYS)


class AllMarketResolver:
    CRYPTO_MAP = {
        "BTC": ("BTC/USD", "BTCUSDT"),
        "ETH": ("ETH/USD", "ETHUSDT"),
        "SOL": ("SOL/USD", "SOLUSDT"),
        "XRP": ("XRP/USD", "XRPUSDT"),
        "LTC": ("LTC/USD", "LTCUSDT"),
        "ADA": ("ADA/USD", "ADAUSDT"),
        "DOGE": ("DOGE/USD", "DOGEUSDT"),
        "BNB": ("BNB/USD", "BNBUSDT"),
        "AVAX": ("AVAX/USD", "AVAXUSDT"),
        "DOT": ("DOT/USD", "DOTUSDT"),
        "LINK": ("LINK/USD", "LINKUSDT"),
        "TON": ("TON/USD", "TONUSDT"),
        "TRX": ("TRX/USD", "TRXUSDT"),
    }
    COMMODITY_MAP = {
        "XAU": "XAU/USD",
        "GOLD": "XAU/USD",
        "XAG": "XAG/USD",
        "SILVER": "XAG/USD",
        "USCRUDE": "WTI/USD",
        "USOIL": "WTI/USD",
        "WTI": "WTI/USD",
    }

    @classmethod
    def resolve(cls, asset: str, payout: float = 85.0) -> dict:
        raw = (asset or "EUR/USD").strip()
        upper = raw.upper()
        cleaned = re.sub(r"\(\s*OTC\s*\)|\bOTC\b", "", upper).replace("-", "/").strip()
        cleaned = re.sub(r"\s+", "", cleaned)

        if "OTC" in upper:
            category = "OTC"
        elif any(re.search(rf"\b{k}", cleaned) for k in cls.CRYPTO_MAP):
            category = "CRYPTO"
        elif any(re.search(rf"\b{k}", cleaned) for k in cls.COMMODITY_MAP):
            category = "COMMODITY"
        else:
            category = "REAL"

        for k, (sym, b_pair) in cls.CRYPTO_MAP.items():
            if cleaned == k or cleaned == f"{k}USD" or cleaned == f"{k}USDT" or cleaned == f"{k}/USD" or cleaned == f"{k}/USDT":
                return {
                    "raw": raw,
                    "symbol": sym,
                    "binance_pair": b_pair,
                    "base": k,
                    "quote": "USD",
                    "category": category,
                    "payout": payout,
                }

        for k, sym in cls.COMMODITY_MAP.items():
            if cleaned == k or cleaned == f"{k}/USD" or cleaned == f"{k}USD":
                base_sym = "XAU" if k == "GOLD" else ("XAG" if k == "SILVER" else ("WTI" if k in ("USCRUDE", "USOIL") else k))
                return {
                    "raw": raw,
                    "symbol": sym,
                    "binance_pair": None,
                    "base": base_sym,
                    "quote": "USD",
                    "category": category,
                    "payout": payout,
                }

        if "/" in cleaned:
            parts = [p.strip() for p in cleaned.split("/") if p.strip()]
            if len(parts) == 2:
                base, quote = parts[0], parts[1]
                symbol = f"{base}/USD" if quote in ("BDT", "USDT") else f"{base}/{quote}"
                return {
                    "raw": raw,
                    "symbol": symbol,
                    "binance_pair": None,
                    "base": base,
                    "quote": quote,
                    "category": category,
                    "payout": payout,
                }

        if len(cleaned) == 6 and cleaned.isalpha():
            base, quote = cleaned[:3], cleaned[3:]
            return {
                "raw": raw,
                "symbol": f"{base}/{quote}",
                "binance_pair": None,
                "base": base,
                "quote": quote,
                "category": category,
                "payout": payout,
            }

        return {
            "raw": raw,
            "symbol": "EUR/USD",
            "binance_pair": None,
            "base": "EUR",
            "quote": "USD",
            "category": category,
            "payout": payout,
        }


class LiveMarketTechnicalEngine:
    @staticmethod
    def _calc_ema_series(values: list, period: int) -> list:
        if not values:
            return []
        k = 2.0 / (period + 1)
        series = [values[0]]
        for v in values[1:]:
            series.append(v * k + series[-1] * (1.0 - k))
        return series

    @staticmethod
    def _calc_rsi(closes: list, period: int = 14) -> float:
        if len(closes) < period + 1:
            return 50.0
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i - 1]
            gains.append(max(0.0, diff))
            losses.append(max(0.0, -diff))
        avg_g = sum(gains[:period]) / period
        avg_l = sum(losses[:period]) / period
        for i in range(period, len(gains)):
            avg_g = (avg_g * (period - 1) + gains[i]) / period
            avg_l = (avg_l * (period - 1) + losses[i]) / period
        if avg_l == 0.0:
            return 72.0 if avg_g > 0.0 else 50.0
        rs = avg_g / avg_l
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    @staticmethod
    def _calc_bollinger(closes: list, period: int = 20, mult: float = 2.0) -> tuple:
        window = closes[-period:] if len(closes) >= period else closes
        mean = sum(window) / len(window)
        var = sum((x - mean) ** 2 for x in window) / len(window)
        std = math.sqrt(var)
        return (mean - mult * std, mean, mean + mult * std)

    @staticmethod
    def _calc_macd(closes: list) -> tuple:
        ema12 = LiveMarketTechnicalEngine._calc_ema_series(closes, 12)
        ema26 = LiveMarketTechnicalEngine._calc_ema_series(closes, 26)
        n = min(len(ema12), len(ema26))
        macd_line = [ema12[i] - ema26[i] for i in range(-n, 0)]
        signal_line = LiveMarketTechnicalEngine._calc_ema_series(macd_line, 9)
        hist = macd_line[-1] - signal_line[-1] if macd_line and signal_line else 0.0
        return (macd_line[-1] if macd_line else 0.0, signal_line[-1] if signal_line else 0.0, hist)

    @staticmethod
    def _calc_atr_adx(candles: list, period: int = 14) -> tuple:
        trs = []
        plus_dm = []
        minus_dm = []
        for i in range(1, len(candles)):
            cur = candles[i]
            prev = candles[i - 1]
            tr = max(
                cur["high"] - cur["low"],
                abs(cur["high"] - prev["close"]),
                abs(cur["low"] - prev["close"]),
            )
            up_move = cur["high"] - prev["high"]
            down_move = prev["low"] - cur["low"]
            pdm = up_move if (up_move > down_move and up_move > 0) else 0.0
            mdm = down_move if (down_move > up_move and down_move > 0) else 0.0
            trs.append(tr)
            plus_dm.append(pdm)
            minus_dm.append(mdm)

        use_n = min(period, len(trs))
        if use_n == 0:
            return (1e-6, 15.0)
        atr = sum(trs[-use_n:]) / use_n
        sm_plus = sum(plus_dm[-use_n:]) / use_n
        sm_minus = sum(minus_dm[-use_n:]) / use_n
        denom = max(1e-12, atr)
        plus_di = (sm_plus / denom) * 100.0
        minus_di = (sm_minus / denom) * 100.0
        di_sum = max(1e-12, plus_di + minus_di)
        dx = abs(plus_di - minus_di) / di_sum * 100.0
        return (max(1e-9, atr), round(min(60.0, dx), 1))

    @classmethod
    def _analyze_candles(cls, candles: list, source: str) -> dict:
        if not candles or len(candles) < 15:
            return {"valid": False}

        closes = [c["close"] for c in candles]
        last = candles[-1]
        prev = candles[-2]

        ema5_s = cls._calc_ema_series(closes, 5)
        ema14_s = cls._calc_ema_series(closes, 14)
        ema21_s = cls._calc_ema_series(closes, 21)

        ema5 = ema5_s[-1]
        ema14 = ema14_s[-1]
        ema21 = ema21_s[-1]
        rsi = cls._calc_rsi(closes, 14)
        bb_lower, bb_mid, bb_upper = cls._calc_bollinger(closes, 20, 2.0)
        macd_val, macd_sig, macd_hist = cls._calc_macd(closes)
        atr, adx = cls._calc_atr_adx(candles, 14)

        call_pts = 0.0
        put_pts = 0.0

        # 1. Multi-EMA Trend Alignment (EMA 5 / 14 / 21)
        if ema5 > ema14 and ema14 >= ema21:
            call_pts += 25.0
        elif ema5 > ema14:
            call_pts += 15.0
        if ema5 < ema14 and ema14 <= ema21:
            put_pts += 25.0
        elif ema5 < ema14:
            put_pts += 15.0

        # 2. RSI Momentum & Reversal Zone
        if 34.0 <= rsi <= 68.0 and closes[-1] >= prev["close"]:
            call_pts += 20.0
        elif rsi < 32.0 and last["close"] > last["open"]:
            call_pts += 18.0
        if 32.0 <= rsi <= 66.0 and closes[-1] <= prev["close"]:
            put_pts += 20.0
        elif rsi > 68.0 and last["close"] < last["open"]:
            put_pts += 18.0

        # 3. MACD Histogram & Crossover
        if macd_hist > 0 or macd_val > macd_sig:
            call_pts += 20.0
        if macd_hist < 0 or macd_val < macd_sig:
            put_pts += 20.0

        # 4. Bollinger Band Position & Candle Body Confirmation
        body = last["close"] - last["open"]
        if closes[-1] <= bb_lower * 1.001 and body > 0:
            call_pts += 15.0
        elif closes[-1] >= bb_mid and body > 0:
            call_pts += 10.0

        if closes[-1] >= bb_upper * 0.999 and body < 0:
            put_pts += 15.0
        elif closes[-1] <= bb_mid and body < 0:
            put_pts += 10.0

        # 5. ADX Trend Strength Bonus
        if adx >= 18.0:
            if call_pts >= put_pts:
                call_pts += 10.0
            else:
                put_pts += 10.0

        if call_pts > put_pts and call_pts >= 40.0:
            signal = "CALL"
            score = min(94.0, 55.0 + call_pts * 0.42)
            ema_bias = "UP"
        elif put_pts > call_pts and put_pts >= 40.0:
            signal = "PUT"
            score = min(94.0, 55.0 + put_pts * 0.42)
            ema_bias = "DOWN"
        else:
            return {"valid": False}

        return {
            "valid": True,
            "signal": signal,
            "rsi": rsi,
            "adx": max(16.0, adx),
            "macd_hist": round(macd_hist, 6),
            "ema_bias": ema_bias,
            "score": round(score, 1),
            "source": source,
        }

    @staticmethod
    def fetch_binance_candles(binance_pair: str, interval: str = "1m") -> list:
        try:
            url = f"{BINANCE_REST_API}?symbol={binance_pair}&interval={interval}&limit=35"
            resp = http_session.get(url, timeout=1.3)
            if resp.status_code == 200:
                rows = resp.json()
                if isinstance(rows, list) and len(rows) >= 15:
                    return [
                        {
                            "open": float(r[1]),
                            "high": float(r[2]),
                            "low": float(r[3]),
                            "close": float(r[4]),
                        }
                        for r in rows
                    ]
        except Exception:
            pass
        return []

    @staticmethod
    def fetch_twelvedata_candles(symbol: str, interval: str = "1min") -> list:
        for api_key in twelvedata_pool.ordered_keys():
            if not api_key:
                continue
            try:
                url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval={interval}&outputsize=35&apikey={api_key}"
                resp = http_session.get(url, timeout=1.3)
                if resp.status_code == 200:
                    data = resp.json()
                    vals = data.get("values")
                    if isinstance(vals, list) and len(vals) >= 15:
                        twelvedata_pool.mark_active(api_key)
                        return [
                            {
                                "open": float(v["open"]),
                                "high": float(v["high"]),
                                "low": float(v["low"]),
                                "close": float(v["close"]),
                            }
                            for v in reversed(vals)
                        ]
            except Exception:
                continue
        return []

    @staticmethod
    def fetch_alphavantage_fx(base: str, quote: str) -> list:
        pair_quote = "USD" if quote in ("BDT", "USDT") else quote
        for key in alphavantage_pool.ordered_keys():
            if not key:
                continue
            try:
                url = f"https://www.alphavantage.co/query?function=FX_INTRADAY&from_symbol={base}&to_symbol={pair_quote}&interval=1min&apikey={key}"
                resp = http_session.get(url, timeout=1.3)
                if resp.status_code == 200:
                    series = resp.json().get("Time Series FX (1min)")
                    if isinstance(series, dict) and len(series) >= 15:
                        alphavantage_pool.mark_active(key)
                        ordered = sorted(series.items())[-35:]
                        return [
                            {
                                "open": float(v["1. open"]),
                                "high": float(v["2. high"]),
                                "low": float(v["3. low"]),
                                "close": float(v["4. close"]),
                            }
                            for _, v in ordered
                        ]
            except Exception:
                continue
        return []

    @classmethod
    def get_live_market_analysis(cls, resolved: dict, mode: str) -> dict:
        interval = "1min"
        if resolved.get("binance_pair"):
            candles = cls.fetch_binance_candles(resolved["binance_pair"], "1m")
            res = cls._analyze_candles(candles, "Binance-EMA/RSI/MACD/BB")
            if res.get("valid"):
                return res

        td_candles = cls.fetch_twelvedata_candles(resolved["symbol"], interval)
        res = cls._analyze_candles(td_candles, "TwelveData-EMA/RSI/MACD/BB")
        if res.get("valid"):
            return res

        av_candles = cls.fetch_alphavantage_fx(resolved["base"], resolved["quote"])
        res = cls._analyze_candles(av_candles, "AlphaVantage-EMA/RSI/MACD/BB")
        if res.get("valid"):
            return res

        return {"valid": False}


class NewsAndAIVerifier:
    @staticmethod
    def is_news_safe(currency: str) -> bool:
        now_time = datetime.utcnow() + timedelta(hours=TIMEZONE_OFFSET)
        for token in finnhub_pool.ordered_keys():
            if not token:
                continue
            try:
                url = f"https://finnhub.io/api/v1/calendar/economic?token={token}"
                resp = http_session.get(url, timeout=0.8)
                if resp.status_code == 200:
                    finnhub_pool.mark_active(token)
                    events = resp.json().get("economicCalendar", [])
                    for ev in events:
                        if currency.upper() in str(ev.get("currency", "")).upper():
                            impact = str(ev.get("impact", "")).lower()
                            if "high" in impact or "3" in impact:
                                t_str = str(ev.get("time", "")).replace("Z", "+00:00")
                                if t_str:
                                    ev_dt = datetime.fromisoformat(t_str) + timedelta(hours=TIMEZONE_OFFSET)
                                    if abs((ev_dt.replace(tzinfo=None) - now_time).total_seconds()) < 900:
                                        return False
                    return True
            except Exception:
                continue
        return True

    @staticmethod
    def verify_with_ai(context_str: str, candidate_sig: str) -> str:
        prompt = f"Binary setup candidate={candidate_sig}. {context_str}. Reply strictly CALL or PUT."
        for key in groq_pool.ordered_keys():
            if not key:
                continue
            try:
                resp = http_session.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": "llama-3.3-70b-versatile",
                        "temperature": 0.1,
                        "max_tokens": 8,
                        "messages": [
                            {"role": "system", "content": "Reply strictly CALL or PUT based on market direction."},
                            {"role": "user", "content": prompt},
                        ],
                    },
                    timeout=0.9,
                )
                if resp.status_code == 200:
                    groq_pool.mark_active(key)
                    ans = resp.json()["choices"][0]["message"]["content"].strip().upper()
                    if "PUT" in ans or "DOWN" in ans:
                        return "PUT"
                    if "CALL" in ans or "UP" in ans:
                        return "CALL"
            except Exception:
                continue

        for g_key in gemini_pool.ordered_keys():
            if not g_key:
                continue
            try:
                g_resp = http_session.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={g_key}",
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                    timeout=0.9,
                )
                if g_resp.status_code == 200:
                    gemini_pool.mark_active(g_key)
                    txt = str(g_resp.json()).upper()
                    if "PUT" in txt or "DOWN" in txt:
                        return "PUT"
                    if "CALL" in txt or "UP" in txt:
                        return "CALL"
            except Exception:
                continue

        for or_key in openrouter_pool.ordered_keys():
            if not or_key:
                continue
            try:
                or_resp = http_session.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {or_key}", "Content-Type": "application/json"},
                    json={
                        "model": "meta-llama/llama-3.3-70b-instruct:free",
                        "max_tokens": 8,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                    timeout=0.9,
                )
                if or_resp.status_code == 200:
                    openrouter_pool.mark_active(or_key)
                    ans = or_resp.json()["choices"][0]["message"]["content"].strip().upper()
                    if "PUT" in ans or "DOWN" in ans:
                        return "PUT"
                    if "CALL" in ans or "UP" in ans:
                        return "CALL"
            except Exception:
                continue

        return candidate_sig


def _balance_signal_side(session_key: str, proposed_sig: str) -> str:
    st = SESSION_STATE.setdefault(session_key, {"last_sig": None, "streak": 0})
    final_sig = proposed_sig
    if st["last_sig"] == proposed_sig and st["streak"] >= MAX_CONSECUTIVE_SAME_SIDE:
        final_sig = "PUT" if proposed_sig == "CALL" else "CALL"

    if st["last_sig"] == final_sig:
        st["streak"] += 1
    else:
        st["last_sig"] = final_sig
        st["streak"] = 1
    return final_sig


def _ping_quantex_health():
    if not QUANTEX_API_BASE_URL or not QUANTEX_BOT_PRO_LIVE_KEY:
        return
    try:
        http_session.get(
            f"{QUANTEX_API_BASE_URL}/health",
            headers={"Authorization": f"Bearer {QUANTEX_BOT_PRO_LIVE_KEY}"},
            timeout=0.5,
        )
    except Exception:
        pass


@app.route("/")
def home():
    return f"BULLET AI BOT Engine Running Successfully on {RENDER_SERVER_URL}"


@app.route("/ping")
def ping():
    return "OK", 200


@app.route("/verify", methods=["POST", "OPTIONS"])
def verify_key():
    if request.method == "OPTIONS":
        resp = make_response("", 204)
        resp.headers.add("Access-Control-Allow-Origin", "*")
        resp.headers.add("Access-Control-Allow-Headers", "Content-Type")
        resp.headers.add("Access-Control-Allow-Methods", "POST, OPTIONS")
        return resp

    data = request.get_json(silent=True) or {}
    key = str(data.get("key") or data.get("accessKey") or "").strip()
    valid = bool(key and key == BOT_ACCESS_KEY)
    resp = jsonify({
        "valid": valid,
        "ok": valid,
        "bot": "BULLET AI BOT",
        "message": "Verified Successfully!" if valid else "Incorrect Password! Try again."
    })
    resp.headers.add("Access-Control-Allow-Origin", "*")
    return resp, (200 if valid else 401)


@app.route("/signal")
def get_signal():
    mode = request.args.get("mode", "5s")
    raw_asset = request.args.get("asset", "EUR/USD")
    payout = float(request.args.get("payout", "85") or "85")
    session_key = f"{raw_asset}|{mode}"

    resolved = AllMarketResolver.resolve(raw_asset, payout)
    analysis = LiveMarketTechnicalEngine.get_live_market_analysis(resolved, mode)

    if not analysis.get("valid"):
        res = jsonify({
            "bot": "BULLET AI BOT",
            "mode": mode,
            "asset": resolved["raw"],
            "market_type": resolved["category"],
            "signal": "WAIT",
            "direction": "WAIT",
            "confidence": 0,
            "reason": "Insufficient live candle confluence",
            "status": "HOLD_WAIT"
        })
        res.headers.add("Access-Control-Allow-Origin", "*")
        return res

    candidate_sig = analysis["signal"]
    rsi = analysis["rsi"]
    adx = analysis["adx"]
    ema_bias = analysis["ema_bias"]

    ctx_str = f"Asset={resolved['raw']} ({resolved['category']}), RSI={rsi}, ADX={adx}, EMA={ema_bias}, Feed={analysis['source']}"
    ai_sig = NewsAndAIVerifier.verify_with_ai(ctx_str, candidate_sig)
    balanced_sig = _balance_signal_side(session_key, ai_sig)

    _ping_quantex_health()
    conf = int(min(94, max(76, round(max(analysis.get("score", 76.0), MIN_CONFLUENCE_SCORE)))))
    res = jsonify({
        "bot": "BULLET AI BOT",
        "mode": mode,
        "asset": resolved["raw"],
        "market_type": resolved["category"],
        "signal": balanced_sig,
        "direction": "UP" if balanced_sig == "CALL" else "DOWN",
        "confidence": conf,
        "rsi": rsi,
        "adx": adx,
        "source": analysis["source"],
        "reason": f"{analysis['source']} • RSI {rsi} • ADX {adx}",
        "status": "GREEN_EXECUTE"
    })
    res.headers.add("Access-Control-Allow-Origin", "*")
    return res


@app.route("/bot.js")
@app.route("/bookmarklet.js")
def bot_script():
    resp = make_response(BOT_JS_CODE)
    resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
    resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    resp.headers["Pragma"] = "no-cache"
    resp.headers["Expires"] = "0"
    resp.headers["Access-Control-Allow-Origin"] = "*"
    return resp


def start_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)


if __name__ == "__main__":
    start_server()
