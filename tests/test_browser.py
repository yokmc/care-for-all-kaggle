"""Local Chromium smoke test for the project we just built (not a third party site)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json
root=Path(__file__).resolve().parents[1]
media=root/'media'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1365,'height':920},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'demo/index.html').as_uri())
    page.locator('#care h1').wait_for()
    page.screenshot(path=str(media/'01-care.png'),full_page=False)
    page.locator('#note').fill('A calm walk and normal play.')
    page.get_by_role('button',name='Add to journal').click()
    assert page.locator('#recordCount').inner_text()=='1'
    page.screenshot(path=str(media/'02-journal.png'),full_page=True)
    page.get_by_role('button',name='Support a case',exact=True).click()
    page.locator('#caseName').fill("Hazel's care fund")
    page.locator('#age').fill('18')
    page.locator('#target').fill('95')
    page.locator('#secured').fill('30')
    page.locator('#confirmed').check()
    page.get_by_role('button',name='Analyze & add case').click()
    card=page.locator('.case-card').filter(has_text="Hazel's care fund")
    assert card.count()==1
    card.get_by_role('button').click()
    page.screenshot(path=str(media/'03-case.png'),full_page=True)
    with page.expect_download() as dl:
        page.get_by_role('button',name='Simulate $5 checkout').click()
    assert dl.value.suggested_filename=='premium-demo-report.txt'
    assert 'No actual money moved' in page.locator('#checkoutMsg').inner_text()
    page.get_by_role('button',name='Test duplicate transaction').click()
    assert 'Duplicate transaction blocked' in page.locator('#checkoutMsg').inner_text()
    page.screenshot(path=str(media/'04-checkout.png'),full_page=True)
    page.get_by_role('button',name='Evidence & economics').click()
    assert page.locator('#ledgerSupport').inner_text()=='$2.00'
    assert page.locator('#ledgerGross').inner_text()=='$5.00'
    assert page.locator('#gross').inner_text()=='$250.00'
    page.screenshot(path=str(media/'05-evidence.png'),full_page=True)
    page.locator('#conversion').fill('1')
    assert page.locator('#gross').inner_text()=='$50.00'
    page.screenshot(path=str(media/'06-economics.png'),full_page=True)
    mobile=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    mobile.goto((root/'demo/index.html').as_uri())
    assert mobile.evaluate('document.documentElement.scrollWidth <= innerWidth')
    mobile.screenshot(path=str(media/'07-mobile.png'),full_page=True)
    assert not errors, errors
    print('PASS Chromium: journal, fresh campaign, model, checkout download, duplicate guard, ledger, cost scenario, mobile horizontal fit; no desktop runtime errors')
    browser.close()
