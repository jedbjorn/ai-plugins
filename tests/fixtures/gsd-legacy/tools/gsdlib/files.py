"""File operations shared by setup, snapshotting and recoverable local delivery."""

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import secrets
import stat

PLUGIN = Path(__file__).resolve().parents[2]


class Blocked(Exception):
    """Stop the affected action without substituting a less safe one."""


def need(condition, reason):
    if not condition:
        raise Blocked(reason)


def parse(text):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, f"Duplicate field {key!r}.")
            result[key] = value
        return result

    obj = json.loads(text, object_pairs_hook=pairs)
    need(isinstance(obj, dict), "Expected one JSON object.")
    return obj


def digest(data):
    return sha256(data).hexdigest()


def key(data):
    return digest(json.dumps(data, sort_keys=True, ensure_ascii=False).encode())


def text(value):
    return isinstance(value, str) and bool(value.strip())


def check_path(name):
    need(text(name) and not any(ord(c) < 32 or ord(c) == 127 for c in name),
         "Use a plain relative file name.")
    parts = name.split("/")
    need("\\" not in name and ":" not in name and all(
        part and part.casefold() not in {".", "..", ".git", ".gitattributes"} for part in parts),
         f"Unsafe or Git-controlled path {name!r}.")
    return PurePosixPath(name)


def private(path):
    info = path.lstat()
    need(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and
         path.is_absolute() and path.resolve() == path and not (info.st_mode & 0o077),
         f"Private storage is unavailable or shared at {path}.")
    return path


@contextmanager
def directory(root, name):
    """Walk every directory by handle. Never follow a redirected ancestor or leaf."""
    target = check_path(name)
    flags = os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW
    fd = os.open("/", flags)
    try:
        need(root.is_absolute() and root == root.resolve(), "The project folder moved.")
        for part in (*root.parts[1:], *target.parts[:-1]):
            new = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = new
        yield fd, target.name
    finally:
        os.close(fd)


def read_at(fd, leaf):
    try:
        info = os.stat(leaf, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return None, None
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not (info.st_mode & 0o7000),
         f"Refusing a linked, special or privileged file named {leaf!r}.")
    with os.fdopen(os.open(leaf, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd), "rb") as f:
        need(os.fstat(f.fileno()) == info, f"{leaf!r} changed while opening.")
        data = f.read()
        attrs = {name: digest(os.getxattr(f.fileno(), name)) for name in os.listxattr(f.fileno())}
        end = os.fstat(f.fileno())
        need((end.st_size, end.st_mtime_ns, end.st_ctime_ns) ==
             (len(data), info.st_mtime_ns, info.st_ctime_ns), f"{leaf!r} changed while reading.")
    return data, {"digest": digest(data), "mode": stat.S_IMODE(info.st_mode), "uid": info.st_uid,
                  "gid": info.st_gid, "attrs": attrs,
                  "dev": info.st_dev, "ino": info.st_ino, "mtime": info.st_mtime_ns}


def read(root, name):
    with directory(root, name) as (fd, leaf):
        return read_at(fd, leaf)


def write_at(fd, name, data, mode):
    handle = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
    with os.fdopen(handle, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fchmod(handle, mode)
        os.fsync(handle)
    os.fsync(fd)


def preserve_access(fd, leaf, staged, old, identity):
    """Reproduce owner, group, mode, POSIX ACL and extended attributes before exchange."""
    need(read_at(fd, leaf)[1] == old, f"{leaf} changed. Its permissions were kept.")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(leaf, flags, dir_fd=fd), "rb") as source, \
            os.fdopen(os.open(staged, flags, dir_fd=fd), "rb") as copy:
        original, target = source.fileno(), copy.fileno()
        current = os.fstat(target)
        need((current.st_dev, current.st_ino, current.st_uid) ==
             (identity["dev"], identity["ino"], old["uid"]), f"Unexpected staged file for {leaf}.")
        if current.st_gid != old["gid"]:
            os.fchown(target, -1, old["gid"])
        # A parent directory may have supplied a default ACL on the staging file.
        if "system.posix_acl_access" in os.listxattr(target):
            os.removexattr(target, "system.posix_acl_access")
        os.fchmod(target, old["mode"])
        existing = set(os.listxattr(target))
        for name, fingerprint in old["attrs"].items():
            value = os.getxattr(original, name)
            need(digest(value) == fingerprint, f"Metadata on {leaf} changed.")
            if name in existing and os.getxattr(target, name) == value:
                continue
            need(name == "system.posix_acl_access" or name.startswith("user."),
                 f"Cannot reproduce {name} on {leaf}. Original retained.")
            os.setxattr(target, name, value)
        os.fsync(target)
    final = read_at(fd, staged)[1]
    need(final and all(final[k] == old[k] for k in ("uid", "gid", "mode", "attrs")) and
         all(final[k] == identity[k] for k in ("dev", "ino", "digest")),
         f"Could not verify metadata for {leaf}. Original retained.")
    return final


def replace_at(fd, leaf, staged, old, new):
    """Use atomic no-clobber creation or exchange. Keep the old file until verified."""
    import ctypes

    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    need(rename is not None, "This installation needs atomic file exchange for safe delivery.")

    def swap(flags):
        if rename(fd, os.fsencode(staged), fd, os.fsencode(leaf), flags) != 0:
            err = ctypes.get_errno()
            raise OSError(err, os.strerror(err), leaf)
        os.fsync(fd)

    need(read_at(fd, leaf)[1] == old and read_at(fd, staged)[1] == new,
         f"{leaf!r} or its staging file changed. Both copies were kept.")
    swap(1 if old is None else 2)  # RENAME_NOREPLACE / RENAME_EXCHANGE
    if old is not None and read_at(fd, staged)[1] != old:
        if read_at(fd, leaf)[1] == new:
            swap(2)
        raise Blocked(f"{leaf!r} changed during delivery. Preserved both versions.")
    need(read_at(fd, leaf)[1] == new, f"Could not verify {leaf!r}. Backup preserved.")


