"""Check the pinned certificate after apksigner verify --verbose --print-certs succeeds."""
import re
import sys
from pathlib import Path

CERT = "32a2fc74d731105859e5a85df16d95f102d85b22099b8064c5d8915c61dad1e0"


def verify_report(text):
    lines = text.splitlines()
    counts = [line for line in lines if line.startswith("Number of signers:")]
    if counts != ["Number of signers: 1"]:
        raise ValueError("Expected exactly one APK signer")
    if "Verified using v2 scheme (APK Signature Scheme v2): true" not in lines:
        raise ValueError("Missing verified APK v2 signature")
    digests = [line for line in lines if "certificate SHA-256 digest:" in line]
    if len(digests) != 1 or not re.fullmatch(
            r"(?:Signer #1|V2 Signer:) certificate SHA-256 digest: " + CERT, digests[0]):
        raise ValueError("Missing, ambiguous or unexpected Archium signer certificate")
    return CERT


if __name__ == "__main__":
    print("Verified Archium certificate SHA-256", verify_report(Path(sys.argv[1]).read_text()))
