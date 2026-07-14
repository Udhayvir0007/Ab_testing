import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        
        print("1. Navigating to Streamlit app...")
        await page.goto("http://localhost:8521")
        await page.wait_for_selector("text=A/B Testing Analysis", timeout=10000)
        
        print("2. Verifying PDF and Print toggle do NOT exist initially...")
        content = await page.content()
        assert "Download Full Report (PDF)" not in content, "Download button exists before analysis!"
        assert "Show Print-Friendly View" not in content, "Print toggle exists before analysis!"
        
        print("3. Uploading file via hidden input...")
        # Find file input
        file_input = await page.query_selector("input[type='file']")
        await file_input.set_input_files("sample_data/example_ab_test.csv")
        
        print("4. Waiting for Data Preview...")
        await page.wait_for_selector("text=Data Preview", timeout=10000)
        
        print("5. Mapping columns and Running Analysis...")
        # Since it's Streamlit, the selectboxes are complex custom divs. We can just click the run analysis button 
        # since it uses the defaults (group, converted) because the column names match perfectly!
        # The file columns are group, converted, landing_page. The UI defaults to the first column (group), second column (converted) etc.
        # So we just need to click "Run Analysis".
        run_btn = await page.query_selector("button:has-text('Run Analysis')")
        await run_btn.click()
        
        print("6. Waiting for analysis results to render...")
        await page.wait_for_selector("text=Sample Ratio Mismatch", timeout=10000)
        await page.wait_for_selector("text=Business Impact", timeout=10000)
        
        print("7. Verifying PDF and Print toggle DO exist after analysis...")
        content = await page.content()
        assert "Download Full Report (PDF)" in content, "Download button missing after analysis!"
        assert "Show Print-Friendly View" in content, "Print toggle missing after analysis!"
        
        print("8. Clicking 'Show Print-Friendly View' toggle...")
        # Click the toggle slider
        toggles = await page.query_selector_all("[data-testid='stCheckbox']")
        for t in toggles:
            if "Print-Friendly View" in await t.inner_text():
                await t.click()
                break
                
        # Wait for print view info message
        await page.wait_for_selector("text=Print-Friendly View is active", timeout=10000)
        print("Print View activated successfully.")
        
        # Click download button
        print("9. Checking PDF Download...")
        async with page.expect_download(timeout=10000) as download_info:
            await page.click("button:has-text('Download Full Report (PDF)')")
        download = await download_info.value
        print(f"Downloaded PDF: {download.suggested_filename}")
        
        print("ALL TESTS PASSED SUCCESSFULLY!")
        await browser.close()

asyncio.run(main())
