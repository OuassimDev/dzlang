from interpreter import run
from lexer import tokenize
from parser import parse
from semantic import analyze


def compile_source(source):
    tokens, lexical = tokenize(source)
    tree, syntax = parse(tokens)
    symbols, semantic = [], []
    checked = not lexical and not syntax
    if checked:
        symbols, semantic = analyze(tree)
    return {"tokens": tokens[:-1], "tree": tree, "symbols": symbols,
            "errors": lexical + syntax + semantic, "semantic_checked": checked,
            "ran": False, "output": [], "need_input": None}


def run_source(source, inputs):
    result = compile_source(source)
    if result["errors"]:
        return result
    outcome = run(result["tree"], inputs)
    result["ran"] = True
    result["output"] = outcome["output"]
    result["need_input"] = outcome["need_input"]
    if outcome["error"]:
        result["errors"].append(outcome["error"])
    return result
