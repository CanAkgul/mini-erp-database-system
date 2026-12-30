"""Checks that a text is one read-only SELECT statement before it is executed."""
import re

# Parts of a query whose content is only data, a name or a comment. They are
# blanked first, so that WHERE name = 'delete; me' is not rejected by mistake.
# In MySQL "--" starts a comment only when whitespace (or the end) follows it.
SKIPPED_PARTS = re.compile(
    r"""
      '(?:[^'\\]|\\.|'')*'          # 'string'
    | "(?:[^"\\]|\\.|"")*"          # "string"
    | `(?:[^`]|``)*`                # `name`
    | /\*.*?\*/                     # /* comment */
    | \#[^\n]*                      # hash comment
    | --(?=\s|$)[^\n]*              # -- comment
    """,
    re.VERBOSE | re.DOTALL,
)

FORBIDDEN_WORDS = {
    "INSERT", "UPDATE", "DELETE", "REPLACE", "DROP", "ALTER", "CREATE", "TRUNCATE",
    "RENAME", "GRANT", "REVOKE", "SET", "CALL", "EXECUTE", "PREPARE", "LOAD",
    "LOCK", "UNLOCK", "COMMIT", "ROLLBACK", "HANDLER", "INTO",
}
# These words are also names of harmless functions, e.g. REPLACE(name, 'a', 'b').
ALSO_FUNCTIONS = {"INSERT", "REPLACE", "TRUNCATE"}
# Functions that wait, lock or read server files instead of reading tables.
FORBIDDEN_FUNCTIONS = {"SLEEP", "BENCHMARK", "GET_LOCK", "LOAD_FILE"}


class UnsafeQueryError(Exception):
    """The text is not a single read-only SELECT statement."""


def check_select_only(sql):
    """Raise UnsafeQueryError unless sql is exactly one read-only SELECT."""
    if not sql.strip():
        raise UnsafeQueryError("the SQL editor is empty.")

    code = SKIPPED_PARTS.sub(blank, sql).strip()
    if re.search(r"['\"`]|/\*", code):
        raise UnsafeQueryError("a quote or comment is not closed.")

    code = re.sub(r";\s*$", "", code)  # one semicolon at the end is fine
    if ";" in code:
        raise UnsafeQueryError("only one statement can be run at a time.")

    first = re.match(r"[\s(]*(\w+)", code)
    first_word = first.group(1).upper() if first else ""
    if first_word not in ("SELECT", "WITH"):
        raise UnsafeQueryError("only SELECT statements are allowed.")

    for match in re.finditer(r"(?<![\w.$@])([A-Za-z_]\w*)(\s*\()?", code):
        word, is_call = match.group(1).upper(), match.group(2) is not None
        if word in FORBIDDEN_WORDS and not (is_call and word in ALSO_FUNCTIONS):
            raise UnsafeQueryError(f"{word} is not allowed in a read-only query.")
        if word in FORBIDDEN_FUNCTIONS and is_call:
            raise UnsafeQueryError(f"the function {word}() is not allowed.")


def blank(match):
    part = match.group(0)
    if part.startswith(("/*!", "/*+")):
        # MySQL executes the content of /*! ... */, so it is not a real comment.
        raise UnsafeQueryError("special MySQL comments (/*! or /*+) are not allowed.")
    # Keep a placeholder for names and strings; comments become a space.
    return " x " if part[0] in "'\"`" else " "
