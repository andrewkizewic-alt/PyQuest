"""Get Apple signing certificates ready, without needing a Mac.

    python tools/apple_certificates.py request    makes the files Apple asks you to upload
    python tools/apple_certificates.py finish     turns Apple's certificates into GitHub secrets
    python tools/apple_certificates.py notary     saves your App Store Connect key as GitHub secrets

Your private keys stay in the PyQuest-signing folder in your user folder, never in the project.
Keep that folder private and make a backup copy of it.
"""

from __future__ import annotations

import argparse
import base64
import re
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
FOLDER = HOME / "PyQuest-signing"
KINDS = {"Developer ID Application": "MAC_CERT_P12", "Developer ID Installer": "MAC_INSTALLER_P12"}
# Apple wants a different request file, so a different key, for each certificate.
KEYS = {"Developer ID Application": FOLDER / "private-key.pem",
        "Developer ID Installer": FOLDER / "private-key-installer.pem"}
REQUESTS = {"Developer ID Application": FOLDER / "PyQuest.certSigningRequest",
            "Developer ID Installer": FOLDER / "PyQuest-Installer.certSigningRequest"}


def find_tool(name: str, *places: str) -> str:
    found = shutil.which(name)
    for place in places:
        if not found and Path(place).exists():
            found = place
    if not found:
        sys.exit(f"Couldn't find {name}. Is it installed?")
    return found


def openssl(*args: str, stdin: bytes | None = None) -> bytes:
    exe = find_tool("openssl", r"C:\Program Files\Git\mingw64\bin\openssl.exe",
                    r"C:\Program Files\Git\usr\bin\openssl.exe")
    result = subprocess.run([exe, *args], input=stdin, capture_output=True)
    if result.returncode:
        sys.exit("openssl couldn't do that:\n" + result.stderr.decode(errors="replace"))
    return result.stdout


def save_secret(name: str, value: str) -> None:
    """Send a secret to GitHub. The value goes through a pipe, so it never shows on screen."""
    gh = find_tool("gh", r"C:\Program Files\GitHub CLI\gh.exe")
    result = subprocess.run([gh, "secret", "set", name], input=value.encode(), capture_output=True,
                            cwd=Path(__file__).resolve().parent.parent)
    if result.returncode:
        sys.exit(f"GitHub didn't accept {name}:\n" + result.stderr.decode(errors="replace"))
    print(f"  Saved on GitHub: {name}")


def request() -> None:
    FOLDER.mkdir(exist_ok=True)
    for kind in KINDS:
        key = KEYS[kind]
        if not key.exists():
            key.write_bytes(openssl("genrsa", "2048"))
            if sys.platform != "win32":
                key.chmod(0o600)
        if not REQUESTS[kind].exists():
            openssl("req", "-new", "-sha256", "-key", str(key), "-out", str(REQUESTS[kind]),
                    "-subj", f"/CN=PyQuest {kind}")
    print(f"The files to upload to Apple are in {FOLDER}:")
    for kind in KINDS:
        print(f"  {REQUESTS[kind].name}  for {kind}")
    print("Never share or upload the files whose names start with private-key.")


def read_certificate(path: Path) -> tuple[str, bytes] | None:
    """The kind of certificate and its text form, or None if it isn't one of ours."""
    raw = path.read_bytes()
    form = "PEM" if raw.lstrip().startswith(b"-----BEGIN") else "DER"
    pem = openssl("x509", "-inform", form, "-in", str(path))
    subject = openssl("x509", "-noout", "-subject", stdin=pem).decode(errors="replace")
    kind = next((k for k in KINDS if k in subject), None)
    if kind is None:
        return None
    if not KEYS[kind].exists():
        sys.exit("Run the 'request' step first.")
    mine = openssl("pkey", "-in", str(KEYS[kind]), "-pubout").replace(b"\r", b"")
    theirs = openssl("x509", "-noout", "-pubkey", stdin=pem).replace(b"\r", b"")
    if mine != theirs:
        print(f"  Skipping {path.name}: it was made with a different request file.")
        return None
    return kind, pem


def finish(folder: Path, upload: bool) -> None:
    found: dict[str, bytes] = {}
    for path in sorted(folder.glob("*.cer"), key=lambda p: p.stat().st_mtime):
        result = read_certificate(path)
        if result:
            found[result[0]] = result[1]     # the newest one wins
            print(f"  Found: {result[0]}  ({path.name})")
    missing = [k for k in KINDS if k not in found]
    if missing:
        sys.exit(f"Still missing from {folder}: " + " and ".join(missing))
    password = secrets.token_urlsafe(24)
    if upload:
        save_secret("MAC_CERT_PASSWORD", password)
    for kind, name in KINDS.items():
        pem_path = FOLDER / f"{kind}.pem"
        pem_path.write_bytes(found[kind])
        # A Mac can't read OpenSSL's newest settings, so ask for the older ones it accepts.
        p12 = openssl("pkcs12", "-export", "-inkey", str(KEYS[kind]), "-in", str(pem_path),
                      "-name", kind, "-keypbe", "PBE-SHA1-3DES", "-certpbe", "PBE-SHA1-3DES",
                      "-macalg", "sha1", "-passout", "stdin", stdin=password.encode() + b"\n")
        if upload:
            save_secret(name, base64.b64encode(p12).decode())
        else:
            (FOLDER / f"{name}.p12").write_bytes(p12)
            (FOLDER / "test-password.txt").write_text(password)
    print("Done. Both certificates are ready.")


def notary(folder: Path) -> None:
    keys = sorted(folder.glob("AuthKey_*.p8"), key=lambda p: p.stat().st_mtime)
    if not keys:
        sys.exit(f"No AuthKey_....p8 file in {folder}. Download it from App Store Connect first.")
    path = keys[-1]
    key_id = path.stem.removeprefix("AuthKey_")
    print(f"Using {path.name}")
    issuer = input("Paste the Issuer ID from the App Store Connect page: ").strip()
    if not re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", issuer):
        sys.exit("That doesn't look like an Issuer ID. It looks like "
                 "12345678-1234-1234-1234-123456789012.")
    save_secret("NOTARY_KEY_P8", path.read_text())
    save_secret("NOTARY_KEY_ID", key_id)
    save_secret("NOTARY_ISSUER_ID", issuer)
    print("Done. Apple's scan is ready to use.")
    print(f"Apple only lets you download that key once, so move {path.name} somewhere safe.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Get Apple signing certificates ready.")
    parser.add_argument("step", choices=["request", "finish", "notary"])
    parser.add_argument("--downloads", type=Path, default=HOME / "Downloads",
                        help="where your browser saves downloads")
    parser.add_argument("--no-upload", action="store_true", help="don't send anything to GitHub")
    args = parser.parse_args()
    if args.step == "request":
        request()
    elif args.step == "finish":
        finish(args.downloads, not args.no_upload)
    else:
        notary(args.downloads)


if __name__ == "__main__":
    main()
