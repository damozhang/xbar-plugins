#!/usr/bin/env python3

# <xbar.title>LLM Quota Checker</xbar.title>
# <xbar.version>v0.1</xbar.version>
# <xbar.author>Wei</xbar.author>
# <xbar.author.github>https://github.com/damozhang/xbar-plugins</xbar.author.github>
# <xbar.desc>Displays usage quotas and token usage for Claude.ai and Codex (ChatGPT) in your menu bar.</xbar.desc>
# <xbar.dependencies>python3, node</xbar.dependencies>
# <xbar.var>string(VAR_PROFILE=""): Firefox profile name (optional).</xbar.var>
# <xbar.var>string(VAR_CLAUDE_SESSION=""): Claude sessionKey (sk-ant-sid01-...). Manual input for Safari users.</xbar.var>

import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import glob
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional, Dict, Tuple, List

# ============================================================================
# Core Logic
# ============================================================================

def format_number(num):
    """Formats a number into a human-readable string with K/M suffixes."""
    if num >= 1000000:
        return f"{num / 1000000:.1f}M"
    if num >= 1000:
        return f"{num / 1000:.1f}K"
    return str(num)

def p(t: str, a: List[str] = None):
    """Concise xbar output helper."""
    print(f"{t}{'|' + ' '.join(a) if a and t != '-----' else ''}")

class CookieManager:
    def __init__(self, profile: Optional[str] = None):
        self.profile = profile or os.environ.get("VAR_PROFILE")

    def get_profiles_dir(self) -> Path:
        home = Path.home()
        if sys.platform == "darwin":
            return home / "Library/Application Support/Firefox/Profiles"
        return home / ".mozilla/firefox"

    def find_profiles(self) -> List[Path]:
        profiles_dir = self.get_profiles_dir()
        if not profiles_dir.exists():
            return []
        profiles = [p for p in profiles_dir.iterdir() if p.is_dir() and (p / "cookies.sqlite").exists()]
        profiles.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return profiles

    def extract_cookies(self, cookies_db: Path, host_pattern: str) -> Dict[str, str]:
        cookies = {}
        import tempfile
        import shutil
        with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            try:
                shutil.copy2(cookies_db, tmp_path)
                conn = sqlite3.connect(tmp_path)
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT name, value FROM moz_cookies WHERE host = ? OR host LIKE ? ORDER BY expiry DESC",
                    (host_pattern, f"%.{host_pattern}"),
                )
                for name, value in cursor.fetchall():
                    if name not in cookies:
                        cookies[name] = value
                conn.close()
            finally:
                try: tmp_path.unlink()
                except: pass
        return cookies

    def get_cookies_for_provider(self, host_pattern: str) -> Optional[str]:
        profiles_dir = self.get_profiles_dir()
        if self.profile:
            profiles = [profiles_dir / self.profile]
        else:
            profiles = self.find_profiles()

        for prof in profiles:
            cookies_db = prof / "cookies.sqlite"
            if not cookies_db.exists(): continue
            cookies = self.extract_cookies(cookies_db, host_pattern)
            if cookies:
                return "; ".join(f"{k}={v}" for k, v in cookies.items())
        return None

def curl_request(url: str, headers: Dict[str, str], timeout: int = 15) -> Dict:
    cmd = ["curl", "-s", "-L", "--http1.1"]
    for k, v in headers.items():
        cmd.extend(["-H", f"{k}: {v}"])
    cmd.extend(["--max-time", str(timeout), url])
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise Exception(f"curl failed: {result.stderr}")
    return json.loads(result.stdout)

def _select_organization(orgs: list) -> dict:
    if not orgs: raise Exception("No organizations found")
    for org in orgs:
        caps = [c.lower() for c in org.get("capabilities", [])]
        if "chat" in caps: return org
    for org in orgs:
        caps = [c.lower() for c in org.get("capabilities", [])]
        if caps != ["api"]: return org
    return orgs[0]

