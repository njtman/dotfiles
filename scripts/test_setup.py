"""Smoke-test the real bootstrap against disposable homes."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class SetupTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="dotfiles-check-")
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.home = root / "home"
        self.home.mkdir()
        self.checkout = root.resolve() / "checkout with spaces"
        self.checkout.mkdir()
        for name in ("bootstrap", ".chezmoiroot", "home", "scripts", "agents", "skills"):
            source = REPO / name
            if source.is_dir():
                shutil.copytree(source, self.checkout / name, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(source, self.checkout / name)
        self.env = os.environ.copy()
        for name in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "TMUX", "ZDOTDIR", "VIMINIT", "EXINIT"):
            self.env.pop(name, None)
        self.env.update(HOME=str(self.home), TERM="xterm-256color", SHELL="/bin/sh")

    def run_command(self, *args, success=True):
        result = subprocess.run(args, env=self.env, cwd=self.home, capture_output=True, text=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result

    def bootstrap(self, *args, **kwargs):
        return self.run_command(str(self.checkout / "bootstrap"), *args, **kwargs)

    def test_fresh_install(self):
        self.bootstrap()
        self.assertEqual(list(self.home.iterdir()), [])
        self.bootstrap("--apply")
        self.assertEqual(self.bootstrap("--apply").stdout.strip(), "Managed files are up to date.")
        config_path = self.checkout / "chezmoi.toml"
        config_path.touch()
        diff = self.run_command(
            "chezmoi", "--config", str(config_path), "--source", str(self.checkout),
            "--destination", str(self.home), "--cache", str(self.checkout / "cache"),
            "--persistent-state", str(self.checkout / "state"), "--no-tty", "diff",
        )
        self.assertEqual(diff.stdout, "")
        config = self.home / ".config"
        self.run_command("zsh", "-ic", '[[ -n "$EDITOR" ]] && alias gc >/dev/null')
        self.run_command("zsh", "-f", "-c", 'PATH="$HOME/.local/bin:$PATH" mdpreview --help')
        self.run_command("vim", "-i", "NONE", "-es", "-u", str(self.home / ".vimrc"),
                         "+if !&number || !exists(':PlugInstall') || !empty(v:errmsg) | cquit | endif", "+qall!")
        self.run_command("nvim", "--headless", "-i", "NONE",
                         "+if !&number || !exists(':PlugInstall') || !empty(v:errmsg) | cquit | endif", "+qall!")
        tmux_config = config / "tmux/tmux.conf"
        tmux_local = tmux_config.with_suffix(".conf.local")
        self.env.update(TMUX_CONF=str(tmux_config), TMUX_CONF_LOCAL=str(tmux_local))
        server = ("tmux", "-S", str(self.home / "tmux.sock"), "-f", str(tmux_config))
        self.addCleanup(lambda: subprocess.run((*server, "kill-server"), env=self.env, capture_output=True))
        self.run_command(*server, "new-session", "-d", "/bin/sleep 30")
        result = self.run_command(*server, "show-environment", "-g", "TMUX_CONF_LOCAL")
        self.assertIn(str(config / "tmux/tmux.conf.local"), result.stdout)
        alacritty = config / "alacritty/alacritty.toml"
        self.run_command("python3", "-c",
                         "import sys, tomllib; "
                         "config = tomllib.load(open(sys.argv[1], 'rb')); "
                         "assert config['window']['startup_mode'] == 'Fullscreen'", str(alacritty))
        alacritty_command = shutil.which("alacritty")
        if alacritty_command:
            self.run_command(alacritty_command, "migrate", "--dry-run", "--config-file", str(alacritty))

    def test_global_links_and_git(self):
        personal = self.home / ".gitconfig"
        personal.write_text("[pull]\n\tff = false\n")
        instruction = self.home / ".claude/CLAUDE.md"
        instruction.parent.mkdir()
        instruction.write_text("private")
        self.bootstrap("--apply", success=False)
        self.assertEqual(instruction.read_text(), "private")
        instruction.unlink()
        self.bootstrap("--apply")
        for path in (instruction, self.home / ".codex/AGENTS.md"):
            self.assertTrue(path.is_symlink())
            self.assertEqual(path.resolve(), self.checkout / "agents/AGENTS.md")
        for provider in (".agents", ".claude"):
            for name in ("repo-setup", "repo-maintenance"):
                folder = self.home / provider / "skills" / name
                self.assertTrue(folder.is_symlink())
                self.assertEqual(folder.resolve(), self.checkout / "skills" / name)
                header = (folder / "SKILL.md").read_text().split("---\n", 2)[1]
                self.assertRegex(header, rf"^name: {name}\ndescription: [^\n]{{1,1024}}\n$")
        for key, value in (("pull.ff", "false"), ("fetch.prune", "true"), ("init.defaultBranch", "main")):
            self.assertEqual(self.run_command("git", "config", "--get", key).stdout.strip(), value)
        instruction.unlink()
        instruction.symlink_to(personal)
        self.bootstrap("--apply", success=False)
        self.bootstrap("--rollback", success=False)
        self.assertEqual(instruction.resolve(), personal.resolve())

    def test_skill_helpers(self):
        self.bootstrap("--apply")
        skills = self.home / ".agents/skills"
        configure = skills / "repo-setup/scripts/configure-repo.sh"
        check = skills / "repo-maintenance/scripts/check-branch.sh"
        fake = self.home / "gh"
        fake.write_text("""#!/bin/sh