def deliver(root, name, data, old, entry, save):
    """Journal before a swap. On restart identify each side by inode, mode and bytes."""
    with directory(root, name) as (fd, leaf):
        if not entry:
            need(read_at(fd, leaf)[1] == old, f"{name} changed. The reviewed copy is still available.")
            entry.update(temp=".gsd-" + secrets.token_hex(16), digest=digest(data))
            save()
        need(entry["digest"] == digest(data), f"Staging data changed for {name}.")
        staged = entry["temp"]
        if "new" not in entry:
            # A crash can leave complete bytes at the journaled random name before
            # the post-write stat is durable. Only adopt the exact reviewed file.
            current, info = read_at(fd, staged)
            if info is None:
                need("staged" not in entry, f"Recorded staging file for {name} disappeared.")
                try:
                    write_at(fd, staged, data, 0o600)
                except FileExistsError:
                    raise Blocked(f"Unexpected staging file for {name}. Both files retained.") from None
                except OSError:
                    current, info = read_at(fd, staged)
                    if current == data and info["mode"] == 0o600 and info["uid"] == os.getuid():
                        entry["staged"] = info
                        save()
                    raise
                current, info = read_at(fd, staged)
            prior = entry.get("staged")
            need(current == data and info["uid"] == os.getuid() and
                 ((prior is None and info["mode"] == 0o600) or info == prior or
                  (prior and old and all(info[k] == prior[k] for k in ("dev", "ino", "mtime")) and
                   all(info[k] == old[k] for k in ("mode", "attrs", "gid")))),
                 f"Unexpected staging file for {name}. Preserved {staged} and the destination.")
            entry["staged"] = info
            save()
            try:
                entry["new"] = preserve_access(fd, leaf, staged, old, info) if old else info
            except (OSError, Blocked) as exc:
                latest = read_at(fd, staged)[1]
                if latest and all(latest[k] == info[k] for k in ("dev", "ino", "mtime", "digest", "uid")):
                    os.unlink(staged, dir_fd=fd)
                    os.fsync(fd)
                raise Blocked(f"Could not preserve access or metadata for {name}. Original retained. {exc}") from exc
            save()
        new = entry["new"]
        if read_at(fd, leaf)[1] != new:
            if old is not None:
                # Persist the two identities before exchanging the directory entries.
                # The old inode may be at the temporary name when the next call begins.
                entry["exchange"] = key([name, staged, old, new])
                save()
            replace_at(fd, leaf, staged, old, new)
        backup = read_at(fd, staged)[1]
        if backup is not None:
            need(backup == old, f"Unexpected backup for {name}. Left in place.")
            os.unlink(staged, dir_fd=fd)
            os.fsync(fd)
        need(read(root, name)[1] == new, f"Final verification failed for {name}.")
        entry["saved"] = True
        save()


def finish_staging(root, name, entry, old):
    """Retire an unused stage or the verified original left by an interrupted exchange."""
    if "temp" not in entry or entry.get("saved"):
        return
    with directory(root, name) as (fd, leaf):
        temp = entry["temp"]
        current = read_at(fd, temp)[1]
        if current is None:
            return
        location = (root / name).with_name(temp)
        new = entry.get("new")
        known_backup = (new and old and current == old and new["digest"] == entry["digest"] and
                        (old["dev"], old["ino"]) != (new["dev"], new["ino"]) and
                        entry.get("exchange") == key([name, temp, old, new]))
        need(current == entry.get("new", entry.get("staged")) or known_backup,
             f"Cleanup pending. Unexpected data preserved at {location}. Move it aside before retry.")
        os.unlink(temp, dir_fd=fd)
        os.fsync(fd)


def atomic(path, obj):
    tmp = path.with_name("." + secrets.token_hex(16))
    with directory(path.parent, path.name) as (fd, _):
        write_at(fd, tmp.name, json.dumps(obj, ensure_ascii=False).encode(), 0o600)
        os.replace(tmp.name, path.name, src_dir_fd=fd, dst_dir_fd=fd)
        os.fsync(fd)


def inventory(root):
    """Include untracked, ignored and empty entries, Git metadata and Unix modes."""
    result = {}
    private(root)
    for folder, dirs, files in os.walk(root, onerror=raise_error):
        for name in sorted(dirs + files):
            path = Path(folder, name)
            info = path.lstat()
            need(info.st_uid == os.getuid() and not stat.S_ISLNK(info.st_mode),
                 f"Unexpected link or owner at {path}.")
            if stat.S_ISDIR(info.st_mode):
                entry = {"mode": info.st_mode, "inode": info.st_ino}
            else:
                need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, f"Unexpected file at {path}.")
                entry = {"mode": info.st_mode, "inode": info.st_ino, "digest": digest(path.read_bytes()),
                         "mtime": info.st_mtime_ns}
            entry["gid"] = info.st_gid
            entry["attrs"] = {name: digest(os.getxattr(path, name, follow_symlinks=False))
                              for name in os.listxattr(path, follow_symlinks=False)}
            result[str(path.relative_to(root))] = entry
    return result


def raise_error(error):
    raise error
