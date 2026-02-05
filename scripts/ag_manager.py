#!/usr/bin/env python3
"""
Antigravity Account Manager
Manage Google Antigravity OAuth accounts for OpenClaw.
"""

import json
import sys
import os
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import base64

# Config
AUTH_PROFILES_PATH = Path.home() / ".openclaw/agents/main/agent/auth-profiles.json"
PROVIDER = "google-antigravity"
TOKEN_URL = "https://oauth2.googleapis.com/token"

# OAuth credentials (same as OpenClaw plugin)
CLIENT_ID = base64.b64decode(
    "MTA3MTAwNjA2MDU5MS10bWhzc2luMmgyMWxjcmUyMzV2dG9sb2poNGc0MDNlcC5hcHBzLmdvb2dsZXVzZXJjb250ZW50LmNvbQ=="
).decode()
CLIENT_SECRET = base64.b64decode("R09DU1BYLUs1OEZXUjQ4NkxkTEoxbUxCOHNYQzR6NnFEQWY=").decode()


def load_profiles():
    """Load auth profiles from JSON file."""
    if not AUTH_PROFILES_PATH.exists():
        print(f"❌ Auth profiles not found: {AUTH_PROFILES_PATH}")
        sys.exit(1)
    
    with open(AUTH_PROFILES_PATH, "r") as f:
        return json.load(f)


def save_profiles(data):
    """Save auth profiles to JSON file."""
    with open(AUTH_PROFILES_PATH, "w") as f:
        json.dump(data, f, indent=2)
    print("✅ Profiles saved")


def get_antigravity_accounts(data):
    """Extract antigravity accounts from profiles."""
    accounts = {}
    for key, profile in data.get("profiles", {}).items():
        if profile.get("provider") == PROVIDER:
            email = profile.get("email", key.split(":")[-1])
            accounts[email] = {
                "key": key,
                "profile": profile,
                "stats": data.get("usageStats", {}).get(key, {}),
                "disabled": profile.get("disabled", False)
            }
    return accounts


def format_timestamp(ms):
    """Format millisecond timestamp to readable string."""
    if not ms:
        return "Never"
    dt = datetime.fromtimestamp(ms / 1000)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def format_relative(ms):
    """Format timestamp as relative time."""
    if not ms:
        return "Never"
    now = datetime.now().timestamp() * 1000
    diff = (now - ms) / 1000  # seconds
    
    if diff < 60:
        return f"{int(diff)}s ago"
    elif diff < 3600:
        return f"{int(diff/60)}m ago"
    elif diff < 86400:
        return f"{int(diff/3600)}h ago"
    else:
        return f"{int(diff/86400)}d ago"


def cmd_list():
    """List all antigravity accounts with status."""
    data = load_profiles()
    accounts = get_antigravity_accounts(data)
    last_good = data.get("lastGood", {}).get(PROVIDER, "")
    
    if not accounts:
        print("❌ No Antigravity accounts found")
        return
    
    print(f"\n📊 **Antigravity Accounts** ({len(accounts)} total)\n")
    print("-" * 70)
    
    for email, info in accounts.items():
        key = info["key"]
        stats = info["stats"]
        profile = info["profile"]
        disabled = info["disabled"]
        is_active = key == last_good
        
        # Status indicators
        status = "🟢 ACTIVE" if is_active else ("🔴 DISABLED" if disabled else "⚪ STANDBY")
        
        # Token expiry
        expires = profile.get("expires", 0)
        expires_dt = datetime.fromtimestamp(expires / 1000) if expires else None
        now = datetime.now()
        if expires_dt:
            if expires_dt < now:
                token_status = "🔴 EXPIRED"
            elif (expires_dt - now).total_seconds() < 300:
                token_status = "🟡 EXPIRING"
            else:
                token_status = "🟢 VALID"
        else:
            token_status = "❓ UNKNOWN"
        
        # Usage stats
        last_used = format_relative(stats.get("lastUsed"))
        error_count = stats.get("errorCount", 0)
        last_failure = stats.get("lastFailureAt")
        
        print(f"\n**{email}**")
        print(f"  Status:       {status}")
        print(f"  Token:        {token_status} (expires: {format_timestamp(expires)})")
        print(f"  Project:      {profile.get('projectId', 'N/A')}")
        print(f"  Last Used:    {last_used}")
        print(f"  Errors:       {error_count}" + (f" (last: {format_relative(last_failure)})" if last_failure else ""))
    
    print("\n" + "-" * 70)
    print(f"Active account: {last_good or 'None'}")


