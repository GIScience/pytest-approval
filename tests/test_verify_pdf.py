from pathlib import Path

from pytest_approval.main import verify_pdf

FIXTURE_DIR = Path(__file__).parent / "fixtures"


def test_verify_image_bytes():
    with open(FIXTURE_DIR / "binary.pdf", "rb") as file:
        pdf = file.read()

    assert verify_pdf(pdf, extension=".pdf")
