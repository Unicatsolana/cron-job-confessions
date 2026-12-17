import os
import tempfile

ENTRY = "I thought 'monthly' was the report's name, not its schedule, so all 43,200 arrived right on time."


def validate_line(line):
    # Kit gate: /output/entry.txt is UTF-8 text, 1-140 characters,
    # exactly one line, not only whitespace and not padded.
    if not isinstance(line, str):
        raise ValueError("entry must be text")
    if not 1 <= len(line) <= 140:
        raise ValueError(f"entry must be 1-140 characters, got {len(line)}")
    if any(sep in line for sep in ("\n", "\r", "\v", "\f", "\x85", "\u2028", "\u2029")):
        raise ValueError("entry must be a single line")
    if line != line.strip() or not line.strip():
        raise ValueError("entry must not be blank or padded")
    line.encode("utf-8")
    return line


def write_entry_atomic(out_dir, line):
    """Write entry.txt atomically: temp file in the same directory, then rename.

    A crash or interrupted run can never leave a half-written entry.txt
    behind for the grader; readers see either the old file or the new one.
    """
    os.makedirs(out_dir, exist_ok=True)
    # The grader reads outputs as a different user than the program runs
    # as, so the output directory must be traversable by any user.
    # Best effort: /output may be owned by the grader, in which case it
    # already has the permissions the grader wants.
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass
    path = os.path.join(out_dir, "entry.txt")
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        # mkstemp creates the temp file mode 0600; without this the
        # renamed entry.txt is unreadable by the grader's user and the
        # run is rejected. Make it world-readable before the rename so
        # entry.txt is never visible with restrictive permissions.
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
        os.chmod(path, 0o644)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    return path


def main():
    validate_line(ENTRY)
    local_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
    try:
        path = write_entry_atomic("/output", ENTRY)
    except OSError:
        path = write_entry_atomic(local_dir, ENTRY)
    print(path)
    print(ENTRY)
    print(len(ENTRY))


if __name__ == "__main__":
    main()
