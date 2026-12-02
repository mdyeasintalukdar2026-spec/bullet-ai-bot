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
                    mg.gain.setValueAtTime(1.8, n);
                    mg.connect(cp);

                    const o1 = actx.createOscillator(), g1 = actx.createGain();
                    o1.type = "sine";
                    o1.frequency.setValueAtTime(360, n);
                    o1.frequency.exponentialRampToValueAtTime(30, n + 0.4);
                    g1.gain.setValueAtTime(1.0, n);
                    g1.gain.exponentialRampToValueAtTime(0.001, n + 0.4);
                    o1.connect(g1);
                    g1.connect(mg);
                    o1.start(n);
                    o1.stop(n + 0.4);

                    const o2 = actx.createOscillator(), g2 = actx.createGain();
                    o2.type = "sawtooth";
                    o2.frequency.setValueAtTime(2400, n);
                    o2.frequency.exponentialRampToValueAtTime(80, n + 0.3);
                    g2.gain.setValueAtTime(0.8, n);
                    g2.gain.exponentialRampToValueAtTime(0.001, n + 0.3);
                    o2.connect(g2);
                    g2.connect(mg);
                    o2.start(n);
                    o2.stop(n + 0.3);
                } else {
                    const o = actx.createOscillator(), g = actx.createGain();
                    o.type = "triangle";
                    o.frequency.setValueAtTime(1300, n);
                    o.frequency.setValueAtTime(1800, n + 0.06);
                    g.gain.setValueAtTime(0.35, n);
                    g.gain.linearRampToValueAtTime(0.01, n + 0.18);
                    o.connect(g);
                    g.connect(cp);
                    o.start(n);
                    o.stop(n + 0.18);
                }
            } catch (_) {}
        }

        function spk(t) {
            if (!window.speechSynthesis) return;
            try {
                window.speechSynthesis.cancel();
                const u = new SpeechSynthesisUtterance(t);
                u.rate = 1.15;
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
                    if (sig === "PUT" || sig === "DOWN") {
                        return { dir: "DOWN", asset: data.asset || snap.asset, conf: data.confidence || "" };
                    }
                    return { dir: "UP", asset: data.asset || snap.asset, conf: data.confidence || "" };
                }
            } catch (_) {}
            return { dir: "UP", asset: snap.asset, conf: "" };
        }

        const st = document.createElement("style");
        st.id = "bullet_styles_8k";
        st.textContent =
            "@keyframes bGlow{" +
                "0%{box-shadow:0 0 36px rgba(255,170,0,0.85),0 0 72px rgba(255,50,0,0.45);border-color:#ffaa00}" +
                "50%{box-shadow:0 0 54px rgba(0,240,255,0.95),0 0 92px rgba(140,0,255,0.62);border-color:#00f0ff}" +
                "100%{box-shadow:0 0 36px rgba(255,170,0,0.85),0 0 72px rgba(255,50,0,0.45);border-color:#ffaa00}" +
            "}" +
            "@keyframes bRot{0%{transform:translate3d(0,0,0) rotate(0deg)}100%{transform:translate3d(0,0,0) rotate(360deg)}}" +
            "@keyframes bFlm{0%{transform:translate3d(0,0,0) scaleY(0.75);opacity:0.75}100%{transform:translate3d(0,0,0) scaleY(1.2);opacity:1}}" +
            "@keyframes bLaserSweep{0%{transform:translate3d(0,0,0);opacity:0}20%{opacity:1}80%{opacity:1}100%{transform:translate3d(0,92vh,0);opacity:0}}" +
            "@keyframes bPulseText{0%{transform:translate3d(0,0,0) scale(0.96);opacity:0.82}50%{transform:translate3d(0,0,0) scale(1.06);opacity:1}100%{transform:translate3d(0,0,0) scale(0.96);opacity:0.82}}" +
            "@keyframes bShockBlast{0%{transform:translate3d(-50%,-50%,0) scale(0.15);opacity:1}100%{transform:translate3d(-50%,-50%,0) scale(3.1);opacity:0}}" +
            "#bullet_bot_core{position:fixed;top:15%;right:15px;width:164px;border-radius:82px 82px 20px 20px;background:linear-gradient(180deg,#1c1608 0%,#080b14 20%,#030408 85%,#190f05 100%);border:2.5px solid #ffaa00;z-index:2147483647;font-family:sans-serif;user-select:none;touch-action:none;padding:11px 9px 13px 9px;display:flex;flex-direction:column;align-items:center;box-sizing:border-box;cursor:grab;animation:bGlow 5.5s infinite alternate;will-change:transform,border-color,box-shadow}" +
            "#bullet_mini_orb{position:fixed;top:20%;right:15px;width:62px;height:62px;border-radius:50%;background:radial-gradient(circle,#ffffff 10%,#ffaa00 45%,#ff2200 90%);border:2.5px solid #fff;box-shadow:0 0 34px #ffaa00,0 0 68px #ff3300;z-index:2147483647;cursor:grab;display:none;align-items:center;justify-content:center;font-size:27px;animation:bRot 4.5s infinite linear;user-select:none;touch-action:none;will-change:transform}" +
            ".b-cone{width:42px;height:42px;border-radius:50%;background:radial-gradient(circle,#fff 10%,#ffaa00 40%,#ff2200 90%);display:flex;align-items:center;justify-content:center;animation:bRot 5s infinite linear;pointer-events:none;will-change:transform}" +
            ".b-chamb{width:100%;height:74px;margin:7px 0;background:rgba(2,5,12,0.95);border:1.5px solid rgba(255,170,0,0.65);border-radius:10px;display:flex;align-items:center;justify-content:center;overflow:hidden;box-shadow:0 0 18px rgba(255,170,0,0.22);pointer-events:none}" +
            ".b-pill{flex:1;text-align:center;font-size:8.5px;font-weight:900;color:#8da3c7;padding:6px 0;cursor:pointer;background:rgba(255,255,255,0.08);border-radius:6px;border:1px solid transparent}" +
            ".b-pill.active{color:#000;background:#ffcc00;border-color:#fff;box-shadow:0 0 15px rgba(255,204,0,0.95)}" +
            ".b-flm{width:54%;height:14px;background:linear-gradient(180deg,#ffaa00,#ff2200,transparent);border-radius:0 0 8px 8px;animation:bFlm 0.45s infinite alternate;margin-top:5px;pointer-events:none;will-change:transform,opacity}" +
            ".b-hud{position:fixed;inset:0;pointer-events:none;z-index:2147483640;display:none}" +
            ".b-laser-beam{position:absolute;top:2vh;left:0;width:100%;height:4px;background:linear-gradient(90deg,transparent,#00f0ff 30%,#ffffff 50%,#ffaa00 70%,transparent);box-shadow:0 0 28px #00f0ff,0 0 56px #ffaa00;animation:bLaserSweep 0.95s infinite ease-in-out;will-change:transform,opacity}" +
            ".b-shock-ring{position:absolute;top:50%;left:50%;width:280px;height:280px;border-radius:50%;border:4px solid #ffcc00;box-shadow:0 0 42px #ff3300,0 0 70px #ffaa00;animation:bShockBlast 0.75s ease-out forwards;will-change:transform,opacity}";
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
            '<div style="width:100%;display:flex;justify-content:flex-end;align-items:center;padding:0 2px;">' +
                '<div id="b_hide" style="cursor:pointer;color:#000;font-size:8.5px;font-weight:900;padding:2px 7px;background:#ffaa00;border-radius:6px;border:1px solid #fff;box-shadow:0 0 12px #ffaa00;">👁 HIDE</div>' +
            "</div>" +
            '<div class="b-cone"><span style="font-size:17px;">🎯</span></div>' +
            '<div style="text-align:center;margin-top:5px;pointer-events:none;">' +
                '<div style="color:#ffcc00;font-size:13px;font-weight:900;letter-spacing:2px;text-shadow:0 0 14px rgba(255,204,0,0.95);">BULLET</div>' +
                '<div id="b_stat" style="color:#00f0ff;font-size:7.5px;font-weight:900;">TARGET READY</div>' +
            "</div>" +
            '<div style="display:flex;width:100%;gap:4px;margin-top:7px;">' +
                '<div class="b-pill active" id="b_p5">5S</div>' +
                '<div class="b-pill" id="b_p10">10S</div>' +
                '<div class="b-pill" id="b_p1m">1M</div>' +
            "</div>" +
            '<div class="b-chamb" id="b_chamb">' +
                '<div style="color:rgba(255,170,0,0.95);font-size:8.5px;font-weight:900;letter-spacing:1px;text-shadow:0 0 10px rgba(255,170,0,0.75);">⚡ READY 5S</div>' +
            "</div>" +
            '<button id="b_btn" style="width:100%;background:linear-gradient(135deg,#ffaa00,#ff2a00,#880000);color:#fff;border:1.5px solid #ffdd44;border-radius:10px;padding:10px 0;font-size:11.5px;font-weight:900;letter-spacing:2px;cursor:pointer;box-shadow:0 0 28px rgba(255,60,0,0.88);text-shadow:0 0 5px #000;">🔥 SHOOT</button>' +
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
            orb.style.top = b.style.top || "20%";
            spk("Bullet hidden");
        };

        orb.onclick = function () {
            orb.style.display = "none";
            b.style.display = "flex";
            b.style.left = orb.style.left || "auto";
            b.style.top = orb.style.top || "15%";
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
                '<div style="color:rgba(255,170,0,0.95);font-size:8.5px;font-weight:900;letter-spacing:1px;text-shadow:0 0 10px rgba(255,170,0,0.75);">⚡ READY ' + lbl + '</div>';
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
            btn.innerText = "FIRING...";
            hud.style.display = "block";

            const ch = document.getElementById("b_chamb");
            ch.innerHTML =
                '<span style="color:#ffaa00;font-size:9.5px;font-weight:900;letter-spacing:1px;animation:bPulseText 0.4s infinite alternate;text-shadow:0 0 16px #ffaa00,0 0 32px #ff3300,0 0 46px #00f0ff;">⚡ SCANNING...</span>';

            const signalPromise = fetchAuthenticSignal(cfg.time);

            setTimeout(async function () {
                hud.style.display = "none";
                const res = await signalPromise;
                const dir = res.dir === "DOWN" ? "DOWN" : "UP";
                const stLabel = document.getElementById("b_stat");
                const isUp = dir === "UP";
                const col = isUp ? "#00ffaa" : "#ff1e56";
                snd("fire");

                const h = isUp ? 34 : 30;
                const w = 6;
                ch.innerHTML =
                    '<div style="display:flex;align-items:center;gap:10px;color:' + col + ';">' +
                        '<div style="display:flex;flex-direction:column;align-items:center;">' +
                            '<div style="width:2px;height:' + w + 'px;background:' + col + ';box-shadow:0 0 12px ' + col + ';"></div>' +
                            '<div style="width:16px;height:' + h + 'px;background:' + col + ';border-radius:3px;box-shadow:0 0 26px ' + col + ',0 0 42px ' + col + ';"></div>' +
                            '<div style="width:2px;height:' + w + 'px;background:' + col + ';box-shadow:0 0 12px ' + col + ';"></div>' +
                        "</div>" +
                        "<div>" +
                            '<div style="color:' + col + ';font-weight:900;font-size:15px;letter-spacing:1.5px;text-shadow:0 0 20px ' + col + ',0 0 36px ' + col + ';">' + dir + "</div>" +
                            '<div style="color:#ffcc00;font-size:7.5px;font-weight:bold;text-shadow:0 0 8px #ffcc00;">' + lbl + (res.conf ? " • " + res.conf + "%" : " HIT") + "</div>" +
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
