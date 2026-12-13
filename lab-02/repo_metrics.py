"""Збір метрик локального git-репозиторію psf/requests для Lab 2."""
import csv
import os
import re
import shutil
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone

REPO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requests")
VS_GIT = r"C:\Program Files\Microsoft Visual Studio\18\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe"
GIT_BIN = shutil.which("git") or (VS_GIT if os.path.exists(VS_GIT) else "git")

CODE_EXTS = {
    ".py", ".pyi", ".pyx", ".c", ".h", ".cpp", ".hpp",
    ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs",
    ".rb", ".php", ".cs", ".sh", ".bat", ".ps1",
}

CATEGORIES = [
    ("тести", re.compile(r"\btest(s|ing)?\b|pytest|unittest|coverage|\btox\b", re.I)),
    ("документація", re.compile(r"\bdoc(s|umentation)?\b|readme|changelog|history|typo|sphinx|\.rst\b", re.I)),
    ("адаптація", re.compile(
        r"\bbump\b|\bupgrade\b|\bupdate\b|dependenc|\bci\b|workflow|github\s*action|"
        r"pre-commit|python\s*3\.|compat|urllib3|certifi|chardet|charset|idna|"
        r"\bpin\b|ruff|flake8|lint|typecheck|pyright|dependabot",
        re.I,
    )),
    ("виправлення", re.compile(
        r"\bfix(es|ed|ing)?\b|\bbug(fix)?\b|\bpatch\b|\bhotfix\b|\bresolve[ds]?\b|"
        r"\bissue\b|\berror\b|\bcrash\b|\bfail(ing|ure)?\b|\bcorrect\b|\brevert\b",
        re.I,
    )),
    ("удосконалення", re.compile(
        r"\badd(s|ed|ing)?\b|\bfeat(ure)?\b|\bimprov(e|ed|es|ing|ement)?\b|\benhance\b|"
        r"\ballow\b|\bsupport\b|\bimplement\b|\brefactor\b|\bclean\s*up\b|\boptimiz|\bnew\b|\bexpose\b",
        re.I,
    )),
]

BOT_RE = re.compile(r"\[bot\]|dependabot|pre-commit-ci|github-actions|renovate|codecov", re.I)


def run_git(*args: str) -> str:
    cmd = [GIT_BIN, "-c", "safe.directory=*", "-C", REPO_DIR, *args]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return res.stdout


def classify_commit(subject: str) -> str:
    for name, pattern in CATEGORIES:
        if pattern.search(subject):
            return name
    return "інше"


def is_bot(name: str, email: str) -> int:
    return 1 if (BOT_RE.search(name) or BOT_RE.search(email)) else 0


