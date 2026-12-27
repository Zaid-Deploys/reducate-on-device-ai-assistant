"""Download the public syllabus PDF used by this assignment."""
import urllib.request
from pathlib import Path

URL = "https://www.cbit.ac.in/wp-content/uploads/2024/12/BE-B.Tech-AIDS_R22A-I-II-Sem-syllabus-17.03.2025.pdf"
OUT = Path(__file__).resolve().parent / "data" / "cbit_ai_data_science_syllabus.pdf"

if __name__ == "__main__":
    OUT.parent.mkdir(exist_ok=True)
    print("Downloading", URL)
    urllib.request.urlretrieve(URL, OUT)
    print("Saved", OUT, OUT.stat().st_size, "bytes")
