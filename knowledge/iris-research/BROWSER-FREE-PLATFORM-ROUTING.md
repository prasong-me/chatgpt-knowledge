# Browser Use — แผนที่ Browser Automation หลายแพลตฟอร์มและทางใช้ฟรี

ตรวจแหล่งทางการวันที่ 29 ธ.ค. 2026. แยก **ตัวควบคุมเบราว์เซอร์ / Browser engine / Remote runtime / ตัวประมวลผล AI / บัญชีและข้อมูล** ออกจากกัน. Free plan, free credit และ open-source ไม่ใช่ความหมายเดียวกัน; ค่าเครื่อง, model API, network, proxy หรือ overage อาจอยู่คนละส่วน. ยังไม่ได้สมัครหรือซื้อบริการใด ๆ.

## 1. ของที่มีอยู่แล้ว / browser connector

| เครื่องมือ | ขอบเขตจริง |
| --- | --- |
| Dot Cloud Browser | Host-managed interactive browser อยู่ใน session ของผู้ใช้; ใช้กับเว็บไซต์ตามสิทธิ์ที่มี. ทำงานจริงได้แล้ว แต่ Chrome Web Store ปิด Add to Chrome ใน browser นี้; ไม่อ้างว่าสามารถติดตั้งทุก extension หรือควบคุม Safari iPhone. |
| [Opera Browser Connector](https://blogs.opera.com/news/2026/12/connecting-chatgpt-and-claude-to-opera-7-ways-to-help-your-everyday-browsing/) | Plugin directory ยืนยันติดตั้งแล้ว: list-tabs/read content/screenshots/navigate และ history/close ตาม permission. ต้องมี Opera desktop ที่เชื่อมบัญชีและอนุญาต; iPhone ChatGPT ไม่เท่ากับควบคุม Safari/Opera iOS. |
| [TinyFish](https://www.tinyfish.ai/search) | Plugin ติดตั้งแล้วและมี Search/Fetch, agent automation, profile, monitoring แยกกัน. [Search](https://www.tinyfish.ai/search) และ [Fetch](https://www.tinyfish.ai/fetch) มี free limits ตามแผน; [Agent](https://www.tinyfish.ai/agent) เป็น metered service จึงไม่ใช้แทนงานอ่านแบบฟรีโดยพลการ. |
| Browser Use และ BrowserAct | Environment discovery มี plugin/skills ทั้งสอง; การมี skill ไม่พิสูจน์ว่า remote runtime หรือ API account authenticated. ใช้เอกสาร/แหล่ง source เพื่อดูข้อมูลก่อน. |

## 2. Cloud browser ที่มี quota ฟรีหมุนเวียน (ไม่ใช่ไม่จำกัด)

| ค่าย | สิทธิ์ที่เผยแพร่ | ชนิดและเงื่อนไข |
| --- | --- | --- |
| [Cloudflare Browser Run](https://developers.cloudflare.com/browser-run/pricing/) | Workers Free 10 นาที/วัน, 3 concurrent browsers | Quick Actions และ browser sessions (CDP/Playwright/Puppeteer/custom scripts); เหมาะอ่าน/render เว็บที่อนุญาตและ task สั้น. Quota เป็นรายวัน. |
| [Browserless](https://docs.browserless.io/overview/unit-consumption) | 1,000 units/เดือน, ประมาณ 8 ชม. ของ browser time ถ้าไม่ใช้ add-ons; 2 concurrent ตาม pricing | Chrome/Firefox/WebKit/REST/MCP; 1 unit/30 วินาที; บริการเสริมกิน balance, เมื่อ Free หมดจะปฏิเสธคำขอ. |
| [Browserbase](https://docs.browserbase.com/account/billing/plans) | 1 ชม./เดือน, 3 concurrent, 15 นาที/session; Search/Fetch อย่างละ 1,000 calls/เดือน | Managed browser, Stagehand, API แยก; ฟรี proxy 0 GB. Agent model/token หรือ feature อื่นมี billing แยก; ตรวจ quota ก่อนใช้ Agent. |
| [Kernel](https://www.kernel.sh/pricing) | $5 usage credit/เดือน, 5 concurrent browsers, live view | Managed sessions/profile, storage และ compute แบบคิด usage; แผน $0 + usage จึงต้องตรวจ balance และ cap ก่อนรันจริง. Custom extension เงื่อนไขแยกตามแผน. ไม่ถือว่าติดตั้ง Chrome Pass ได้. |
| [Apify](https://apify.com/pricing) | $5 usage credit/เดือน (renew monthly) | Actor platform; เลือก actor/read tool ตาม source; เมื่อ free หมดให้รอรอบใหม่หรือ upgrade ด้วยผู้ใช้อนุญาต. Actor, proxy, compute อาจหักเครดิตต่างกัน. |
| [BrowserCat](https://www.browsercat.com/pricing) | 1,000 credits/เดือน, 1 credit ต่อ 30 วินาที WebSocket หรือ 1 successful utility request | Hobby plan มี **overage $0.0025/credit** โดยค่าใช้เกินอาจถูกเรียกเก็บ; ไม่เปิด payment/เกินเครดิต. |
| [Airtop FAQ](https://www.airtop.ai/help/guides/FAQ) • [Pricing](https://www.airtop.ai/pricing) | FAQ ระบุ 1,000 Free credits/เดือน; pricing มี 10,000 signup bonus/7-day trial แยก | ข้อมูลแผนสองส่วนอาจเปลี่ยน; ต้องยืนยัน Free entitlement ใน official plan/account ก่อนใช้งาน. ไม่เปิด trial หรือโอน profile เอง. |
| [Anchor Browser](https://anchorbrowser.io/blog/anchorbrowser-reviews-production-use-tutorial) | บทความผู้ให้บริการระบุ Free 5 credits/เดือน, 5 concurrent; ราคา/โควตาไม่มีหน้าราคา public แยกในปัจจุบัน | ถือเป็น vendor-reported ต้องยืนยันแผนจริงก่อนใช้; Anchor Browser **ไม่ใช่** Anchor shared-drive plugin ที่ติดตั้ง. |

## 3. Cloud ที่ฟรีแบบเริ่มต้น/ทดลอง หรือเครดิตครั้งเดียว

| ค่าย | สิทธิ์เริ่มต้น | จุดต่าง |
| --- | --- | --- |
| [Browser Use Cloud](https://browser-use.com/pricing) | เครดิต $1 ครั้งเดียวเมื่อสมัครตามเงื่อนไข qualifying identity | หลังจากนั้น browser $0.06/ชม. + data/model ตามจริง; เอกสารเก่าประกาศใช้ฟรีแต่เงื่อนไขเปลี่ยน. ปิด session ผ่าน API จริงจึงหยุด billing; disconnect CDP อย่างเดียวไม่เท่ากับ stop. |
| [BrowserAct](https://www.browseract.com/pricing) | 200 credits on signup + 2 Agent Builds, 2 simultaneous tasks; 5 Local Browsers ตามแผน Free | Cloud credits กับ Local CLI คนละส่วน; ไม่ยืนยัน renewal cloud; local browser ต้องมี host ที่เชื่อมจริง. |
| [Steel](https://steel.dev/pricing) | $30 ครั้งเดียว, 10 concurrent, session up to 1 hour ตาม pricing page | Managed browser usage หลังเครดิต; ไม่ใช่รายเดือนฟรี; open-source/self-host อีกทางแยก. |
| [Hyperbrowser](https://www.hyperbrowser.ai/pricing) | 5,000 credits ให้เริ่มทดลอง (browser 100 credits/ชม. จึงประมาณ 50 browser-hours เฉพาะ browser) | Agent, compute sandbox และ proxy/data แบ่งเครดิต; ไม่ยืนยัน recurring. |
| [Skyvern Cloud](https://www.skyvern.com/pricing/) | 14 วันทดลองใช้ฟรีสำหรับ Hobby/Pro; จากนั้นเลือกแผนเสียเงิน | ไม่ใช้เป็นบริการฟรีรายเดือน; [open-source AGPL-3.0 self-host](https://www.skyvern.com/products/) เป็นตัวเลือกแยก. |

## 4. Open-source ที่ไม่เสียค่าไลเซนส์ซอฟต์แวร์ (host/โมเดล/infra อาจมีต้นทุน)

| Toolchain | หน้าที่และต้นทาง |
| --- | --- |
| [Browser Use OSS (MIT)](https://github.com/browser-use/browser-use) | AI browser agent/controller; ใช้ local Chromium อย่างชัดเจนเมื่อเลือก host ที่รองรับ, model และ compute อาจมีค่าใช้จ่าย. ไม่สับสนกับ Browser Use Cloud. |
| [Playwright](https://playwright.dev/docs/browsers) + [Playwright MCP](https://github.com/microsoft/playwright-mcp) (Apache-2.0) | Deterministic browser automation/test บน Chromium, Firefox, WebKit; MCP tool discovery; ใช้ host/browser ที่ได้รับอนุญาต. Playwright WebKit emulator ไม่ใช่การรัน Safari บนอุปกรณ์ iPhone. |
| [Puppeteer](https://pptr.dev/docs/) (Apache-2.0) | JavaScript browser automation Chrome/Firefox ผ่าน CDP/BiDi; ไม่ต้อง LLM สำหรับงาน deterministic. |
| [Selenium WebDriver](https://www.selenium.dev/documentation/webdriver/) (Apache-2.0) | W3C WebDriver local/remote; browser/driver แยกจาก worker host. |
| [Stagehand OSS](https://github.com/browserbase/stagehand) (MIT) | Browser automation + AI action abstractions; local browser ได้ แต่ AI features ต้องมี model/credential ที่รองรับและอาจเสียค่าใช้จ่าย. |
| [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp) (Apache-2.0) | Chrome inspection/diagnostics and permitted actions; host Chrome and its permissions remain prerequisites. |
| [Appium XCUITest](https://appium.github.io/appium-xcuitest-driver/latest/preparation/) | Actual Apple device automation requires Mac/Xcode/SDK/device signing/provisioning/WebDriverAgent and appropriate device settings. Library no license fee does not mean device hosting/CI is free. |

## 5. iPhone จริง: Native work surfaces, not a cloud-browser substitute

- [Apple Safari iOS WebDriver](https://developer.apple.com/documentation/safari-developer-tools/ios-enabling-webdriver) requires actual paired/connected Mac, remote automation enabled in iOS Safari and the appropriate system WebDriver. A cloud Chromium or Playwright WebKit simulation does not satisfy these requirements.
- Safari/Shortcuts/Siri and Developer/SDK entry points are described separately in [IRIS-SYSTEM-NAVIGATION.md](IRIS-SYSTEM-NAVIGATION.md) with their ordered preconditions. Existing production IRIS URL [Command #actions](https://prasong-me.github.io/iris-core-runtime/command.html#actions) works on the published website; no physical iPhone Shortcut installation or execution was performed.
- Current research task: use free public documentation/connector catalog for structure discovery, deterministic browser route only when live interactive data is necessary, and provider's own authorized session for account-specific tasks. Do not migrate existing cookies/credentials or switch providers to evade access controls.

**Recommended cost-first selection for the existing work:** existing Dot Cloud/authorized Opera for existing user-account work, TinyFish Search/Fetch and public source MCP for public information, Cloudflare Browser Run or Browserless for separate short public-page API/browser tasks within their existing Free allowance, and Playwright MCP on an authorized host for deterministic browser work if needed. No additional account or paid infrastructure was created. Source authority map: [SOURCE-ROUTING.md](SOURCE-ROUTING.md).

## 6. Browser Use 1.0.12 upstream source: actual file dissection and original site

The official [Browser Use homepage](https://browser-use.com/) was opened in the browser; it distinguishes hosted browsers, hosted agents and the free open-source [Browser Harness](https://browser-use.com/browser-harness). [Release 1.0.12](https://github.com/browser-use/browser-use/releases/tag/1.0.12) points to verified commit `6cc0b70b6d20d43d41d20fd9c30e4e4888c78feb`. User-provided source archive was inspected without executing code; its 148 files were compared against the exact official Git tree's blob hashes: 148 matching, zero missing/extra/changed; ZIP CRC passed. This proves archive/source identity, not runtime installation.

Separate source drawers present in that actual release:

- `pyproject.toml` identifies Python library/CLI and pinned dependencies, including browser-harness 0.1.16; source packages split Agent, Browser, MCP, LLM, REPL, auth, tools, search and telemetry. The project requires Python 3.11+.
- `server.json` declares PyPI package browser-use 1.0.12 with stdio transport; remote Streamable HTTP endpoint `https://api.browser-use.com/v3/mcp` is separate. Not a Chrome Web Store extension or a ChatGPT cloud plugin by itself.
- Source split has six dedicated skills: browser-use, cloud, open-source, qa, remote-browser, x402. The version-specific `CLOUD.md` differentiates Cloud Infrastructure and hosted Agents. Default Browser() in this release uses hosted Cloud; choose the actual local host explicitly if that is the desired execution surface. No new browser runtime was installed or started for this inspection.
- Use [official docs catalog](https://docs.browser-use.com/llms.txt), [source repo/tag](https://github.com/browser-use/browser-use/tree/1.0.12), [pricing.md](https://browser-use.com/pricing.md) separately. The homepage live-verified $1 signup credit from eligible Google/GitHub/Microsoft/Apple signup once per person; email/password signup begins at $0, not recurring free. The free MIT harness is the existing local-source alternative; hosted browser hours/model/network are separate costs. This does not imply remote browser permission to use a logged-in session or install extensions.

## 7. Source reuse for IRIS — implementation direction (29 Dec 2026)

Use upstream open-source implementation as a source of reusable code, not as a requirement to adopt its entire product or hosted service. Start with the exact verified release tree above; identify the existing functions and their dependent files, preserve their behavior and license notices, and adapt only what the target IRIS interface requires. Prefer direct import/reuse of the upstream module where it fits; do not reimplement an already-working capability from scratch or copy unrelated cloud billing/auth, model-provider orchestration, or telemetry. Keep browser control, transport (MCP/CLI), host/runtime and IRIS state/event handling independent. Map each reused function to the existing IRIS module and its input/output contract before integrating it, and retain upstream file/commit references for future maintenance. This is the implementation direction, not a claim that any upstream component has already been integrated or deployed. Apply the same source-first method to other open-source components when their licenses and interfaces allow it.