def get_claude_quota(cookie_header: str) -> Dict:
    base_url = "https://claude.ai/api"
    headers = {
        "Cookie": cookie_header,
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    orgs_data = curl_request(f"{base_url}/organizations", headers)
    orgs = orgs_data if isinstance(orgs_data, list) else [orgs_data]
    org = _select_organization(orgs)
    usage = curl_request(f"{base_url}/organizations/{org['uuid']}/usage", headers)
    return usage

def get_codex_quota() -> Dict:
    auth_file = Path.home() / ".codex" / "auth.json"
    if not auth_file.exists():
        raise Exception("Codex auth.json not found")
    auth_data = json.loads(auth_file.read_text())

    access_token = None
    account_id = None

    if "tokens" in auth_data:
        tokens = auth_data.get("tokens", {})
        access_token = tokens.get("access_token")
        account_id = tokens.get("account_id")

    if not access_token:
        access_token = auth_data.get("access_token")
    if not account_id:
        account_id = auth_data.get("account_id")

    if not access_token:
        raise Exception("No access_token found")

    if not account_id:
        import base64
        try:
            parts = access_token.split(".")
            if len(parts) >= 2:
                payload = parts[1]
                payload += "=" * (4 - len(payload) % 4)
                account_id = json.loads(base64.b64decode(payload)).get("chatgpt_account_id")
        except: pass

    if not account_id:
        raise Exception("No account_id found")

    headers = {
        "Authorization": f"Bearer {access_token}",
        "ChatGPT-Account-Id": account_id,
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    }
    return curl_request("https://chatgpt.com/backend-api/wham/usage", headers)

def get_token_usage(package: str) -> dict[str, Any]:
    """Fetches usage statistics using `npx package@latest -j`."""
    try:
        env = os.environ.copy()
        common_paths = [
            "/usr/local/bin", "/usr/bin", "/bin", "/opt/homebrew/bin",
            os.path.expanduser("~/.nvm/versions/node/*/bin"),
            os.path.expanduser("~/node_modules/.bin"),
        ]
        expanded_paths = []
        for path in common_paths:
            if "*" in path: expanded_paths.extend(glob.glob(path))
            elif os.path.exists(path): expanded_paths.append(path)
        current_path = env.get("PATH", "")
        for path in expanded_paths:
            if path not in current_path: current_path = f"{path}:{current_path}"
        env["PATH"] = current_path

        result = subprocess.run(
            ["npx", package, "-j"],
            capture_output=True, text=True, timeout=30, check=False, env=env,
        )
        if result.returncode == 0:
            return json.loads(result.stdout)
        return {"error": f"Failed with code {result.returncode}"}
    except Exception as e:
        return {"error": str(e)}

def print_token_details(data: dict, today_str: str, prefix: str = "--"):
    """Prints token details using concise helper p."""
    if not data or "error" in data:
        p(f"{prefix}Token data unavailable")
        return

    today_usage = None
    for day in data.get("daily", []):
        if day.get("date") == today_str:
            today_usage = day
            break

    if today_usage:
        total_tokens = today_usage.get("totalTokens", 0)
        p(f"{prefix}Today ({today_str})")
        p(f"{prefix}Total Tokens: {format_number(total_tokens)} tokens")
        p(f"{prefix}Input: {format_number(today_usage.get('inputTokens', 0))}")
        p(f"{prefix}Output: {format_number(today_usage.get('outputTokens', 0))}")
        if "totalCost" in today_usage:
            p(f"{prefix}Cost: ${today_usage.get('totalCost', 0):.2f}")
    else:
        p(f"{prefix}No usage today")

    totals = data.get("totals", {})
    p(f"{prefix}Total (All Time): {format_number(totals.get('totalTokens', 0))}")
    if "totalCost" in totals:
        p(f"{prefix}Total Cost: ${totals.get('totalCost', 0):.2f}")

# ============================================================================
# Main Execution
# ============================================================================

def main():
    cm = CookieManager()
    summary = []
    today_str = datetime.now().strftime("%Y-%m-%d")

    # 1. Fetch Claude Data
    claude_quota_lines = []
    claude_used_pct = 0
    try:
        manual_session = os.environ.get("VAR_CLAUDE_SESSION")
        claude_cookie = f"sessionKey={manual_session}" if manual_session else cm.get_cookies_for_provider("claude.ai")
        if not claude_cookie or "sessionKey=" not in claude_cookie:
            claude_quota_lines.append("--No sessionKey found")
        else:
            claude_data = get_claude_quota(claude_cookie)
            five_hour = claude_data.get("five_hour", {})
            claude_used_pct = five_hour.get("utilization", 0)
            summary.append(f"C: {claude_used_pct:.0f}%")
            claude_quota_lines.append(f"--Quota Usage (5h): {claude_used_pct:.1f}%")
            resets_at = five_hour.get("resets_at")
            if resets_at:
                dt = datetime.fromisoformat(resets_at.replace("Z", "+00:00"))
                local_dt = dt.astimezone()
                claude_quota_lines.append(f"--Resets at: {local_dt.strftime('%H:%M')}")
    except Exception as e:
        claude_quota_lines.append(f"--Quota Error: {type(e).__name__}")

    # 2. Fetch Codex Data
    codex_quota_lines = []
    codex_used_pct = 0
    try:
        codex_data = get_codex_quota()
        rate_limit = codex_data.get("rate_limit", {})
        primary = rate_limit.get("primary_window", {})
        codex_used_pct = primary.get("used_percent", 0)
        summary.append(f"X: {codex_used_pct:.0f}%")
        codex_quota_lines.append(f"--Quota Usage: {codex_used_pct:.1f}%")
        reset_at = primary.get("reset_at", 0)
        if reset_at:
            local_dt = datetime.fromtimestamp(reset_at)
            codex_quota_lines.append(f"--Resets at: {local_dt.strftime('%H:%M')}")
        codex_quota_lines.append(f"--Plan: {codex_data.get('plan_type', 'unknown')}")
    except Exception as e:
        codex_quota_lines.append(f"--Quota Error: {type(e).__name__}")

    # 3. Print Title
    p(" / ".join(summary) if summary else "LLM Quota")
    p("---")

    # 4. Claude Section
    p("Claude Code")
    for line in claude_quota_lines:
        color = "red" if "Error" in line or "No sessionKey" in line else "black"
        p(line, [f"color={color}"])

    p("-----")
    claude_tokens = get_token_usage("ccusage@latest")
    print_token_details(claude_tokens, today_str)

    p("---")

    # 5. Codex Section
    p("Codex")
    for line in codex_quota_lines:
        color = "red" if "Error" in line else "black"
        p(line, [f"color={color}"])

    p("-----")
    codex_tokens = get_token_usage("@ccusage/codex@latest")
    print_token_details(codex_tokens, today_str)

    p("---")
    p("Refresh", ["refresh=true"])

if __name__ == "__main__":
    main()
