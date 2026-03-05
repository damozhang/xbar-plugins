# My xbar Plugins Collection - Agent Instructions

This document provides foundational mandates and architectural guidance for any AI agent or developer interacting with this repository. Adherence to these rules ensures technical integrity, security, and consistent UI behavior across all xbar plugins.

## Global Mandates

### 1. UI Constraints (xbar/BitBar)
- **Title Separator**: NEVER use the `|` character in the menu bar title (the first printed line). It is interpreted by xbar as a parameter delimiter. Always use ` / ` or whitespace as a separator (e.g., `C: 20% / X: 15%`).
- **Main Separator**: Use `print_bitbar_line("---")` for the primary divider in the dropdown menu.
- **Submenu Separators**: Use `print_bitbar_line("-----")` for horizontal lines within submenus.
- **Hierarchical Items**: Use `--` as a prefix for sub-items. (e.g., `Parent Item`, then `--Child Item`).
- **BitBar Print Function**: Standardize output formatting using a helper function similar to `print_bitbar_line(title, args)`:
  ```python
  def print_bitbar_line(title: str, args: List[str] = None):
      line_args = []
      if title != '-----':
          if args: line_args.extend(args)
          if line_args: title = title + '|'
      print(title + " ".join(line_args))
  ```

### 2. Security & Credentials
- **No Hardcoding**: ABSOLUTELY FORBIDDEN to hardcode API keys, session tokens, or personal info in the source code.
- **Credential Storage**: Prefer the following sources in order:
    1.  **xbar Variables**: Defined in the metadata block (`# <xbar.var>...`).
    2.  **External Config Files**: Standard local configuration paths (e.g., `~/.config/...`).
    3.  **Encrypted Vaults**: Keychain access (if available) or standard browser cookie databases.

### 3. Environment & Dependencies
- **PATH Management**: Always expand the `PATH` environment variable to include common Node.js and Homebrew locations (e.g., `/usr/local/bin`, `/opt/homebrew/bin`). xbar does not inherit user shell profiles.
- **Binary Calls**: When calling external tools like `npx`, `curl`, or `brew`, use absolute paths or handle `PATH` manually.

## Plugin Structure

Every new plugin should follow this template:

1.  **Metadata Block**: Essential for xbar to parse version, author, and variables.
2.  **Helper Functions**: Define `print_bitbar_line` and other core utilities.
3.  **Main Function**: Logic for fetching data and printing the xbar-compliant output.
4.  **Error Handling**: Wrap API calls in `try...except` and provide visual error indicators (e.g., `color=red`).

## Guidelines for Specific Categories

### AI & LLM Plugins
- Prefer fetching "Usage/Quota" via internal provider APIs.
- Prefer fetching "Token consumption" via standardized CLI tools like `ccusage`.

### System Plugins
- Use native macOS commands (e.g., `top`, `du`, `ps`) for minimal performance overhead.
- Ensure efficient refresh rates in the filename (e.g., `.1h.py` for hourly vs `.5m.py` for active monitoring).

## Development Workflow

- **Filename Rule**: Follow the `<name>.<refresh_rate>.<extension>` convention (e.g., `monitor.1h.py`).
- **Local Validation**: Run the script in the terminal first (`python3 script.py`) to verify stdout matches xbar's expectations.
- **Git Hygiene**: Do not stage or commit until manual verification is successful.
