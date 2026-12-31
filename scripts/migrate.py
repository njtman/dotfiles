"""Render the chezmoi source and migrate a home with recoverable backups."""

import argparse
import contextlib
import filecmp
import fcntl
import json
import os
from pathlib import Path
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time

REPO = Path(__file__).resolve().parents[1]
LEGACY = {
    ".alacritty.yml": (".alacritty.yml",),
    ".config/nvim": (".vim", "nvim"),
    ".tmux.conf": (".tmux.conf", ".tmux/.tmux.conf"),
    ".tmux.conf.local": (".tmux.conf.local", ".tmux/.tmux.conf.local"),
    ".vimrc": (".vimrc",),
    ".zshrc": (".zshrc",),
}


def exists(path):
    return path.exists() or path.is_symlink()


def same_file(first, second):
    if first.is_symlink() or second.is_symlink():
        return first.is_symlink() and second.is_symlink() and os.readlink(first) == os.readlink(second)
    return (
        first.is_file()
        and second.is_file()
        and stat.S_IMODE(first.stat().st_mode) == stat.S_IMODE(second.stat().st_mode)
        and filecmp.cmp(first, second, shallow=False)
    )


def check_parents(home, name, allowed=()):
    for parent in reversed(Path(name).parents):
        path = home / parent
        if str(parent) in allowed:
            return
        if path.is_symlink() or (exists(path) and not path.is_dir()):
            raise ValueError(f"Unexpected parent path: {path}")


def recognized(home, name, roots):
    path = home / name
    target = Path(os.path.abspath(path.parent / os.readlink(path)))
    target = target.parent.resolve() / target.name
    return any(target == root / suffix for root in roots for suffix in LEGACY[name])


def plan(home, desired, previous, roots):
    changes = []
    links = set()
    for name in LEGACY:
        check_parents(home, name)
        path = home / name
        if path.is_symlink():
            if not recognized(home, name, roots):
                raise ValueError(f"Unexpected symbolic link: {path}")
            links.add(name)
            changes.append(name)
        elif name not in desired and name != ".config/nvim" and exists(path):
            raise ValueError(f"Unexpected legacy configuration: {path}")

    for name, rendered in desired.items():
        check_parents(home, name, links)
        if name in links:
            continue
        path = home / name
        if any(str(parent) in links for parent in Path(name).parents):
            changes.append(name)
        elif same_file(path, rendered):
            continue
        elif not exists(path) or (previous and same_file(path, previous / "after" / name)):
            changes.append(name)
        else:
            raise ValueError(f"Unexpected configuration: {path}")
    return changes, links


def snapshots(storage):
    if storage.is_symlink() or (exists(storage) and not storage.is_dir()):
        raise ValueError(f"Unexpected backup directory: {storage}")
    return sorted(
        path for path in storage.glob("backup-*")
        if not path.is_symlink() and (path / "complete").is_file()
    )


def copy(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination, follow_symlinks=False)


def restore(home, backup, manifest):
    for name in reversed(manifest["changes"]):
        path = home / name
        old = backup / "before" / name
        if exists(path):
            if path.is_dir() and not path.is_symlink():
                path.rmdir()
            else:
                path.unlink()
        if exists(old):
            copy(old, path)
    for name in reversed(manifest["directories"]):
        path = home / name
        if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
            path.rmdir()


def rollback(home, backup):
    manifest = json.loads((backup / "manifest.json").read_text())
    changes = manifest["changes"]
    added = set(manifest["directories"])
    for name in changes:
        check_parents(home, name)
        path = home / name
        old = backup / "before" / name
        if old.is_symlink() and not (path.parent / os.readlink(old)).exists():
            raise ValueError(f"Restore the legacy symlink target before rolling back: {path}")
        expected = backup / "after" / name
        if expected.is_symlink() or expected.is_file():
            matches = same_file(path, expected)
        elif name in added and path.is_dir() and not path.is_symlink():
            matches = all(
                str(child.relative_to(home)) in added or str(child.relative_to(home)) in changes
                for child in path.rglob("*")
            )
        else:
            matches = not exists(path)
        if not matches:
            raise ValueError(f"Configuration changed since apply: {path}")
    restore(home, backup, manifest)
    (backup / "complete").rename(backup / "rolled-back")
    print(f"Restored {backup}")


