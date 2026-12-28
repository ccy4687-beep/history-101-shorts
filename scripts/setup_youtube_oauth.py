"""One-click helper for Part 2 (YouTube OAuth) & Part 3 (GitHub Actions Secrets).

Features:
  - Automatically finds client_secret*.json in the current folder OR your Downloads folder
  - Opens your browser once to authorize YouTube upload access
  - Saves YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN to .env
  - Automatically pushes all 3 secrets to GitHub via 'gh' CLI if installed,
    or guides you with 1-click clipboard copy into GitHub Secrets
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
DEFAULT_GITHUB_REPO = "ccy4687-beep/history-101-shorts"


def find_or_copy_client_secret(project_dir: Path) -> Path:
    """Locate client_secret.json in project_dir or Downloads (including long Google filenames)."""
    exact = project_dir / "client_secret.json"
    if exact.exists():
        return exact

    search_dirs = [project_dir, Path.home() / "Downloads", Path.home() / "Desktop"]
    matches: list[Path] = []
    for folder in search_dirs:
        if folder.exists():
            matches.extend(folder.glob("client_secret*.json"))

    if not matches:
        print("\n[!] Could not find client_secret*.json in:")
        for folder in search_dirs:
            print(f"    - {folder}")
        print("\nPlease download your OAuth Desktop JSON from Google Cloud Console -> Credentials")
        print("and place it in C:\\History 101\\client_secret.json (or your Downloads folder), then re-run.")
        sys.exit(1)

    newest = max(matches, key=lambda p: p.stat().st_mtime)
    if newest.resolve() != exact.resolve():
        shutil.copy2(newest, exact)
        print(f"[OK] Found {newest.name} -> copied to {exact}")
    return exact


def update_env_file(env_path: Path, updates: dict[str, str]) -> None:
    """Insert or update KEY=VALUE entries in .env without losing other settings."""
    lines: list[str] = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()
    else:
        example = env_path.parent / ".env.example"
        if example.exists():
            lines = example.read_text(encoding="utf-8").splitlines()

    remaining = dict(updates)
    new_lines: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in remaining:
                new_lines.append(f"{key}={remaining.pop(key)}")
                continue
        new_lines.append(line)

    for key, val in remaining.items():
        new_lines.append(f"{key}={val}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def try_push_secrets_with_gh(repo: str, secrets_map: dict[str, str]) -> bool:
    """If GitHub CLI (gh) is installed and logged in, upload all 3 secrets automatically."""
    if not shutil.which("gh"):
        return False
    check = subprocess.run(["gh", "auth", "status"], capture_output=True, text=True)
    if check.returncode != 0:
        return False

    print(f"\n[Part 3] GitHub CLI detected! Uploading secrets to {repo}...")
    for name, val in secrets_map.items():
        res = subprocess.run(
            ["gh", "secret", "set", name, "-R", repo],
            input=val,
            text=True,
            capture_output=True,
        )
        if res.returncode != 0:
            print(f"  [!] Failed setting {name}: {res.stderr.strip()}")
            return False
        print(f"  [OK] Set GitHub Secret: {name}")
    return True


def copy_to_clipboard(text: str) -> bool:
    """Copy text to clipboard on Windows (clip) or macOS (pbcopy)."""
    for cmd in (["clip"], ["pbcopy"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, input=text, text=True, check=False)
            return True
    return False


def guide_github_secrets_interactive(repo: str, secrets_map: dict[str, str]) -> None:
    """Open GitHub Secrets page in browser and copy each value to clipboard one by one."""
    url = f"https://github.com/{repo}/settings/secrets/actions/new"
    print("\n========================================================")
    print("  PART 3: Add the 3 Secrets to GitHub (takes ~30 sec!)")
    print("========================================================")
    print(f"Opening: {url}\n")
    webbrowser.open(url)

    for idx, (name, val) in enumerate(secrets_map.items(), start=1):
        copied = copy_to_clipboard(val)
        status = "(ALREADY COPIED to your clipboard — just press Ctrl+V!)" if copied else f"Value: {val}"
        print(f"\n[{idx}/3] Secret Name:  {name}")
        print(f"      Secret Value: {status}")
        if idx < len(secrets_map):
            input("  --> Click 'Add secret' on GitHub, then click 'New repository secret' and press ENTER here...")
        else:
            input("  --> Click 'Add secret' on GitHub, then press ENTER to finish!")


def main() -> None:
    project_dir = Path(__file__).resolve().parent.parent
    secret_path = find_or_copy_client_secret(project_dir)

    print("\n[Part 2] Opening Google sign-in in your browser...")
    print("         If Google warns 'unverified app', click Advanced -> Go to History 101 -> Allow.\n")

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    raw = json.loads(secret_path.read_text(encoding="utf-8"))
    info = raw.get("installed") or raw.get("web") or {}

    secrets_map = {
        "YOUTUBE_CLIENT_ID": info.get("client_id", "").strip(),
        "YOUTUBE_CLIENT_SECRET": info.get("client_secret", "").strip(),
        "YOUTUBE_REFRESH_TOKEN": (creds.refresh_token or "").strip(),
    }

    if not all(secrets_map.values()):
        print("[!] Missing refresh token. Make sure you clicked 'Allow' and retry.")
        sys.exit(1)

    env_path = project_dir / ".env"
    update_env_file(env_path, secrets_map)
    print(f"\n[OK] Saved all 3 YouTube credentials locally to: {env_path}")

    if not try_push_secrets_with_gh(DEFAULT_GITHUB_REPO, secrets_map):
        guide_github_secrets_interactive(DEFAULT_GITHUB_REPO, secrets_map)

    print("\n========================================================")
    print("  ALL DONE! YouTube Auto-Upload is now ready!")
    print("========================================================\n")


if __name__ == "__main__":
    main()
