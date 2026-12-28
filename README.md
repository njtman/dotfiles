# Dotfiles

Shell, editor, and terminal configuration for macOS, Ubuntu 24.04, and Debian 13. Chezmoi renders the files in `home/`.

## Set up macOS

Complete the fresh Mac prerequisites in the checklist below. From the checkout, run:

```sh
./bootstrap --packages
./bootstrap
./bootstrap --apply
```

Package installation is a separate step and skips upgrades on reruns. The default invocation previews destinations, replacements, and conflicts. Apply writes regular files at the default macOS paths for Zsh, Vim, Neovim, tmux, and Alacritty. For an older checkout at another path, pass `--legacy-root "/path/to/old checkout"` when previewing and applying.

### Manual setup checklist

- **Before bootstrap.** Install [Homebrew](https://brew.sh/) and clone this repository.
- **After applying the dotfiles.** Run `:PlugInstall` in Neovim and restart it to load the theme. If you also use standalone Vim, run `:PlugInstall` there too. Each editor has its own plugin directory.
- **Alacritty (optional).** Install the macOS app from the [Alacritty releases page](https://github.com/alacritty/alacritty/releases). Use version 0.13 or later for TOML support. The [Homebrew cask](https://formulae.brew.sh/cask/alacritty) is disabled. Bootstrap applies the Alacritty config.
- **Shell extras (optional).** Install Oh My Zsh in `~/.oh-my-zsh` if you use it. Install a Powerline font if your prompt or tmux theme needs its glyphs.

The former setup notes used these optional macOS key-repeat preferences:

```sh
defaults write -g InitialKeyRepeat -int 12
defaults write -g KeyRepeat -int 1
```

Keep machine-specific exports, work aliases, and environment settings in `~/.zshrc.local`, which loads after the managed shell config. Set `AGENDA_DIR` if you use the `a` agenda command. The optional `dotfiles` shortcut defaults to `~/dotfiles`. Set `DOTFILES_CHECKOUT` to point the shortcut elsewhere. Both editors source `~/.vimrc_local` when present.

To opt into a future work profile, add the line below to your private `~/.zshrc.local` and keep the profile in `~/.profile_work`.

```zsh
[[ ! -r "$HOME/.profile_work" ]] || source "$HOME/.profile_work"
```

## Set up Ubuntu 24.04 or Debian 13

Clone the repository and run these commands from the checkout.

```sh
./bootstrap --packages
./bootstrap
./bootstrap --apply
```

Package setup supports amd64 and arm64. The [APT package installer](scripts/install-apt) lists the APT dependencies, including Zsh, Neovim, Vim, tmux, Python 3, and ShellCheck. It installs only missing packages. If chezmoi is missing, it verifies the SHA-256 checksum of the pinned v2.68.1 release and installs the binary in `/usr/local/bin`. Package setup uses `sudo` when run as a regular user. Run the preview and apply as the user who will use the dotfiles.

Run `:PlugInstall` in Neovim and restart it to load the theme. Install Alacritty separately if you use it. For an isolated check of preview, apply, repeat apply, rollback, and config startup, run `scripts/check`.

In a fresh Debian 13 Hermes sandbox, run `./bootstrap --packages` and `scripts/check` from the checkout. Use a sandbox where package installation is allowed. The installer reuses any existing chezmoi and installs missing dependencies such as Vim and Neovim.

## Preview Markdown in Chrome

`mdpreview` opens a local, GitHub-inspired preview on macOS. It uses Python 3, Pandoc, and Google Chrome. Install Chrome separately. Use the macOS setup above to install the Brewfile dependencies and apply the executable to `~/.local/bin/mdpreview`.

From the Codex CLI prompt, type `!mdpreview` for the current directory's `PLAN.md`, or `!mdpreview README.md` for another file. From a terminal, use the same command without the leading `!`.

```sh
mdpreview
mdpreview 'docs/Architecture notes.md'
mdpreview --no-watch PLAN.md
mdpreview --help
```

Live previews refresh in the existing tab when you save, including when an editor replaces the file. They keep your scroll position and show the last good render if a file is temporarily unreadable. Each document can have its own tab. Repeating the command for an active preview reuses its session. The worker listens on an ephemeral localhost port and exits after about three minutes without browser activity. Close the tab when finished. If Chrome suspends a background tab and it disconnects, rerun the command to reopen it.

`--no-watch` opens a static snapshot with no server. Snapshots and live session records are stored in the private `mdpreview-<uid>` directory under the system temporary directory (normally `$TMPDIR` on macOS). Old snapshots are pruned on a later invocation after 24 hours. The source and checkout are untouched.

Rendering works offline. Local PNG, JPEG, GIF, WebP, and AVIF images up to 8 MiB can be embedded from the document's directory and its subdirectories. Heading anchors and manually clicked web links work. HTML, remote images, and cross-file relative links are filtered.

In Vim or Neovim, press `<Space>r` in normal mode to preview the current Markdown file. Save your edits to refresh the preview.

If Codex cannot find `mdpreview`, confirm `command -v mdpreview` works in the shell that starts Codex, then restart Codex so it inherits the PATH. If your session blocks the localhost listener, run the live preview from a regular terminal or use `!mdpreview --no-watch` if the session permits Chrome launches.

## Migrate and roll back

Apply recognizes configuration links from the old installer into this checkout or the explicit legacy checkout. It preserves the optional `~/dotfiles` checkout alias. It backs up the affected paths, including each legacy link, under `~/.dotfiles-backups/`. It stops on unexpected links or files and on edits to previously applied files. Review those paths before moving them aside or incorporating the edits into the managed configuration.

When a legacy `~/.zshrc` differs from the managed shell config, preview prints a command to compare them and plain apply stops. Use `./bootstrap --apply --keep-legacy-zsh` to migrate the other configs while keeping the existing shell active. After reviewing the diff and moving any settings you still need into `~/.zshrc.local`, use `./bootstrap --apply --replace-legacy-zsh` to finish the shell migration.

```sh
./bootstrap --rollback
```

Rollback restores the most recent completed apply. It stops if affected paths have changed since apply or if restoring a saved symlink would leave it dangling. Backups contain private configuration.

The legacy top-level files and `install.sh` have been retired. Use `./bootstrap` for setup. If you still have links into an old checkout, preview and apply from the current checkout with `--legacy-root "/path/to/old checkout"` as needed. If a rollback needs a removed target, restore it at the original path before retrying. The last tracked legacy files are available at commit `9c448dd`. For example, from the original checkout use `git restore --source=9c448dd -- .zshrc` to recover that target.

## Validate

Run `scripts/check` after package setup. It runs shell syntax checks and ShellCheck, then uses disposable homes to exercise preview, apply, rerun, conflict handling, rollback, and config startup. It parses the installed Alacritty TOML with Python 3.11 or later and uses the Alacritty CLI's migration dry run if available.

To preview manually in an empty home:

```sh
scratch=$(mktemp -d)
./bootstrap --home "$scratch"
```

## Agent discovery

Codex and Claude Code are optional manual installs. Launch the CLI from the checkout and sign in when prompted. Keep credentials outside the repository.

- **Codex CLI.** Install for macOS or Linux, then run `codex`. [Official setup instructions](https://developers.openai.com/codex/cli)
- **Claude Code.** Install for macOS or Linux, then run `claude`. [Official setup instructions](https://code.claude.com/docs/en/setup#install-claude-code)

- **Codex** reads root and scoped `AGENTS.md` files and discovers `review-dotfiles` through `.agents/skills/`.
- **Claude Code** imports `AGENTS.md` through `CLAUDE.md`. Invoke `/review-dotfiles` from the project to use the skill exposed through `.claude/skills/`.
- **Hermes** reads `AGENTS.md` when launched from the repository root. For Hermes versions with project skills, run `hermes skills trust` from the root to enable the skill in `.agents/skills/`. On older versions, open `skills/review-dotfiles/SKILL.md` directly.

Each agent can run `scripts/check` without applying to the live home.

## Follow-ups

- [Evaluate Nix for reproducible project environments](https://github.com/njtman/dotfiles/issues/5)
- [Evaluate Linux support after macOS verification](https://github.com/njtman/dotfiles/issues/6)
