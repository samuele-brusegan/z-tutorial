"""Info git per le note (repo locale -> Gitea).

Per ogni notes_dir che e' dentro un repo git:
- branch, remote, stato dirty di ogni file
- URL web Gitea per aprire il file nel browser
- comandi sync (commit+push stile 'Vault Sync') e pull
"""
import re
import subprocess
import time
import urllib.parse
from pathlib import Path

_cache = {}  # repo_root -> (ts, info)
CACHE_TTL = 20


def _git(repo: Path, *args, timeout=15):
    try:
        p = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True, text=True, timeout=timeout)
        return p.stdout.strip() if p.returncode == 0 else None
    except Exception:
        return None


def repo_root(path: Path):
    """Root del repo git che contiene path, o None."""
    p = _git(path, "rev-parse", "--show-toplevel")
    return Path(p) if p else None


def _parse_remote(url: str):
    """git@host:owner/repo.git | https://host/owner/repo(.git) -> (host, owner/repo)."""
    url = url.strip()
    m = re.match(r"(?:git@|ssh://git@)([^:]+)[:/](.+?)(?:\.git)?$", url)
    if m:
        return m.group(1), m.group(2)
    m = re.match(r"https?://([^/]+)/(.+?)(?:\.git)?$", url)
    if m:
        return m.group(1), m.group(2)
    return None, None


def web_file_url(remote_url: str, branch: str, rel_path: str):
    """URL Gitea del file (src/branch). None se non e' un remote web noto."""
    host, repo = _parse_remote(remote_url)
    if not host or not repo:
        return None
    if "gitea" not in host and "git" not in host:
        return None
    return "https://%s/%s/src/branch/%s/%s" % (
        host, repo, branch, urllib.parse.quote(rel_path))


def repo_info(repo: Path, refresh=False):
    """Info completa del repo (cacheata)."""
    repo = Path(repo)
    key = str(repo)
    if not refresh and key in _cache and time.time() - _cache[key][0] < CACHE_TTL:
        return _cache[key][1]

    branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD") or "?"
    remote = _git(repo, "remote", "get-url", "origin") or ""
    # ahead/behind
    ab = _git(repo, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    ahead = behind = 0
    if ab and "\t" in ab:
        try:
            ahead, behind = (int(x) for x in ab.split())
        except ValueError:
            pass
    # dirty: porcelain v1 -> {relpath: status}
    dirty = {}
    out = _git(repo, "status", "--porcelain", "-z") or ""
    for rec in out.split("\x00"):
        if len(rec) < 4:
            continue
        st = rec[:2].strip() or "?"
        path = rec[3:]
        dirty[path] = "rinominato" if "R" in st else (
            "nuovo" if st == "??" else "modificato")
    # ultimo commit
    last = _git(repo, "log", "-1", "--format=%h %s (%cr)") or ""
    # remote name web
    name = repo.name
    try:
        rel_to_home = str(repo.relative_to(Path.home()))
    except ValueError:
        rel_to_home = str(repo)

    info = {
        "root": str(repo),
        "name": name,
        "path": rel_to_home,
        "branch": branch,
        "remote": remote,
        "ahead": ahead,
        "behind": behind,
        "dirty": dirty,
        "dirty_count": len(dirty),
        "last_commit": last,
    }
    _cache[key] = (time.time(), info)
    return info


def file_status(repo: Path, md_path: Path):
    """Stato git di un file: 'modificato'|'nuovo'|'pulito'|None."""
    info = repo_info(repo)
    try:
        rel = str(md_path.resolve().relative_to(repo))
    except ValueError:
        return None, None
    st = info["dirty"].get(rel)
    if st is None:
        st = "pulito"
    url = web_file_url(info["remote"], info["branch"], rel)
    return st, url


def sync(repo: Path) -> dict:
    """git add -A + commit 'Vault Sync: <ts>' (se dirty) + push."""
    repo = Path(repo)
    info = repo_info(repo, refresh=True)
    if not info["dirty"]:
        return {"ok": True, "msg": "Nessuna modifica da sincronizzare."}
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    steps = [
        ["git", "-C", str(repo), "add", "-A"],
        ["git", "-C", str(repo), "commit", "-m", "Vault Sync: " + ts],
        ["git", "-C", str(repo), "push"],
    ]
    log = []
    for cmd in steps:
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "msg": str(e), "log": "\n".join(log)}
        log.append("$ " + " ".join(cmd[3:]) + "\n" + (p.stdout + p.stderr).strip())
        if p.returncode != 0:
            repo_info(repo, refresh=True)
            return {"ok": False, "msg": "Fallito: " + " ".join(cmd[3:6]),
                    "log": "\n".join(log)}
    repo_info(repo, refresh=True)
    return {"ok": True, "msg": "Sincronizzato e pushato.", "log": "\n".join(log)}


def pull(repo: Path) -> dict:
    repo = Path(repo)
    try:
        p = subprocess.run(["git", "-C", str(repo), "pull", "--ff-only"],
                           capture_output=True, text=True, timeout=120)
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "msg": str(e)}
    repo_info(repo, refresh=True)
    out = (p.stdout + p.stderr).strip()
    return {"ok": p.returncode == 0, "msg": out.splitlines()[-1] if out else "fatto",
            "log": out}