def main() -> None:
    if not os.path.isdir(REPO_DIR):
        raise FileNotFoundError(f"Не знайдено локальний клон репозиторію: {REPO_DIR}")

    # Словник знеособлення авторів: (email or name).lower() -> author_N
    author_map: dict[str, str] = {}

    def get_author_id(name: str, email: str) -> str:
        key = (email or name).strip().lower()
        if key not in author_map:
            author_map[key] = f"author_{len(author_map) + 1}"
        return author_map[key]

    # 1. Збір комітів через git log --numstat
    sep = "\x1e"
    fmt = f"{sep}%H%x1f%at%x1f%an%x1f%ae%x1f%P%x1f%s"
    raw_log = run_git("log", f"--format={fmt}", "--numstat")

    commits_rows = []
    # Для ownership: commit_hash -> (author_id, is_merge, files_touched)
    file_author_counts: dict[str, Counter] = defaultdict(Counter)

    records = raw_log.split(sep)
    for rec in records:
        rec = rec.strip("\r\n")
        if not rec:
            continue
        lines = rec.splitlines()
        header = lines[0].split("\x1f")
        if len(header) < 6:
            continue
        c_hash, ts_str, name, email, parents, subject = header[:6]
        dt_utc = datetime.fromtimestamp(int(ts_str), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        author_id = get_author_id(name, email)
        bot_flag = is_bot(name, email)
        merge_flag = 1 if len(parents.split()) > 1 else 0

        ins_total = 0
        del_total = 0
        touched_files = []
        for stat_line in lines[1:]:
            stat_line = stat_line.strip()
            if not stat_line:
                continue
            parts = stat_line.split("\t", 2)
            if len(parts) != 3:
                continue
            ins_s, del_s, path = parts
            if ins_s.isdigit():
                ins_total += int(ins_s)
            if del_s.isdigit():
                del_total += int(del_s)
            touched_files.append(path)

        commits_rows.append({
            "hash": c_hash,
            "date": dt_utc,
            "author": author_id,
            "bot": bot_flag,
            "merge": merge_flag,
            "insertions": ins_total,
            "deletions": del_total,
            "category": classify_commit(subject),
        })

        if merge_flag == 0:
            for fpath in touched_files:
                file_author_counts[fpath][author_id] += 1

    with open("commits.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["hash", "date", "author", "bot", "merge", "insertions", "deletions", "category"],
        )
        writer.writeheader()
        writer.writerows(commits_rows)

    # 2. Збір тегів та кількості файлів на кожному тезі
    raw_tags = run_git(
        "for-each-ref",
        "--sort=creatordate",
        "--format=%(refname:short)|%(creatordate:unix)",
        "refs/tags",
    )
    tags_rows = []
    for line in raw_tags.splitlines():
        if not line.strip():
            continue
        tag_name, ts_str = line.split("|", 1)
        if not ts_str.strip().isdigit():
            continue
        dt_utc = datetime.fromtimestamp(int(ts_str), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        tree_out = run_git("ls-tree", "-r", "--name-only", tag_name)
        files_list = [p for p in tree_out.splitlines() if p.strip()]
        code_count = sum(1 for p in files_list if os.path.splitext(p)[1].lower() in CODE_EXTS)
        tags_rows.append({
            "tag": tag_name,
            "date": dt_utc,
            "files": len(files_list),
            "code_files": code_count,
        })

    with open("tags.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["tag", "date", "files", "code_files"])
        writer.writeheader()
        writer.writerows(tags_rows)

    # 3. Збір ownership.csv для файлів у HEAD (без merge-комітів)
    head_files = [p for p in run_git("ls-files").splitlines() if p.strip()]
    ownership_rows = []
    for fpath in head_files:
        counts = file_author_counts.get(fpath)
        if counts:
            owner, _ = counts.most_common(1)[0]
        else:
            # Якщо файл додано лише через merge або перейменовано, дивимось останній коміт файлу
            fallback = run_git("log", "-n", "1", "--format=%an%x1f%ae", "--", fpath).strip()
            if "\x1f" in fallback:
                fn, fe = fallback.split("\x1f", 1)
                owner = get_author_id(fn, fe)
            else:
                owner = "unknown"
        ownership_rows.append({"file": fpath, "owner": owner})

    with open("ownership.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["file", "owner"])
        writer.writeheader()
        writer.writerows(ownership_rows)

    # 4. Перевірка 13 слідів процесу та якості (evidence.csv)
    def exists_any(*rel_paths: str) -> str:
        found = [p for p in rel_paths if os.path.exists(os.path.join(REPO_DIR, p))]
        return "; ".join(found)

    traces = [
        ("README", exists_any("README.md", "README.rst", "README")),
        ("LICENSE", exists_any("LICENSE", "LICENSE.txt", "LICENSE.md", "COPYING")),
        ("CONTRIBUTING", exists_any(".github/CONTRIBUTING.md", "CONTRIBUTING.md", "docs/dev/contributing.rst")),
        ("CODE_OF_CONDUCT", exists_any(".github/CODE_OF_CONDUCT.md", "CODE_OF_CONDUCT.md")),
        ("SECURITY", exists_any(".github/SECURITY.md", "SECURITY.md", "docs/community/vulnerabilities.rst")),
        ("CHANGELOG", exists_any("HISTORY.md", "HISTORY.rst", "CHANGELOG.md", "CHANGES.md")),
        ("CI", exists_any(".github/workflows/run-tests.yml", ".github/workflows/lint.yml", ".github/workflows/typecheck.yml", ".github/workflows/codeql-analysis.yml")),
        ("TESTS", exists_any("tests", "test")),
        ("DOCS", exists_any("docs", ".readthedocs.yaml")),
        ("DEPENDABOT", exists_any(".github/dependabot.yml", ".github/dependabot.yaml")),
        ("ISSUE_PR_TEMPLATES", exists_any(".github/ISSUE_TEMPLATE", ".github/ISSUE_TEMPLATE.md", ".github/pull_request_template.md")),
        ("CODEOWNERS", exists_any(".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")),
        ("LINTER_PRECOMMIT", exists_any(".pre-commit-config.yaml", "pyproject.toml", "tox.ini")),
    ]

    evidence_rows = []
    for trace_name, path_str in traces:
        evidence_rows.append({
            "trace": trace_name,
            "present": 1 if path_str else 0,
            "path": path_str if path_str else "не знайдено",
        })

    with open("evidence.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["trace", "present", "path"])
        writer.writeheader()
        writer.writerows(evidence_rows)

    print(f"Готово! Комітів: {len(commits_rows)}, тегів: {len(tags_rows)}, файлів HEAD: {len(ownership_rows)}, слідів: {len(evidence_rows)}")
    print(f"Останній коміт: {commits_rows[0]['hash']} ({commits_rows[0]['date']})")


if __name__ == "__main__":
    main()