case "$1 $2 $3" in
    "repo view --json") echo https://github.com/example/project ;;
    "api --method GET")
        enabled=false
        if test -f "$HOME/updated"; then enabled=true; fi
        others=true
        if test -f "$HOME/updated"; then others=false; fi
        echo example/project main "$enabled" "$enabled" true "$others" "$others" ;;
    "api --method PATCH")
        test ! -f "$HOME/updated" || exit 2
        test "$4" = repos/example/project || exit 2
        shift 4
        test "$1 $2 $3 $4" = '-F allow_squash_merge=true -F delete_branch_on_merge=true' || exit 2
        test "$5 $6 $7 $8 $9" = '-F allow_merge_commit=false -F allow_rebase_merge=false --jq' || exit 2
        touch "$HOME/updated" ;;
    "pr view 1") echo MERGED false main feature/test "$HEAD_SHA" "$MERGE_SHA" ;;
    *) exit 2 ;;
esac
""")
        fake.chmod(0o755)
        self.env.update(PATH=f"{self.home}:{self.env['PATH']}", GIT_CONFIG_NOSYSTEM="1")
        preview = self.run_command(configure, "--dry-run")
        self.assertIn("allow_rebase_merge=false", preview.stdout)
        self.assertFalse((self.home / "updated").exists())
        apply = (configure, "--apply", "example/project")
        self.assertIn("allow_merge_commit=false", self.run_command(*apply).stdout)
        self.assertIn("No changes needed", self.run_command(*apply).stdout)

        def git(*args):
            return self.run_command("git", "-C", self.home, *args).stdout.strip()

        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.invalid")
        git("commit", "--allow-empty", "-m", "base")
        git("switch", "-c", "feature/test")
        (self.home / "example").touch()
        git("add", "example")
        git("commit", "-m", "feature")
        self.env["HEAD_SHA"] = git("rev-parse", "HEAD")
        git("switch", "main")
        git("merge", "--squash", "feature/test")
        git("commit", "-m", "squashed")
        self.env["MERGE_SHA"] = git("rev-parse", "HEAD")
        git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertNotIn("feature/test", git("branch", "--merged"))
        command = (check, "1", "origin", "main")
        self.assertIn("Local candidate", self.run_command(*command).stdout)
        git("worktree", "add", "other", "feature/test")
        self.assertIn("worktree", self.run_command(*command, success=False).stderr)
        git("-C", "other", "commit", "--allow-empty", "-m", "unique")
        git("-C", "other", "switch", "--detach")
        self.assertIn("differs", self.run_command(*command, success=False).stderr)

    def test_managed_update_and_rollback(self):
        self.bootstrap("--apply")
        installed = self.home / ".vimrc"
        original = installed.read_text()
        source = self.checkout / "home/dot_vimrc"
        modified = original + 'set textwidth=80\n'
        source.write_text(modified)

        self.assertIn("Update: ~/.vimrc", self.bootstrap().stdout)
        self.assertEqual(installed.read_text(), original)
        self.bootstrap("--apply")
        self.assertEqual(installed.read_text(), modified)

        installed.write_text(modified + 'set tabstop=8\n')
        self.bootstrap("--apply", success=False)
        self.bootstrap("--rollback", success=False)
        installed.write_text(modified)
        self.bootstrap("--rollback")
        self.assertEqual(installed.read_text(), original)

    def test_legacy_and_rollback(self):
        (self.home / ".config").mkdir()
        (self.checkout / ".vim").mkdir()
        (self.checkout / ".tmux").mkdir()
        local = self.home / ".zshrc.local"
        unrelated = self.home / ".config/unrelated"
        local.write_text("export DOTFILES_LOCAL_CHECK=yes\n")
        unrelated.write_text("keep")
        (self.checkout / ".zshrc").write_text("# prior config\n")
        (self.home / "dotfiles").symlink_to(self.checkout)
        links = {
            ".config/nvim": self.checkout / ".vim",
            ".zshrc": self.checkout / ".zshrc",
            ".tmux.conf": self.checkout / ".tmux/.tmux.conf",
            ".tmux.conf.local": self.home / "dotfiles/.tmux.conf.local",
            ".alacritty.yml": self.home / "dotfiles/.alacritty.yml",
        }
        for name, target in links.items():
            if not target.exists():
                target.touch()
            (self.home / name).symlink_to(target)

        conflict = self.home / ".vimrc"
        conflict.write_text("unexpected")
        self.bootstrap("--apply", success=False)
        self.assertEqual(conflict.read_text(), "unexpected")
        self.assertFalse((self.home / ".dotfiles-backups").exists())
        conflict.unlink()
        conflict.symlink_to(unrelated)
        self.bootstrap("--apply", success=False)
        self.assertTrue(conflict.is_symlink())
        conflict.unlink()

        preview = self.bootstrap()
        self.assertIn("The legacy ~/.zshrc differs", preview.stdout)
        self.assertIn("Review before replacing legacy link: ~/.zshrc", preview.stdout)
        rejected = self.bootstrap("--apply", success=False)
        self.assertIn("The legacy ~/.zshrc differs", rejected.stderr)
        self.assertFalse((self.home / ".dotfiles-backups").exists())
        for name, target in links.items():
            self.assertEqual((self.home / name).readlink(), target)
        self.bootstrap("--apply", "--keep-legacy-zsh")
        self.assertEqual((self.home / ".zshrc").readlink(), links[".zshrc"])
        self.assertTrue((self.home / ".vimrc").is_file())
        self.bootstrap("--rollback")
        self.bootstrap("--apply", "--replace-legacy-zsh")
        self.assertFalse((self.home / ".zshrc").is_symlink())
        self.assertEqual(links[".zshrc"].read_text(), "# prior config\n")
        self.run_command("zsh", "-ic", '[[ "$DOTFILES_LOCAL_CHECK" == yes ]]')
        self.assertEqual((self.home / "dotfiles").readlink(), self.checkout)
        unexpected = self.home / ".config/nvim/unrelated"
        unexpected.write_text("keep")
        self.bootstrap("--rollback", success=False)
        self.assertEqual(unexpected.read_text(), "keep")
        unexpected.unlink()
        target = links[".alacritty.yml"]
        target.unlink()
        rejected = self.bootstrap("--rollback", success=False)
        self.assertIn("Restore the legacy symlink target before rolling back", rejected.stderr)
        self.assertFalse((self.home / ".zshrc").is_symlink())
        self.assertTrue((self.home / ".config/alacritty/alacritty.toml").is_file())
        target.touch()
        self.bootstrap("--rollback")
        for name, target in links.items():
            self.assertEqual((self.home / name).readlink(), target)
        self.assertEqual(local.read_text(), "export DOTFILES_LOCAL_CHECK=yes\n")
        self.assertEqual(unrelated.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
