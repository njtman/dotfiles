# Dotfiles

macOS shell, editor, and terminal configuration. Homebrew Bundle installs the CLI tools and chezmoi renders the files in `home/`.

## Set up macOS

Install [Homebrew](https://brew.sh/) and clone this repository. From the checkout, run:

```sh
./bootstrap --packages
./bootstrap
./bootstrap --apply
```

Package installation is a separate step and skips upgrades on reruns. The default invocation previews destinations, replacements, and conflicts. Apply writes regular files at the default macOS paths for Zsh, Vim, Neovim, tmux, and Alacritty. For an older checkout at another path, pass `--legacy-root "/path/to/old checkout"` when previewing and applying.

Run `:PlugInstall` in Vim and Neovim to populate each editor's plugin directory, then restart to load the theme. Existing plugin checkouts in the old source tree remain available for rollback.

Oh My Zsh, Powerline fonts, Alacritty, and iTerm2 are optional. Use Alacritty 0.13 or later for TOML support. Import `iterm-profile.json` from iTerm2's profile settings if desired. The former setup notes used these optional macOS key-repeat preferences:

```sh
defaults write -g InitialKeyRepeat -int 12
defaults write -g KeyRepeat -int 1
```

Keep machine-specific exports, work aliases, and environment settings in `~/.zshrc.local`, which loads after the managed shell config. Set `AGENDA_DIR` if you use the `a` agenda command. The optional `dotfiles` shortcut defaults to `~/dotfiles`. Set `DOTFILES_CHECKOUT` to point the shortcut elsewhere. Both editors source `~/.vimrc_local` when present.

To opt into a future work profile, add the line below to your private `~/.zshrc.local` and keep the profile in `~/.profile_work`.

```zsh
[[ ! -r "$HOME/.profile_work" ]] || source "$HOME/.profile_work"
```

## Migrate and roll back

Apply recognizes configuration links from the old installer into this checkout or the explicit legacy checkout. It preserves the optional `~/dotfiles` checkout alias. It backs up the affected paths, including each legacy link, under `~/.dotfiles-backups/`. It stops on unexpected links or files and on edits to previously applied files. Review those paths before moving them aside or incorporating the edits into the managed configuration.

When a legacy `~/.zshrc` differs from the managed shell config, preview prints a command to compare them and plain apply stops. Use `./bootstrap --apply --keep-legacy-zsh` to migrate the other configs while keeping the existing shell active. After reviewing the diff and moving any settings you still need into `~/.zshrc.local`, use `./bootstrap --apply --replace-legacy-zsh` to finish the shell migration.

```sh
./bootstrap --rollback
```

Rollback restores the most recent completed apply. It stops if affected paths have changed since apply. Backups contain private configuration. Keep the old checkout and nested tmux targets available while you may need to restore the links. Root-level legacy config files are retained for that purpose. `install.sh` forwards to the preview-first bootstrap. Package changes are managed separately with Homebrew.

## Validate

Run `scripts/check` with the Brewfile tools available. It runs shell syntax checks and ShellCheck, then uses disposable homes to exercise preview, apply, rerun, conflict handling, rollback, and config startup. It parses the installed Alacritty TOML with Python 3.11 or later and uses the Alacritty CLI's migration dry run if available.

To preview manually in an empty home:

```sh
scratch=$(mktemp -d)
./bootstrap --home "$scratch"
```

## Agent discovery

- **Codex** reads root and scoped `AGENTS.md` files and discovers `review-dotfiles` through `.agents/skills/`.
- **Claude Code** imports `AGENTS.md` through `CLAUDE.md`. Invoke `/review-dotfiles` from the project to use the skill exposed through `.claude/skills/`.
- **Hermes** reads `AGENTS.md` when launched from the repository root. For Hermes versions with project skills, run `hermes skills trust` from the root to enable the skill in `.agents/skills/`. On older versions, open `skills/review-dotfiles/SKILL.md` directly.

Each agent can run `scripts/check` without applying to the live home.

## Follow-ups

- [Evaluate Nix for reproducible project environments](https://github.com/njtman/dotfiles/issues/5)
- [Evaluate Linux support after macOS verification](https://github.com/njtman/dotfiles/issues/6)
