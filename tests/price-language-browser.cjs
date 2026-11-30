const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(__dirname, '..');
const source = fs.readFileSync(path.join(root, 'js', 'uav-assistant-widget.js'), 'utf8');
const exposed = source.replace(/\}\)\(\);\s*$/, 'window.__priceTestApi = { addComparisonSolutionCards };})();');

(async () => {
  const browser = await chromium.launch({ executablePath: 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe', headless: true });
  try {
    const page = await browser.newPage();
    await page.route('**/js/uav-assistant-widget.js?*', route => route.fulfill({ contentType: 'text/javascript', body: exposed }));
    await page.goto('http://localhost/rflysim.com/recalc.html', { waitUntil: 'domcontentloaded' });
    await page.locator('.uav-assistant-messages').waitFor();
    await page.evaluate(() => {
      applyItemLang('zh');
      const candidate = {
        uid: 'currency-check', motor: { brand: 'Test', model: 'Motor', unit_price_cny: 166.9 },
        esc: { model: 'ESC' }, propeller: { model: 'Prop' }, battery: { label: 'Battery' },
        aircraft: { estimated_price_cny: 6676.1, price_breakdown: {
          motor_set_cny: 667.61, esc_set_cny: 667.61, propeller_set_cny: 667.61,
          battery_cny: 4673.27, size_factor: 1, motor_price_kind: 'observed',
          esc_price_kind: 'official', propeller_price_kind: 'observed', battery_price_kind: 'observed'
        } }
      };
      __priceTestApi.addComparisonSolutionCards([{ profile: { option_id: 'balanced', copter_type: '2:1' }, candidate }]);
      const row = $('<table><tr class="reShowInfo has-result"><td><span class="component-price-model">Motor</span></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td class="motor-unit-price"></td></tr></table>').appendTo('body').find('tr');
      row.data('priceCopterType', '2:1');
      row.attr('id', 'currency-test-row');
      row.find('td').eq(1).append(row.find('.component-price-model'));
      selectionV2RenderMotorPrice(row.find('.motor-unit-price'), 'aircraft:6676.1:1:667.61:667.61:667.61:observed:official:observed:battery:4673.27');
    });
    assert.match(await page.locator('.uav-ai-price').last().innerText(), /¥6,676\.10/);
    assert.match(await page.locator('.motor-unit-price').last().innerText(), /¥6,676\.10/);
    await page.evaluate(() => applyItemLang('en'));
    assert.equal(await page.locator('#designModeAi').innerText(), 'AI Selection Assistant');
    assert.equal(await page.locator('#designModeManual').innerText(), 'Manual Selection');
    assert.equal(await page.locator('.design-mode-tabs').getAttribute('aria-label'), 'Selection mode');
    assert.equal(await page.locator('.uav-assistant-history-toggle').getAttribute('aria-label'), 'Selection history');
    assert.match(await page.locator('#reTabMotorPriceText').innerText(), /USD/);
    assert.match(await page.locator('.uav-assistant-results-state').innerText(), /solution/);
    assert.match(await page.locator('.uav-ai-price').last().innerText(), /\$1,000\.00/);
    assert.match(await page.locator('.uav-ai-spec b').first().innerText(), /\$50\.00/);
    assert.match(await page.locator('.motor-unit-price').last().innerText(), /\$1,000\.00/);
    assert.match(await page.locator('#currency-test-row .component-price-model').getAttribute('title'), /\$50\.00/);
    await page.locator('.uav-ai-contribute-price').last().evaluate(el => el.click());
    assert.equal(await page.locator('.uav-price-contribution [data-i18n-key="contributionUnitPrice"]').innerText(), 'Unit motor price');
    assert.equal(await page.locator('.uav-price-contribution-url').getAttribute('placeholder'), 'Paste an official store or product page URL');
    assert.equal(await page.locator('.uav-price-contribution-currency').inputValue(), 'USD');
    assert.equal(await page.locator('.uav-price-contribution-amount').inputValue(), '25.00');
    await page.locator('.uav-price-contribution-currency').selectOption('EUR');
    assert.equal(await page.locator('.uav-price-contribution-amount').inputValue(), '');
    await page.evaluate(() => applyItemLang('zh'));
    assert.equal(await page.locator('#designModeAi').innerText(), 'AI 选型助手');
    assert.equal(await page.locator('#designModeManual').innerText(), '自助选型');
    assert.match(await page.locator('#reTabMotorPriceText').innerText(), /人民币/);
    assert.match(await page.locator('.uav-ai-price').last().innerText(), /¥6,676\.10/);
    console.log('PASS: existing recommendation and manual result prices update on language change.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
