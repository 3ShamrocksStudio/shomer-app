"""
Reproduces what Dave actually did: tap the returning-user link FIRST, with an empty
form. The previous test filled the phone before clicking, which is why it passed
while the real flow was broken.
Updated 1 Jan 2027: signing in is a screen of its own now (#step-signin), not a mode of the sign-up
form. Everything is read from what is really on the screen.
"""
import asyncio
from playwright.async_api import async_playwright

URL = "http://127.0.0.1:8899/shomer.html"


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage",
                                          "--ignore-certificate-errors"])
        ctx = await b.new_context(ignore_https_errors=True,
                                  viewport={"width": 360, "height": 779},
                                  device_scale_factor=2, locale="he-IL",
                                  geolocation={"latitude": 32.08, "longitude": 34.78},
                                  permissions=["geolocation"])
        pg = await ctx.new_page()
        otp = []

        async def _block(route):
            otp.append(route.request.url)
            await route.abort()
        await pg.route("**/sendOTP*", _block)

        await pg.goto(URL, wait_until="load", timeout=60000)
        await pg.wait_for_timeout(3500)

        async def snap():
            return await pg.evaluate("""() => { const seen=(e)=>{ if(!e) return false; const r=e.getBoundingClientRect(); return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden'; };
                const pick=(...ids)=>ids.map((i)=>document.getElementById(i)).find(seen), tx=(e)=>e?e.textContent.trim():null;
                return { title: tx(pick('ob-h0','si-h')), cta: tx(pick('ob-cta0-t','si-cta-t')), link: tx(pick('ob-returning','si-back')),
                  nameVisible: seen(document.getElementById('ob-name')), phones: ['ob-phone','si-phone'].filter((i)=>seen(document.getElementById(i))) }; }""")

        print("1. FRESH INSTALL")
        f = await snap()
        for k, v in f.items():
            print(f"     {k:12s} {v}")
        assert f["nameVisible"] and f["phones"] == ["ob-phone"], "FAIL: a fresh install does not open on sign-up"

        print("\n2. TAP THE LINK — nothing typed yet (this is what was broken)")
        await pg.click("#ob-returning")
        await pg.wait_for_timeout(600)
        a = await snap()
        for k, v in a.items():
            print(f"     {k:12s} {v}")
        assert not a["nameVisible"], "FAIL: name field still showing in sign-in mode"
        assert "כניסה" in (a["title"] or ""), "FAIL: title did not switch to sign-in"
        assert a["phones"] == ["si-phone"], "FAIL: not exactly one phone field on the sign-in screen"

        print("\n3. TYPE PHONE, SUBMIT")
        await pg.fill("#si-phone", "0500000222")
        await pg.click("#si-submit-btn")
        await pg.wait_for_timeout(2500)
        sms = await pg.evaluate(
            """() => {
                const v=document.getElementById('ob-verify');
                if (v && v.classList.contains('on')) return 'ob-verify';
                const s0=document.getElementById('step0');
                const step0Gone = !s0 || !s0.classList.contains('active') ||
                                  getComputedStyle(s0).display==='none';
                const t=document.body.innerText||'';
                if (t.includes('אימות מספר טלפון') || t.includes('Phone Verification')) return 'sms-code-screen';
                return step0Gone ? 'left-step0' : false;
            }""")
        print(f"     verify screen open : {sms}")
        print(f"     OTP requested      : {len(otp) > 0}")
        assert sms or otp, "FAIL: the number was typed and nothing happened"

        print("\n4. RELOAD, TAP LINK TWICE — should return to sign-up")
        await pg.reload(wait_until="load"); await pg.wait_for_timeout(3000)
        await pg.click("#ob-returning"); await pg.wait_for_timeout(300)
        await pg.click("#si-back"); await pg.wait_for_timeout(300)
        bk = await snap()
        print(f"     title              : {bk['title']}")
        print(f"     nameVisible        : {bk['nameVisible']}")
        assert bk["nameVisible"] and bk["phones"] == ["ob-phone"], "FAIL: could not get back to sign-up"

        print("\n5. LANGUAGE SWITCH KEEPS THE MODE")
        await pg.evaluate("() => { obReturningUser(); setLang('en'); }")
        await pg.wait_for_timeout(400)
        en = await snap()
        print(f"     title              : {en['title']}")
        print(f"     cta                : {en['cta']}")
        print(f"     nameVisible        : {en['nameVisible']}")
        assert not en["nameVisible"] and en["phones"] == ["si-phone"], "FAIL: sign-in lost after language switch"
        assert "Sign in" in (en["title"] or "") and en["cta"] == "Sign in", "FAIL: the sign-in screen did not change language"

        print("PASS fresh install, sign-in, a number typed, back to sign-up, language change")
        print("\nALL ASSERTIONS PASSED")
        await b.close()


asyncio.run(main())