def cmd_switch(target):
    """Switch to specific account or next in rotation."""
    data = load_profiles()
    accounts = get_antigravity_accounts(data)
    
    if not accounts:
        print("❌ No Antigravity accounts found")
        return
    
    # Filter out disabled accounts for rotation
    available = {e: a for e, a in accounts.items() if not a["disabled"]}
    
    if not available:
        print("❌ All accounts are disabled")
        return
    
    current = data.get("lastGood", {}).get(PROVIDER, "")
    
    if target == "next":
        # Rotate to next account
        emails = list(available.keys())
        try:
            current_email = current.split(":")[-1]
            idx = emails.index(current_email)
            next_idx = (idx + 1) % len(emails)
        except (ValueError, IndexError):
            next_idx = 0
        
        target_email = emails[next_idx]
    else:
        # Switch to specific account
        target_email = target
        if target_email not in accounts:
            print(f"❌ Account not found: {target_email}")
            print(f"Available: {', '.join(accounts.keys())}")
            return
        
        if accounts[target_email]["disabled"]:
            print(f"⚠️ Account is disabled: {target_email}")
            print("Use '/ag enable' first")
            return
    
    target_key = accounts[target_email]["key"]
    
    if "lastGood" not in data:
        data["lastGood"] = {}
    data["lastGood"][PROVIDER] = target_key
    
    save_profiles(data)
    print(f"✅ Switched to: {target_email}")


def cmd_disable(email):
    """Disable an account."""
    data = load_profiles()
    accounts = get_antigravity_accounts(data)
    
    if email not in accounts:
        print(f"❌ Account not found: {email}")
        return
    
    key = accounts[email]["key"]
    data["profiles"][key]["disabled"] = True
    
    # If this was the active account, switch to another
    current = data.get("lastGood", {}).get(PROVIDER, "")
    if current == key:
        available = [e for e, a in accounts.items() if e != email and not a["disabled"]]
        if available:
            data["lastGood"][PROVIDER] = accounts[available[0]]["key"]
            print(f"⚠️ Switched active to: {available[0]}")
    
    save_profiles(data)
    print(f"✅ Disabled: {email}")


def cmd_enable(email):
    """Enable a disabled account."""
    data = load_profiles()
    accounts = get_antigravity_accounts(data)
    
    if email not in accounts:
        print(f"❌ Account not found: {email}")
        return
    
    key = accounts[email]["key"]
    if "disabled" in data["profiles"][key]:
        del data["profiles"][key]["disabled"]
    
    save_profiles(data)
    print(f"✅ Enabled: {email}")


def refresh_token(profile):
    """Refresh OAuth token for a profile."""
    refresh = profile.get("refresh")
    if not refresh:
        return None, "No refresh token"
    
    try:
        body = urlencode({
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": refresh,
            "grant_type": "refresh_token"
        }).encode()
        
        req = Request(TOKEN_URL, data=body, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        
        with urlopen(req, timeout=30) as resp:
            result = json.loads(resp.read().decode())
        
        new_access = result.get("access_token")
        new_refresh = result.get("refresh_token", refresh)
        expires_in = result.get("expires_in", 3600)
        
        # Calculate expiry (current time + expires_in - 5 min buffer)
        import time
        expires = int(time.time() * 1000) + (expires_in * 1000) - (5 * 60 * 1000)
        
        return {
            "access": new_access,
            "refresh": new_refresh,
            "expires": expires
        }, None
        
    except Exception as e:
        return None, str(e)


def cmd_refresh():
    """Force refresh all OAuth tokens."""
    data = load_profiles()
    accounts = get_antigravity_accounts(data)
    
    if not accounts:
        print("❌ No Antigravity accounts found")
        return
    
    print(f"\n🔄 Refreshing {len(accounts)} accounts...\n")
    
    success = 0
    failed = 0
    
    for email, info in accounts.items():
        key = info["key"]
        profile = info["profile"]
        
        print(f"  {email}... ", end="", flush=True)
        
        new_tokens, error = refresh_token(profile)
        
        if new_tokens:
            data["profiles"][key]["access"] = new_tokens["access"]
            data["profiles"][key]["refresh"] = new_tokens["refresh"]
            data["profiles"][key]["expires"] = new_tokens["expires"]
            print("✅")
            success += 1
        else:
            print(f"❌ {error}")
            failed += 1
    
    save_profiles(data)
    print(f"\n📊 Results: {success} refreshed, {failed} failed")


def main():
    if len(sys.argv) < 2:
        print("""
Antigravity Account Manager

Usage:
  ag_manager.py list              - List all accounts with status
  ag_manager.py switch [email]    - Switch to account (or 'next')
  ag_manager.py disable <email>   - Disable an account
  ag_manager.py enable <email>    - Enable an account
  ag_manager.py refresh           - Force refresh all tokens
""")
        sys.exit(0)
    
    cmd = sys.argv[1].lower()
    
    if cmd == "list":
        cmd_list()
    elif cmd == "switch":
        target = sys.argv[2] if len(sys.argv) > 2 else "next"
        cmd_switch(target)
    elif cmd == "disable":
        if len(sys.argv) < 3:
            print("❌ Email required")
            sys.exit(1)
        cmd_disable(sys.argv[2])
    elif cmd == "enable":
        if len(sys.argv) < 3:
            print("❌ Email required")
            sys.exit(1)
        cmd_enable(sys.argv[2])
    elif cmd == "refresh":
        cmd_refresh()
    else:
        print(f"❌ Unknown command: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
