# DZLang
A small programming language in Algerian Derja, with a web app that analyzes programs
(lexical, syntax and semantic analysis) and runs them. Analyze only checks, Run checks and then executes.

## Run
    pip install -r requirements.txt
    python app.py                 # open http://127.0.0.1:5000

With Docker:

    docker build -t dzlang .
    docker run -p 5000:5000 dzlang

Tests: `python -m unittest -v` (20 tests). The editor (CodeMirror) is loaded from a CDN, so internet is needed.

## The language
| DZLang | Meaning | DZLang | Meaning |
|---|---|---|---|
| ra9m | integer | ida / wla | if / else |
| kasr | float | madam | while |
| klam | string | dir / khlas | open / close a block |
| mantiq | boolean | goul | print |
| s7i7 / ghalet | true / false | sa9si | input |
| w / wela / machi | and / or / not | # | comment |

## Formal grammar (EBNF)
    program     = { statement } EOF ;
    statement   = declaration | assignment | print | input | if | while ;
    declaration = type IDENTIFIER [ "=" expression ] ;
    type        = "ra9m" | "kasr" | "klam" | "mantiq" ;
    assignment  = IDENTIFIER "=" expression ;
    print       = "goul" expression ;
    input       = "sa9si" IDENTIFIER ;
    if          = "ida" expression "dir" { statement } [ "wla" { statement } ] "khlas" ;
    while       = "madam" expression "dir" { statement } "khlas" ;

    expression  = and_expr { "wela" and_expr } ;
    and_expr    = not_expr { "w" not_expr } ;
    not_expr    = "machi" not_expr | comparison ;
    comparison  = sum [ ("==" | "!=" | "<" | "<=" | ">" | ">=") sum ] ;
    sum         = term { ("+" | "-") term } ;
    term        = unary { ("*" | "/" | "%") unary } ;
    unary       = "-" unary | primary ;
    primary     = INTEGER | FLOAT | STRING | BOOLEAN | IDENTIFIER | "(" expression ")" ;

## Tokens (regular expressions)
| Token | Pattern |
|---|---|
| IDENTIFIER | `[A-Za-z_][A-Za-z0-9_]*` (not a keyword) |
| INTEGER | `[0-9]+` |
| FLOAT | `[0-9]+\.[0-9]+` |
| STRING | `"[^"\n]*"` |
| BOOLEAN | `s7i7`, `ghalet` |
| OPERATOR | `== != <= >= + - * / % = < >` |
| SEPARATOR | `( )` |

## Semantic rules
- A variable must be declared before use, and only once in the same block.
- It must have a value before it is read.
- A variable declared inside `ida` or `madam` exists only in that block.
- `ra9m` can go into `kasr`, not the opposite.
- Conditions must be `mantiq`. `%` needs two `ra9m`. `+` also joins two `klam`.
- Division by a literal zero is an error.

## Running programs (Run button)
- Run executes only programs without lexical, syntax or semantic errors.
- `/` between two `ra9m` is an integer division (`7 / 2` gives `3`).
- `sa9si` opens a box asking for the value. A wrong value (like `abc` for a `ra9m`) is a runtime error.
- Runtime errors: division by a zero variable, wrong input, numbers or text too large, and programs that run more than 200,000 steps (infinite loops).

## Architecture
    index.html -> app.py -> compiler.py -> lexer.py -> parser.py -> semantic.py -> interpreter.py
      (UI)        (Flask)    (pipeline)    (tokens)    (tree)       (checks)      (Run)
