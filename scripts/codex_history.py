"""Locate Codex threads from native metadata without opening the inbox."""

import argparse
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


def sessions(path, session_id, query):
    # Keep WAL visibility. immutable=1 would silently miss committed recent turns.
    uri = path.absolute().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        sql = """SELECT id AS session_id, title, cwd, source, archived, updated_at
                 FROM threads"""
        if session_id:
            sql += " WHERE id = ?"
            params = (session_id,)
        else:
            sql += " WHERE instr(lower(title), lower(?)) OR instr(lower(cwd), lower(?)) OR instr(lower(id), lower(?))"
            params = (query, query, query)
        rows = db.execute(sql + " ORDER BY updated_at DESC, id", params)
        return [
            {**row, "provider": "codex", "archived": bool(row["archived"])}
            for row in rows
        ]


def main():
    parser = argparse.ArgumentParser(prog="session-manager codex-history")
    match = parser.add_mutually_exclusive_group(required=True)
    match.add_argument("--id", help="完整 Codex 会话 ID")
    match.add_argument("--query", help="标题、目录或 ID 关键词")
    args = parser.parse_args()
    if not (args.id or args.query or "").strip():
        parser.error("请指定非空 ID 或关键词")
    root = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex")
    try:
        rows = sessions(root / "state_5.sqlite", args.id, args.query)
    except sqlite3.Error as exc:
        print(f"无法读取 Codex 原生元数据 ({exc.sqlite_errorname})", file=sys.stderr)
        return 1
    print(json.dumps({"source": "codex-native", "sessions": rows}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
