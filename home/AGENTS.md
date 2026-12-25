# Managed files

Use chezmoi source naming under this directory. Keep Vim and Neovim entry points thin and share configuration under `dot_vim/dotfiles/`. Keep the pinned Oh My Tmux file verbatim and put personal settings in `tmux.conf.local`. Use runtime discovery and private local overrides for machine-specific shell and editor settings.

Run `scripts/check` after edits. Test migrations with an isolated home. Keep new or retired managed paths in sync with migration and rollback behavior.
