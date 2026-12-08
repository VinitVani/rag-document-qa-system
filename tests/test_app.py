"""Smoke-test the Streamlit app end to end with a tiny index and the mock LLM."""

import sys
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from ragqa.embeddings import MockEmbedder  # noqa: E402
from ragqa.index import VectorIndex  # noqa: E402
from ragqa.ingest import Chunk  # noqa: E402

APP = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


@pytest.fixture(autouse=True)
def _restore_main():
    """AppTest installs the script as __main__; spawned worker processes in later tests
    (the parallel PDF parser) would then re-run the app instead of their own code."""
    main = sys.modules["__main__"]
    yield
    sys.modules["__main__"] = main


@pytest.fixture
def index_dir(tmp_path, monkeypatch):
    chunks = [
        Chunk(
            "w:p3:c0",
            "w",
            "Press release",
            "press_release",
            "Q2 FY27",
            3,
            "3",
            "IT services revenue was $2,611.3 million, up 3.1% sequentially.",
            company="Wipro",
            fiscal_year="FY27",
            quarter="Q2",
        ),
        Chunk(
            "h:p5:c0",
            "h",
            "Investor release",
            "press_release",
            "Q3 FY15",
            5,
            "5",
            "Revenue for the quarter was US$ 1,433 million.",
            company="HCLTech",
            fiscal_year="FY15",
            quarter="Q3",
        ),
    ]
    directory = tmp_path / "index"
    VectorIndex.build(chunks, MockEmbedder()).save(directory)
    monkeypatch.setenv("INDEX_DIR", str(directory))
    return directory


def run_app() -> AppTest:
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert not at.exception, at.exception
    at.sidebar.selectbox[0].set_value("hybrid")  # the reranker would download a model
    return at


def test_ask_shows_answer_and_sources(index_dir):
    at = run_app()
    at.text_input(key="question").set_value("What was Wipro's IT services revenue in Q2 FY27?")
    at.button[len(at.button) - 2].click()  # the "Ask" form button (Compare is last)
    at.run()
    assert not at.exception, at.exception
    assert at.subheader[0].value == "What was Wipro's IT services revenue in Q2 FY27?"
    text = " ".join(m.value for m in at.markdown)
    assert "mock answer" in text
    # The mock echoes the prompt, whose "[1] ..." source header reads as a citation.
    assert "**Sources cited**" in text
    assert any("Wipro: Press release (Q2 FY27), p. 3" in x.label for x in at.expander)


def test_retrieval_only(index_dir):
    at = run_app()
    at.toggle(key="generate").set_value(False)
    at.text_input(key="question").set_value("HCLTech revenue Q3 FY15")
    at.button[len(at.button) - 2].click()
    at.run()
    assert not at.exception, at.exception
    labels = [x.label for x in at.expander]
    assert labels and labels[0].startswith("[1] HCLTech")
    assert not any("mock answer" in m.value for m in at.markdown)  # no LLM call


def test_missing_index(tmp_path, monkeypatch):
    monkeypatch.setenv("INDEX_DIR", str(tmp_path / "nothing"))
    at = AppTest.from_file(str(APP), default_timeout=60)
    at.run()
    assert any("No index found" in e.value for e in at.error)
