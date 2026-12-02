"""The Houseplant's Complaint, One Line.

Writes the single text message a thirsty houseplant sends its owner
after a week without water, to /output/entry.txt (or MAKEFUN_OUTPUT_DIR).

The line: a deadpan complaint from the plant's own side of the windowsill.
No setup, no stage directions - just what appears on the owner's phone.
"""

import os
import sys
import tempfile

LINE = "Seven days without water and I've started negotiating with the dust. The dust is winning."

MAX_CHARS = 140
MAX_WORDS = 20


def _check_nonblank(line):
    if not line or not line.strip():
        raise ValueError("entry is empty or only whitespace")
    return line


def _check_single_line(line):
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be a single line")
    return line


def _check_length(line):
    if len(line) > MAX_CHARS:
        raise ValueError("entry is %d chars, over the %d limit" % (len(line), MAX_CHARS))
    return line


def _check_words(line):
    if len(line.split()) > MAX_WORDS:
        raise ValueError("entry is %d words, over the %d limit" % (len(line.split()), MAX_WORDS))
    return line


def check_line(line):
    """Gate: 1-140 chars, at most 20 words, one line, not only whitespace."""
    for rule in (_check_nonblank, _check_single_line, _check_length, _check_words):
        line = rule(line)
    return line


def cleanup_stale_temps(out_dir):
    """Remove leftover .entry-*.tmp files from interrupted runs.

    Only our own temp prefix, only regular files, never the output dir.
    """
    try:
        names = os.listdir(out_dir)
    except OSError:
        return 0
    removed = 0
    for name in names:
        if name.startswith(".entry-") and name.endswith(".tmp"):
            path = os.path.join(out_dir, name)
            try:
                if os.path.isfile(path):
                    os.unlink(path)
                    removed += 1
            except OSError:
                pass
    return removed


def _create_verified_temp(out_dir, data):
    """Write data to a fresh temp file in out_dir, fsync, chmod 0644."""
    fd, tmp = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, 0o644)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return tmp


def _publish_temp(tmp, target, data):
    """Atomically replace target with tmp, then read back byte-identical."""
    os.replace(tmp, target)
    with open(target, "rb") as fh:
        if fh.read() != data:
            raise RuntimeError("read-back mismatch on entry.txt")
    os.chmod(target, 0o644)
    return target


def write_entry(line):
    """Write atomically: temp file in the output dir, mode 0644, then rename."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cleanup_stale_temps(out_dir)
    target = os.path.join(out_dir, "entry.txt")
    data = line.encode("utf-8")
    tmp = _create_verified_temp(out_dir, data)
    try:
        return _publish_temp(tmp, target, data)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main():
    line = check_line(LINE)
    target = write_entry(line)
    print("wrote %d chars (%d words) to %s" % (len(line), len(line.split()), target))
    return 0


if __name__ == "__main__":
    sys.exit(main())
