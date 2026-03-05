# My xbar Plugins Collection

A personal collection of custom [xbar-plugins](https://github.com/damozhang/xbar-plugins) plugins for macOS, focusing on AI productivity, system monitoring, and developer workflows.

## Plugins List

| Plugin File                            | Description                                                   | Language | Prerequisites     |
| :------------------------------------- | :------------------------------------------------------------ | :------- | :---------------- |
| [`llm_quota.5m.py`](./llm_quota.5m.py) | Monitor Claude.ai & Codex usage quotas and token consumption. | Python 3 | `ccusage`, `node` |

---

## Installation

1. Download the desired plugin file (e.g., `llm_quota.5m.py`).
2. Move it to your xbar plugins directory:
   ```bash
   cp <plugin_file> "~/Library/Application Support/xbar/plugins/"
   chmod +x "~/Library/Application Support/xbar/plugins/<plugin_file>"
   ```
3. Refresh your xbar plugins.

## Configuration

Plugins often use **xbar variables** for configuration. You can set these directly within the xbar menu:

- Click on the plugin in your menu bar.
- Go to **Variables...** (or the gear icon).
- Enter your settings (e.g., `VAR_CLAUDE_SESSION`).

---

## Development

If you're an AI agent or a developer looking to contribute or modify these plugins, please refer to [**AGENT.md**](./AGENT.md) for architectural guidelines and UI standards.

## Credits & Inspiration

- [xbar-plugins](https://github.com/matryer/xbar-plugins)
- [tizee/dotfiles](https://github.com/tizee/dotfiles)
- [ccusage](https://github.com/ryoppippi/ccusage)

## License

[MIT](./LICENSE) (or your preferred license)
