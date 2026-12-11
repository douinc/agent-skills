import html
import pathlib

from pygments import lex
from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, String
from pygments.util import ClassNotFound

LANGUAGES = {
    ".ts": "typescript", ".tsx": "tsx", ".js": "javascript", ".jsx": "jsx", ".py": "python", ".php": "php",
    ".ps1": "powershell", ".sh": "bash", ".json": "json", ".yml": "yaml", ".yaml": "yaml", ".sql": "sql",
    ".rs": "rust", ".go": "go", ".kt": "kotlin", ".swift": "swift", ".css": "css", ".html": "html",
}
CALLABLE_NAMES = (Name.Other, Name, Name.Attribute, Name.Property)


def language_for(path_text):
    name = path_text.strip().split()[0].split(":")[0] if path_text.strip() else ""
    return LANGUAGES.get(pathlib.PurePosixPath(name).suffix.lower())


def is_known_language(language):
    try:
        get_lexer_by_name(language)
    except ClassNotFound:
        return False
    return True


def token_class(kind, value, following):
    if kind in Comment:
        return "c"
    if kind in String:
        return "s"
    if kind in Number or kind in Keyword.Constant:
        return "n"
    if kind in Keyword.Type or kind in Name.Class or kind in Name.Function or kind in Name.Builtin or kind in Name.Decorator:
        return "f"
    if kind in Keyword or kind in Name.Tag:
        return "k"
    if kind in CALLABLE_NAMES and following.startswith("("):
        return "f"
    return None


def segments(code, language):
    tokens = [(kind, value) for kind, value in lex(code, get_lexer_by_name(language, stripnl=False, ensurenl=False)) if value]
    for index, (kind, value) in enumerate(tokens):
        following = next((text for _, text in tokens[index + 1:] if text.strip()), "")
        yield token_class(kind, value, following), value


def wrap(css_class, text):
    escaped = html.escape(text, quote=False)
    return f'<span class="dou-tk-{css_class}">{escaped}</span>' if css_class and text.strip() else escaped


def highlight_lines(code, language):
    lines = [""]
    for css_class, value in segments(code, language):
        parts = value.split("\n")
        lines[-1] += wrap(css_class, parts[0])
        for part in parts[1:]:
            lines.append(wrap(css_class, part))
    return lines


def highlight_block(code, language):
    return "\n".join(highlight_lines(code, language))


def highlight_inline(code, language):
    return "".join(highlight_lines(code, language))
