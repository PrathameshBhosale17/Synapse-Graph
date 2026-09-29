from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_demo(tmp_path, monkeypatch):
    monkeypatch.setenv("SYNAPSE_STATE", str(tmp_path))
    monkeypatch.setattr("synapse_graph.assistant.enabled", lambda: False)
    monkeypatch.setenv("NEO4J_URI", "")
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=45)
    app.run()
    assert app.checkbox[0].disabled and "Llama 3" in app.checkbox[0].label

    def click(label):
        next(button for button in app.button if button.label == label).click().run()
        assert not app.exception

    click("Load fictional profiles")
    click("Rank profiles")
    assert any("72.5%" in item.label for item in app.expander)
    app.text_input[0].set_value("Explain #2")
    click("Ask")
    assert "River" in app.text[-1].value
    click("New batch")
    assert not app.expander
