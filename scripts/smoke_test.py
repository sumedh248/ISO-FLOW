"""Browser test against a running same-origin app. Uses a synthetic PDF."""
from playwright.sync_api import sync_playwright, expect
import fitz
import os
import tempfile
from pathlib import Path
url=os.getenv("ISOFLOW_TEST_URL","http://127.0.0.1:8000")
with tempfile.TemporaryDirectory() as d, sync_playwright() as p:
    fixture=Path(d)/"Test_Line.pdf"
    with fitz.open() as doc:
        page=doc.new_page(width=800,height=500)
        page.draw_rect(fitz.Rect(100,30,245,56),color=(0,0,0))
        page.insert_text((120,48),"EXTRACTED",fontsize=14)
        page.draw_line((100,200),(350,350),color=(0,0,0),width=2)
        page.insert_text((120,220),"12'-6\" PIPE",fontsize=12)
        doc.save(fixture)
    browser=p.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"),args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":1440,"height":1100},accept_downloads=True)
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    expect(page.get_by_role("heading",name="Project dashboard")).to_be_visible()
    expect(page.get_by_text("Backend connected").first).to_be_visible(timeout=15000)
    page.get_by_role("button",name="Generate review draft").click()
    expect(page.get_by_role("alert")).to_contain_text("Enter a project name")
    page.locator("#drawing-file").set_input_files({"name":"bad.txt","mimeType":"text/plain","buffer":b"invalid"})
    expect(page.get_by_role("alert")).to_contain_text("Please select")
    page.locator("#drawing-file").set_input_files(str(fixture))
    page.get_by_role("button",name="Generate review draft").click()
    expect(page.get_by_role("heading",name="Processing workspace")).to_be_visible(timeout=15000)
    page.reload()
    expect(page.get_by_role("button",name="Review drawings")).to_be_visible(timeout=30000)
    page.get_by_role("button",name="Review drawings").click()
    expect(page.get_by_alt_text("Raw isometric drawing")).to_be_visible()
    expect(page.get_by_alt_text("Source-derived review draft")).to_be_visible()
    page.get_by_role("button",name="Continue to PDF").click()
    with page.expect_download() as download: page.get_by_role("link",name="Download review PDF").click()
    with fitz.open(download.value.path()) as doc:
        assert "NOT FOR CONSTRUCTION" in doc[0].get_text()
        assert "12'-6" in doc[0].get_text()
    page.get_by_role("button",name="Project history").click()
    page.get_by_role("textbox",name="Search projects").fill("Test_Line")
    expect(page.get_by_text("Test_Line",exact=True)).to_be_visible()
    page.get_by_role("combobox",name="Filter status").select_option("Failed")
    expect(page.get_by_text("No projects found")).to_be_visible()
    page.get_by_role("combobox",name="Filter status").select_option("All statuses")
    for width,height in [(1440,1000),(1024,768),(768,1024),(390,844),(320,640)]:
        page.set_viewport_size({"width":width,"height":height})
        for nav in ["Dashboard","New project","Processing workspace","Drawing comparison","Final output","Project history","Rule management","Settings"]:
            page.evaluate("(s)=>location.hash=s",nav.lower().replace(" ","-"))
            expect(page.locator(".breadcrumb strong")).to_have_text(nav)
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (width,nav,page.evaluate("document.documentElement.scrollWidth"))
        page.screenshot(path=f"/tmp/isoflow-v2-{width}.png",full_page=True)
    page.get_by_role("button",name="Toggle navigation").click()
    page.locator("nav").get_by_role("button",name="Project history").click()
    page.once("dialog",lambda dialog:dialog.accept())
    page.get_by_role("button",name="Delete Test_Line").click()
    expect(page.get_by_text("No projects found")).to_be_visible()
    assert not errors,errors
    browser.close()
print("PASS: real upload, reload/poll, PDF download, history, deletion, 8 routes at 5 viewport sizes, no page errors")
