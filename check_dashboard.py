import csv
from pathlib import Path

from playwright.sync_api import sync_playwright

with (Path(__file__).parent / "data/processed/test_scored_powerbi.csv").open() as stream:
    sample = [(float(r["PRED_PROB"]), int(r["TARGET"])) for r in csv.DictReader(stream)]

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    p = browser.new_page()
    p.set_default_timeout(4500)
    errors = []
    p.on("pageerror", lambda error: errors.append(str(error)))
    for width in (1360, 375, 320, 1024):
        p.set_viewport_size({"width": width, "height": 900})
        p.goto("http://127.0.0.1:8000/")
        p.wait_for_selector("#rows tr")
        p.screenshot(path=f"/tmp/cr{width}.png")
        print(width, p.inner_text("#matches"), p.evaluate("document.body.scrollWidth"))
        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert p.evaluate("""() => {
            const bars = document.querySelector('#bars')
            const bottom = bars.getBoundingClientRect().bottom
            return [...bars.querySelectorAll('button i:first-child:not([data-empty])')].every(
                bar => Math.abs(bar.getBoundingClientRect().bottom - bottom) < 2)
        }""")
        assert "portfolio" not in p.content().lower()
        p.click("#rate")
        assert "100%" in p.inner_text("#axis")
        for value in (0, 35, 50, 85, 100):
            p.fill("#cut", str(value))
            flagged = [actual for score, actual in sample if score >= value/100]
            hits = sum(flagged)
            missed = sum(actual for _, actual in sample) - hits
            expected = [hits, len(flagged)-hits, missed, len(sample)-len(flagged)-missed]
            assert list(map(int, p.locator("#matrix b").all_text_contents())) == expected
        p.click("#restore")
        p.click("#matrix button:nth-child(3)")
        assert p.input_value("#flag") == "no"
        assert p.input_value("#outcome") == "Defaulted"
        p.click("#volume")
        p.click("#bands button:last-child")
        assert p.input_value("#band") == "High"
        p.click("#next")
        assert p.inner_text("#page").startswith("11")
        p.click("#bars button:first-child")
        assert p.input_value("#range") == "0"
        p.fill("#search", "missing")
        assert p.is_disabled("#download")
        p.click("#reset")
        p.click("#byId")
        p.select_option("#outcome", "Defaulted")
        with p.expect_download() as d:
            p.click("#download")
        assert len(d.value.path().read_text().splitlines()) == 38
        p.click("#score")
        p.click("form button")
        p.wait_for_selector("#result li")
        assert p.locator("#result li").count() == 5
        p.click("#result button")
        p.fill('[name="EXT_SOURCE_2"]', "0.21")
        p.click("form button")
        p.wait_for_selector("#result li")
        assert "percentage points" in p.inner_text("#result")
        comparison = p.inner_text("#result p")
        assert "undefined" not in comparison and comparison.count("→") == 1
        p.keyboard.press("Escape")
        assert not p.is_visible("#modal")
        p.wait_for_selector("#comparison tr", state="attached")
        p.click("#theme")
        for view in ["performance", "explain", "insights", "simulator"]:
            p.click(f'[data-panel="{view}"]')
            assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), (view, width)
            if view == "performance":
                for mode in ["pr", "reliability", "roc"]:
                    p.click(f'[value="{mode}"]')
                    p.fill("#cursor", "55")
                    assert p.locator("#curve polyline").count() == 3
                p.click("#curveLegend button:first-child")
                assert p.locator("#curve polyline").count() == 2
            if view == "explain":
                p.select_option("#top", "15")
                p.click("#ranking button:nth-child(2)")
                assert p.inner_text("#featureTitle") in p.inner_text("#ranking button:nth-child(2)")
            if view == "insights":
                p.select_option("#field", "AGE_YEARS")
                p.set_input_files("#batch", str(d.value.path()))
                p.wait_for_selector("#monitor:text('PSI')")
            if view == "simulator":
                p.fill('#scenario input[type=range] >> nth=0', '195000')
                p.wait_for_selector("#result li")
                assert p.input_value('[name="AMT_INCOME_TOTAL"]') == "195000"
            if width in [1360, 375]:
                p.screenshot(path=f"/tmp/{view}{width}.png")
        p.click('[data-panel="summary"]')
        p.click("#theme")
        with p.expect_download() as pdf:
            p.click("#pdf")
        assert pdf.value.path().read_bytes().startswith(b"%PDF")
    assert not errors, errors
    browser.close()