def apply(home, storage, desired, changes, links):
    storage.mkdir(mode=0o700, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix=f"backup-{time.time_ns()}-", dir=storage))
    directories = set()
    for name, rendered in desired.items():
        copy(rendered, backup / "after" / name)
        if name in changes:
            for parent in Path(name).parents:
                if str(parent) in links or not exists(home / parent):
                    directories.add(str(parent))

    for name in changes:
        if any(str(parent) in links for parent in Path(name).parents):
            continue
        if exists(home / name):
            copy(home / name, backup / "before" / name)

    manifest = {"changes": changes, "directories": sorted(directories, key=lambda p: len(Path(p).parts))}
    (backup / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    processed = []
    try:
        for name in changes:
            path = home / name
            if name in links:
                path.unlink()
                processed.append(name)
            if name not in desired:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=".dotfiles-", dir=path.parent) as temp:
                candidate = Path(temp) / "new"
                copy(desired[name], candidate)
                candidate.replace(path)
            if name not in links:
                processed.append(name)
        (backup / "complete").touch()
    except BaseException:
        try:
            restore(home, backup, dict(manifest, changes=processed))
        finally:
            print(f"Apply interrupted. Backup kept at {backup}", file=sys.stderr)
        raise
    print(f"Applied dotfiles. Backup at {backup}")


@contextlib.contextmanager
def lock(home, enabled):
    if not enabled:
        yield
        return
    # Lock the home directory inode without creating a lock file in the home.
    fd = os.open(home, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--rollback", action="store_true", help="restore the latest apply")
    parser.add_argument("--home", type=Path, default=Path.home(), help="existing destination home")
    parser.add_argument("--legacy-root", type=Path, help="previous checkout, when relocating")
    zsh = parser.add_mutually_exclusive_group()
    zsh.add_argument("--keep-legacy-zsh", action="store_true", help="leave the legacy .zshrc link active")
    zsh.add_argument("--replace-legacy-zsh", action="store_true", help="replace a differing legacy .zshrc after review")
    args = parser.parse_args()
    home = args.home.resolve(strict=True)
    if not home.is_dir():
        raise ValueError(f"Expected a home directory: {home}")
    storage = home / ".dotfiles-backups"
    roots = {REPO}
    if args.legacy_root:
        roots.add(args.legacy_root.resolve(strict=True))

    with lock(home, args.apply or args.rollback):
        backups = snapshots(storage)
        previous = backups[-1] if backups else None
        if args.rollback:
            if previous is None:
                raise ValueError(f"No completed apply found in {storage}")
            rollback(home, previous)
            return

        with tempfile.TemporaryDirectory(prefix="dotfiles-render-") as scratch:
            workspace = Path(scratch)
            staged = workspace / "home"
            staged.mkdir()
            config = workspace / "chezmoi.toml"
            config.touch()
            command = [
                "chezmoi", "--config", str(config), "--source", str(REPO),
                "--destination", str(staged), "--cache", str(workspace / "cache"),
                "--persistent-state", str(workspace / "state"), "--no-tty", "apply",
            ]
            subprocess.run(command, check=True)
            desired = {
                str(path.relative_to(staged)): path for path in sorted(staged.rglob("*"))
                if path.is_symlink() or path.is_file()
            }
            changes, links = plan(home, desired, previous, roots)
            review_zsh = False
            if ".zshrc" in links:
                current = home / ".zshrc"
                if args.keep_legacy_zsh:
                    changes.remove(".zshrc")
                    links.remove(".zshrc")
                    del desired[".zshrc"]
                    print("Keeping the legacy ~/.zshrc active.")
                elif not args.replace_legacy_zsh and (
                    not current.is_file() or not filecmp.cmp(current, desired[".zshrc"], shallow=False)
                ):
                    review_zsh = True
                    source = REPO / "home/dot_zshrc"
                    diff = shlex.join(["diff", "-u", str(current), str(source)])
                    message = (
                        "The legacy ~/.zshrc differs from the managed config or its target is missing.\n"
                        f"Compare the files with this command.\n{diff}\n"
                        "Use --apply --keep-legacy-zsh to migrate the other configs, "
                        "or --apply --replace-legacy-zsh after reviewing the differences."
                    )
                    if args.apply:
                        raise ValueError(message)
                    print(message)
                    print("Review the proposed changes below.")
            if not changes:
                print("Managed files are up to date.")
            elif args.apply:
                apply(home, storage, desired, changes, links)
            else:
                for name in changes:
                    action = "Back up legacy link" if name in links else ("Update" if exists(home / name) else "Install")
                    if name == ".zshrc" and review_zsh:
                        action = "Review before replacing legacy link"
                    elif name in links and name in desired:
                        action += " and install"
                    print(f"{action}: ~/{name}")
                if not review_zsh:
                    print("Run with --apply to make these changes.")


if __name__ == "__main__":
    try:
        run()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
