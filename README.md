# ai-cli

![ai-cli banner with a command prompt inside a speech bubble](assets/banner.svg)

**Chat with [OpenRouter](https://openrouter.ai/) models from your terminal.** Stream Markdown replies, switch models mid-chat, and save conversations as Markdown.

[Download](#download) · [First chat](#first-chat) · [Commands](#commands) · [Install with pipx](#install-with-pipx-instead)

## Download

[Release v0.2.0](https://github.com/slawti/ai-cli/releases/tag/v0.2.0) · [SHA256SUMS](https://github.com/slawti/ai-cli/releases/download/v0.2.0/SHA256SUMS)

| Platform | x86-64 binary |
| --- | --- |
| Windows | [ai-cli-windows-x86_64.exe](https://github.com/slawti/ai-cli/releases/download/v0.2.0/ai-cli-windows-x86_64.exe) |
| Linux (glibc 2.35+) | [ai-cli-linux-x86_64](https://github.com/slawti/ai-cli/releases/download/v0.2.0/ai-cli-linux-x86_64) |

The binaries bundle Python. Save your binary and `SHA256SUMS` in the same folder, then open a terminal there.

### Windows (PowerShell)

```powershell
$name = 'ai-cli-windows-x86_64.exe'
$sum = Get-Content ./SHA256SUMS | Where-Object { $_.EndsWith("  $name") }
if (-not $sum -or (Get-FileHash -Algorithm SHA256 -LiteralPath $name).Hash -ne ($sum -split '\s+')[0]) {
    throw 'SHA-256 verification failed'
}
```

If verification succeeds, launch:

```powershell
.\ai-cli-windows-x86_64.exe
```

### Linux

Verify the Linux entry and launch only if it reports `OK`:

```bash
grep '  ai-cli-linux-x86_64$' SHA256SUMS | sha256sum --check - &&
  chmod +x ai-cli-linux-x86_64 && ./ai-cli-linux-x86_64
```

## First chat

1. Get an [OpenRouter API key](https://openrouter.ai/keys). You'll need an internet connection.
2. At the first-run prompt, paste your key and press Enter. Input is hidden. The CLI saves the key in `~/.ai-cli/.env`; keep that file private. If you already set `OPENROUTER_API_KEY`, the prompt is skipped.
3. Type `Explain what a shell does in two sentences.` and press Enter. The reply streams in the terminal. The default model is `openrouter/free`; individual models are subject to availability and pricing.

```mermaid
flowchart LR
    Launch[Launch in a terminal] --> Key[Enter or reuse API key]
    Key --> Prompt[Send a message]
    Prompt --> Reply[Stream the OpenRouter reply]
```

The fullscreen interface is the default in an interactive terminal. Pass `--no-tui` for the inline prompt. Project `.env` files are ignored unless you pass `--project-env` in a trusted project.

## Commands

| Command | What it does |
| --- | --- |
| `/help` | Show available commands. |
| `/models --free` | Browse free models. |
| `/model <id>` | Switch models without starting a new conversation. |
| `/save [file]` | Export the conversation as Markdown, excluding the system prompt. |
| `/clear` | Clear the conversation and reset token counters. |
| `/exit` | Quit. |

## Install with pipx instead

Use this route if you prefer a Python-managed install or your system cannot run the x86-64 binary. It requires Python 3.10+, Git, and [pipx](https://pipx.pypa.io/stable/installation/).

```text
pipx install git+https://github.com/slawti/ai-cli.git@v0.2.0
ai-cli
```

If `ai-cli` is not on your PATH, run `pipx ensurepath` and reopen your terminal.

## License

[MIT](LICENSE). Independent client; not affiliated with OpenRouter or any model provider.
