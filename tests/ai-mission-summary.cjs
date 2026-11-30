const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');
const root = path.resolve(__dirname, '..');
const output = path.join(root, 'artifacts', 'mission-summary');
const live = process.argv.includes('--live');
const task = '六旋翼配送，载重2kg，单程10公里，续航30分钟，飞行高度80米，海拔500米';
const requirements = {
  copter_type: '6:1', weight_sign: 1, total_weight: 2, hover_time: 30,
  altitude: 500, flight_distance_km: 10, flight_distance_kind: 'one_way', flight_height_m: 80,
  aero_shape: '3', aero_coef: 2.7, design_purpose: 6, battery_type: 'lipo', data_source: 9,
  reasoning_brief: '根据2kg配送载荷和单程10km任务保留六旋翼结构，并以30分钟悬停目标开始选型。'
};
const candidates = [0, 1, 2].map(i => ({
  uid: 'test-' + i, motor: { brand: 'Test', model: 'Motor ' + i, kv: 500, voltage_s: 6, max_current_a: 42, single_max_thrust_kg: 3, powertrain_unit_mass_kg: 0.3 },
  battery: { type: 'lipo', label: '6S LiPo', cells: 6, capacity_mah: 20000, nominal_voltage_v: 22.2, selected_c: 25, energy_wh: 444, estimated_mass_kg: 2.1 },
  esc: { model: '60A' }, propeller: { model: '18x6' }, aircraft: {
    total_weight_kg: 5, hover_time_min: 35 + i, frame_mm: 800,
    payload_margin_kg: 1.2, max_forward_speed_m_s: 20,
    estimated_price_cny: 6676.1 + i * 500,
    price_breakdown: { motor_set_cny: 1000, esc_set_cny: 1000, propeller_set_cny: 1000,
      battery_cny: 3676.1 + i * 500, size_factor: 1 }
  }, full_match: true
}));
(async () => {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({ executablePath: 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
    const errors = [];
    const selectionRequests = [];
    page.on('request', request => {
      if (request.url().includes('/ReCalcReq_v2.php?')) { selectionRequests.push(request.url()); }
    });
    page.on('pageerror', error => { errors.push(error.message); console.error('Browser error:', error.message); });
    if (!live) {
      const source = fs.readFileSync(path.join(root, 'js', 'uav-assistant-widget.js'), 'utf8');
      const exposed = source.replace(/\}\)\(\);\s*$/, 'window.__missionTestApi = { parseMissionDetails, inferCompletionParams, normalizeAiParams, missionSummaryHtml, buildLocalParameterOptions, requestComparisonSolution };})();');
      await page.route('**/js/uav-assistant-widget.js?*', route => route.fulfill({ contentType: 'text/javascript', body: exposed }));
      await page.route('**/js/langs.js?*', route => route.fulfill({ contentType: 'text/javascript', body: fs.readFileSync(path.join(root, 'js', 'langs.js'), 'utf8') }));
      await page.route('**/css/uav-assistant-widget.css?*', route => route.fulfill({ contentType: 'text/css', body: fs.readFileSync(path.join(root, 'css', 'uav-assistant-widget.css'), 'utf8') }));
      await page.route('**/php/SelectionV2AiParse.php', route => route.fulfill({ json: { success: true, source: 'deepseek', requirements } }));
      await page.route('**/php/ReCalcReq_v2.php?*', route => route.fulfill({ json: { success: true, candidates } }));
    }
    await page.goto('http://localhost/rflysim.com/recalc.html', { waitUntil: 'domcontentloaded' });
    await page.locator('.uav-assistant-textarea').waitFor();
    if (!live) {
      const checks = await page.evaluate(task => {
        const api = window.__missionTestApi;
        const p = api.inferCompletionParams(task).params;
        const minimal = api.normalizeAiParams({ flight_distance_km: '12km', flight_height_m: -10 }, p);
        const ai = Object.assign({}, p, { __parse_source: 'deepseek', reasoning_brief: '<img src=x onerror=alert(1)>' });
        const local = Object.assign({}, p, { __parse_source: 'local_rule' });
        return {
          p, short: api.parseMissionDetails('飞行距离50米'),
          onlyHeight: api.parseMissionDetails('巡检高度80米，海拔高度500米'),
          onlySpeed: api.parseMissionDetails('配送速度10米每秒，速度20km/h'),
          delivery: api.inferCompletionParams('配送10公里').params,
          invalid: !('flight_distance_km' in minimal) && !('flight_height_m' in minimal),
          ai: api.missionSummaryHtml(ai, task), local: api.missionSummaryHtml(local, task),
          profiles: api.buildLocalParameterOptions(p).map(x => ({ id: x.option_id, distance: x.flight_distance_km }))
        };
      }, task);
      assert.equal(checks.p.flight_distance_km, 10);
      assert.equal(checks.p.total_weight, 2);
      assert.equal(checks.p.altitude, 500);
      assert.equal(checks.p.flight_height_m, 80);
      assert.equal(checks.short.flight_distance_km, 0.05);
      assert.equal(checks.onlyHeight.flight_distance_km, undefined);
      assert.equal(checks.onlyHeight.flight_height_m, 80);
      assert.equal(checks.onlySpeed.flight_distance_km, undefined);
      assert.notEqual(checks.delivery.total_weight, 10);
      assert(checks.invalid);
      assert(checks.ai.includes('&lt;img'));
      assert(!checks.ai.includes('<img'));
      assert(checks.local.includes('本地规则解析结果'));
      assert(checks.profiles.every(x => x.distance === 10));
    }
    await page.locator('.uav-assistant-textarea').fill(task);
    await page.locator('.uav-assistant-send').click();
    await page.locator('.uav-mission-message').waitFor({ timeout: 70000 });
    const text = await page.locator('.uav-mission-message').innerText();
    if (live) { console.log('Live mission summary:', text); }
    assert(text.includes('任务飞行距离') && text.includes('10 km') && text.includes('单程'));
    assert(text.includes('2 kg') && text.includes('80 m') && text.includes('500 m'));
    assert.equal(selectionRequests.length, 0, 'No selection requests before confirmation');
    await page.waitForTimeout(120);
    await page.screenshot({ path: path.join(output, 'confirmation.png'), fullPage: true });
    if (!live) {
      await page.locator('.uav-mission-edit').click();
      const form = page.locator('.uav-mission-edit-form');
      await form.locator('[name="total_weight"]').fill('4');
      await page.locator('.uav-mission-edit-cancel').click();
      assert((await page.locator('.uav-mission-message').innerText()).includes('2 kg'));
      await page.locator('.uav-mission-edit').click();
      await form.locator('[name="total_weight"]').fill('-2');
      await form.evaluate(el => el.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true })));
      assert(await page.locator('.uav-mission-edit-error').innerText());
      await form.locator('[name="total_weight"]').fill('3.2');
      await form.locator('[name="weight_sign"]').selectOption('0');
      await form.locator('[name="flight_distance_km"]').fill('12');
      await form.locator('[name="flight_distance_kind"]').selectOption('round_trip');
      await form.locator('[name="hover_time"]').fill('40');
      await form.locator('[name="flight_height_m"]').fill('90');
      await form.locator('[name="altitude"]').fill('600');
      await form.locator('[name="copter_type"]').selectOption('8:1');
      await form.locator('[name="design_purpose"]').selectOption('7');
      await form.locator('[name="battery_type"]').selectOption('liion');
      await page.setViewportSize({ width: 390, height: 844 });
      await page.screenshot({ path: path.join(output, 'mobile-editor.png'), fullPage: true });
      assert(await form.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
      await page.setViewportSize({ width: 1440, height: 1000 });
      await page.locator('.uav-mission-edit-save').click();
      const changed = await page.locator('.uav-mission-message').innerText();
      assert(changed.includes('3.2 kg') && changed.includes('12 km') && changed.includes('用户修改'));
      assert.equal(selectionRequests.length, 0, 'Saving edits does not trigger selection');
    }
    // Two synchronous clicks must still issue only one set of three requests.
    await page.locator('.uav-mission-confirm').evaluate(el => { el.click(); el.click(); });
    if (live) { await page.locator('.uav-mission-summary').screenshot({ path: path.join(output, 'live-summary.png') }); }
    await page.waitForFunction(() => document.querySelector('.uav-ai-solution') || /选型计算失败|Selection failed/.test(document.querySelector('.uav-assistant-messages').innerText), null, { timeout: 90000 });
    assert(await page.locator('.uav-ai-solution').count() > 0, await page.locator('.uav-assistant-messages').innerText());
    assert.equal(await page.locator('.uav-ai-solution').count(), 3);
    assert.equal(await page.locator('.uav-ai-solution a').filter({ hasText: '进入飞行评估' }).count(), 3);
    assert.equal(selectionRequests.length, 3);
    if (!live) {
      for (const url of selectionRequests) {
        const key = new URL(url).searchParams.get('key').split(',');
        assert.deepEqual(key.slice(0, 6), ['8:1', '0', '3.2', '40', '600', '7']);
      }
      const saved = await page.evaluate(() => JSON.parse(localStorage.getItem('selection_v2_history_v1'))[0]);
      assert.equal(saved.params.flight_distance_km, 12);
      assert.equal(saved.params.flight_height_m, 90);
      assert.equal(saved.params.total_weight, 3.2);
      assert.equal(saved.params.__user_modified.total_weight, true);
    }
    await page.waitForTimeout(150);
    const layout = await page.locator('.uav-mission-summary').boundingBox();
    assert(layout.width > 400);
    await page.screenshot({ path: path.join(output, live ? 'live-desktop.png' : 'desktop.png'), fullPage: true });
    if (!live) {
      await page.locator('.uav-assistant-history-toggle').click();
      await page.locator('.uav-history-view').first().click();
      assert.equal(await page.locator('.uav-mission-message').count(), 1);
      assert((await page.locator('.uav-mission-message').innerText()).includes('12 km'));
      await page.setViewportSize({ width: 390, height: 844 });
      await page.locator('.uav-mission-message').scrollIntoViewIfNeeded();
      await page.screenshot({ path: path.join(output, 'mobile.png'), fullPage: true });
      assert(await page.evaluate(() => {
        const el = document.querySelector('.uav-mission-summary');
        return el.scrollWidth <= el.clientWidth + 1;
      }));
      await page.evaluate(() => { window.langDict.preLang = 'en'; window.applyUavAssistantLang(); });
      assert((await page.locator('.uav-mission-message').innerText()).includes('Mission distance target'));
      await page.route('**/php/SelectionV2AiParse.php', route => route.fulfill({ status: 503, json: { success: false, error: 'test_unavailable' } }));
      await page.locator('.uav-assistant-textarea').fill('航拍无人机');
      await page.locator('.uav-assistant-send').click();
      await page.locator('.uav-mission-message').nth(1).waitFor();
      const fallback = await page.locator('.uav-mission-message').nth(1).innerText();
      assert(fallback.includes('Parsed by local rules') && fallback.includes('Not provided'));
      assert.equal(await page.locator('.uav-mission-message').first().locator('.uav-mission-confirm').isDisabled(), true);
      const pending = page.locator('.uav-mission-message').nth(1);
      await pending.locator('.uav-mission-edit').click();
      const pendingForm = pending.locator('.uav-mission-edit-form');
      await pendingForm.locator('[name="flight_distance_km"]').fill('');
      await pendingForm.locator('[name="flight_height_m"]').fill('');
      await pending.locator('.uav-mission-edit-save').click();
      assert((await pending.innerText()).includes('Not provided'));
      await page.route('**/php/ReCalcReq_v2.php?*', route => route.fulfill({ status: 503, body: 'Temporarily unavailable' }));
      await pending.locator('.uav-mission-confirm').click();
      await page.waitForFunction(() => !document.querySelector('.uav-mission-message:last-of-type .uav-mission-confirm')?.disabled && /Selection failed/.test(document.querySelector('.uav-assistant-messages').innerText));
      assert.equal(await pending.locator('.uav-mission-confirm').isEnabled(), true);
      const retry = await page.evaluate(async () => {
        const original = window.fetch;
        const params = { copter_type: '4:1', weight_sign: 1, total_weight: 1, hover_time: 20, altitude: 50 };
        let calls = 0;
        try {
          window.fetch = () => ++calls === 1 ? Promise.reject(new TypeError('Failed to fetch'))
            : Promise.resolve({ ok: true, json: () => Promise.resolve({ success: true, candidates: [{ uid: 'recovered' }] }) });
          const recovered = await window.__missionTestApi.requestComparisonSolution(params);
          const recoveredCalls = calls;
          calls = 0;
          window.fetch = () => { calls++; return Promise.reject(new TypeError('Failed to fetch')); };
          let message = '';
          try { await window.__missionTestApi.requestComparisonSolution(params); } catch (error) { message = error.message; }
          calls = 0;
          window.fetch = () => { calls++; return Promise.resolve({ ok: true, json: () => Promise.resolve({ success: false, error: 'no_selection_result' }) }); };
          try { await window.__missionTestApi.requestComparisonSolution(params); } catch (error) {}
          return { recovered: recovered.candidates[0].uid, recoveredCalls, message, noResultCalls: calls };
        } finally { window.fetch = original; }
      });
      assert.equal(retry.recovered, 'recovered');
      assert.equal(retry.recoveredCalls, 2);
      assert(retry.message.includes('after retrying'));
      assert.equal(retry.noResultCalls, 1);
    }
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ mode: live ? 'live service' : 'isolated UI tests', summary: text, solutions: 3, pageErrors: errors, output }, null, 2));
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
