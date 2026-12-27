# Dotfiles

This is a macOS and Linux dotfiles repository. Edit the chezmoi source in `home/` and read `home/AGENTS.md` before changing the managed files. Keep macOS packages in `Brewfile` and Ubuntu and Debian packages in `scripts/install-apt`.

Run `scripts/check` from the repository root. It validates files and exercises setup in a temporary home. Use `./bootstrap --home "$scratch"` for a preview against an existing temporary directory.

Apply to a live home, install packages, or roll back a live configuration only when explicitly requested. Inspect symlinks before editing their targets. Keep `.zshrc.local`, `.vimrc_local`, `.profile_work`, backup contents, and credentials out of Git and tool output. Use the `review-dotfiles` skill for a read-only review.
