from streamlit.testing.v1 import AppTest
import pathlib
import sys

def test_full_walkthrough():
    at = AppTest.from_file("app.py").run(timeout=30)
    assert not at.exception, f"App crashed on startup: {at.exception}"

    # Verify guard clause BEFORE analysis
    assert len(at.download_button) == 0, "PDF download button exists BEFORE analysis!"
    assert len([t for t in at.toggle if t.label == "Show Print-Friendly View"]) == 0, "Print-Friendly toggle exists BEFORE analysis!"
    sys.stderr.write("Guard clause verified: PDF/Print UI hidden initially.\n")

    csv_path = pathlib.Path("sample_data/example_ab_test.csv").absolute()
    
    # 1. Upload dataset
    with open(csv_path, "rb") as f:
        file_bytes = f.read()
        
    sys.stderr.write("Uploading file...\n")
    # Streamlit 1.30+ AppTest file upload requires FileRecord
    from streamlit.testing.v1.element_tree import FileRecord
    # Wait, earlier it failed unpacking, let's just use the tuple or FileRecord
    try:
        at.file_uploader[0].set_value([FileRecord("example_ab_test.csv", file_bytes, "text/csv")])
    except Exception:
        # Fallback for older streamlit
        at.file_uploader[0].set_value([("example_ab_test.csv", file_bytes, "text/csv")])
        
    at.run(timeout=30)
    assert not at.exception, f"App crashed on upload: {at.exception}"
    sys.stderr.write("File uploaded successfully.\n")

    # 2. Column mapping
    sys.stderr.write("Setting columns...\n")
    at.selectbox[0].set_value("group")
    at.selectbox[1].set_value("converted")
    at.selectbox[2].set_value("control")
    at.run(timeout=30)
    assert not at.exception, f"App crashed during column mapping: {at.exception}"

    # 3. Click Run Analysis
    sys.stderr.write("Clicking Run Analysis...\n")
    at.button[0].click().run(timeout=60)
    assert not at.exception, f"App crashed during analysis: {at.exception}"

    # 4. Check for success indicators
    assert any("Sample Ratio Mismatch" in m.value for m in at.subheader), "SRM section missing!"
    sys.stderr.write("Analysis succeeded and rendered.\n")
    
    # Verify guard clause AFTER analysis
    assert len(at.download_button) > 0, "PDF download button is missing AFTER analysis!"
    assert at.download_button[0].label == "Download Full Report (PDF)", "Download label is wrong!"
    sys.stderr.write("Guard clause verified: PDF/Print UI visible after analysis.\n")

    # 5. Check Print Friendly toggle
    sys.stderr.write("Checking Print-Friendly View...\n")
    print_toggle = next((t for t in at.toggle if t.label == "Show Print-Friendly View"), None)
    assert print_toggle is not None, "Print toggle missing!"
    print_toggle.set_value(True).run(timeout=30)
    assert not at.exception, f"App crashed on Print-Friendly View: {at.exception}"
    
    sys.stderr.write("ALL TESTS PASSED SUCCESSFULLY! No segfaults, no exceptions, guard clause works perfectly.\n")

if __name__ == "__main__":
    test_full_walkthrough()
