---
name: antigravity-manager
description: Manage Google Antigravity OAuth account rotator. Use for listing accounts with status, switching between accounts, enabling/disabling accounts, and refreshing tokens. Triggers on: /ag list, /ag switch, /ag disable, /ag enable, /ag refresh, checking antigravity account status, managing antigravity accounts.
---

# Antigravity Account Manager

Manage Google Antigravity OAuth accounts for model access (Claude, Gemini 3, etc.)

## Commands

| Command | Description |
|---------|-------------|
| `/ag list` | List all accounts with status (last used, errors, etc.) |
| `/ag switch [email]` | Switch to specific account or rotate to next |
| `/ag disable <email>` | Disable an account (won't be used in rotation) |
| `/ag enable <email>` | Re-enable a disabled account |
| `/ag refresh` | Force refresh all OAuth tokens |

## Usage

Run the Python script for each command:

```bash
python skills/antigravity-manager/scripts/ag_manager.py <command> [args]
```

### List Accounts
```bash
python skills/antigravity-manager/scripts/ag_manager.py list
```

### Switch Account
```bash
# Switch to specific account
python skills/antigravity-manager/scripts/ag_manager.py switch chairul.anam.pb@gmail.com

# Rotate to next account
python skills/antigravity-manager/scripts/ag_manager.py switch next
```

### Enable/Disable
```bash
python skills/antigravity-manager/scripts/ag_manager.py disable chairul.anam.pb@gmail.com
python skills/antigravity-manager/scripts/ag_manager.py enable chairul.anam.pb@gmail.com
```

### Refresh Tokens
```bash
python skills/antigravity-manager/scripts/ag_manager.py refresh
```

## Configuration

Auth profiles stored at: `~/.openclaw/agents/main/agent/auth-profiles.json`

The script reads/writes this file to manage account state.
