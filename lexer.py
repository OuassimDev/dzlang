KEYWORDS = {
    "ra9m", "kasr", "klam", "mantiq",
    "ida", "wla", "madam", "dir", "khlas",
    "goul", "sa9si",
    "w", "wela", "machi",
}
BOOLEANS = {"s7i7", "ghalet"}

TWO_CHAR_OPERATORS = {"==", "!=", "<=", ">="}
ONE_CHAR_OPERATORS = set("+-*/%=<>")
SEPARATORS = set("()")


def is_letter(c):
    return c.isascii() and (c.isalpha() or c == "_")


def is_digit(c):
    return c in "0123456789"


def tokenize(source):
    tokens, errors = [], []
    i, line, col = 0, 1, 1
    n = len(source)

    def add(kind, value):
        tokens.append({"type": kind, "value": value, "line": line, "column": col})

    def error(message):
        errors.append({"phase": "Lexical", "message": message, "line": line, "column": col})

    while i < n:
        c = source[i]
        start = i

        if c == "\n":
            i, line, col = i + 1, line + 1, 1
            continue
        if c.isspace():
            i += 1
        elif c == "#":
            while i < n and source[i] != "\n":
                i += 1
        elif is_letter(c):
            while i < n and (is_letter(source[i]) or is_digit(source[i])):
                i += 1
            word = source[start:i]
            if word in KEYWORDS:
                add("KEYWORD", word)
            elif word in BOOLEANS:
                add("BOOLEAN", word)
            else:
                add("IDENTIFIER", word)
        elif is_digit(c):
            while i < n and (is_letter(source[i]) or is_digit(source[i]) or source[i] == "."):
                i += 1
            word = source[start:i]
            parts = word.split(".")
            if all(p and all(is_digit(d) for d in p) for p in parts) and len(parts) <= 2:
                add("FLOAT" if len(parts) == 2 else "INTEGER", word)
            else:
                error(f"Invalid number '{word}'")
        elif c == '"':
            i += 1
            while i < n and source[i] not in '"\n':
                i += 1
            if i < n and source[i] == '"':
                i += 1
                add("STRING", source[start:i])
            else:
                error("String is not closed, add a \" at the end")
        elif source[i:i + 2] in TWO_CHAR_OPERATORS:
            add("OPERATOR", source[i:i + 2])
            i += 2
        elif c in ONE_CHAR_OPERATORS:
            add("OPERATOR", c)
            i += 1
        elif c in SEPARATORS:
            add("SEPARATOR", c)
            i += 1
        else:
            error(f"Unknown character '{c}'")
            i += 1

        col += i - start

    add("EOF", "end of file")
    return tokens, errors
