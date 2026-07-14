from streamlit.testing.v1 import AppTest
import pathlib

def test_full_walkthrough():
    at = AppTest.from_file("app.py").run(timeout=30)
    assert not at.exception, f"App crashed on startup: {at.exception}"

    # Verify guard clause BEFORE analysis
    assert len(at.download_button) == 0, "PDF download button exists BEFORE analysis!"
    assert len([t for t in at.toggle if t.label == "Show Print-Friendly View"]) == 0, "Print-Friendly toggle exists BEFORE analysis!"
    print("Guard clause verified: PDF/Print UI hidden initially.")

    csv_path = pathlib.Path("sample_data/example_ab_test.csv").absolute()
    
    # 1. Upload dataset
    with open(csv_path, "rb") as f:
        file_bytes = f.read()
        
    print("Uploading file...")
    # AppTest file upload expects a list of tuples: (filename, content, mime_type)
    at.file_uploader[0].set_value([("example_ab_test.csv", file_bytes, "text/csv")])
    at.run(timeout=30)
    assert not at.exception, f"App crashed on upload: {at.exception}"
    print("File uploaded successfully.")

    # 2. Column mapping
    print("Setting columns...")
    at.selectbox[0].set_value("group")
    at.selectbox[1].set_value("converted")
    at.selectbox[2].set_value("control")
    at.run(timeout=30)
    assert not at.exception, f"App crashed during column mapping: {at.exception}"

    # 3. Click Run Analysis
    print("Clicking Run Analysis...")
    at.button[0].click().run(timeout=60)
    assert not at.exception, f"App crashed during analysis: {at.exception}"

    # 4. Check for success indicators
    assert any("Sample Ratio Mismatch" in m.value for m in at.subheader), "SRM section missing!"
    print("Analysis succeeded and rendered.")
    
    # Verify guard clause AFTER analysis
    assert len(at.download_button) > 0, "PDF download button is missing AFTER analysis!"
    assert at.download_button[0].label == "Download Full Report (PDF)", "Download label is wrong!"
    print("Guard clause verified: PDF/Print UI visible after analysis.")

    # 5. Check Print Friendly toggle
    print("Checking Print-Friendly View...")
    print_toggle = next((t for t in at.toggle if t.label == "Show Print-Friendly View"), None)
    assert print_toggle is not None, "Print toggle missing!"
    print_toggle.set_value(True).run(timeout=30)
    assert not at.exception, f"App crashed on Print-Friendly View: {at.exception}"
    
    print("Walkthrough completed successfully! No segfaults, no exceptions, guard clause works perfectly.")

if __name__ == "__main__":
    test_full_walkthrough()
