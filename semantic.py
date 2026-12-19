NUMBERS = ("ra9m", "kasr")


class Analyzer:
    def __init__(self):
        self.errors = []
        self.scopes = [{}]
        self.table = []

    def error(self, node, message):
        self.errors.append({"phase": "Semantic", "message": message,
                            "line": node["line"], "column": node["column"]})

    def lookup(self, node):
        for scope in reversed(self.scopes):
            if node["name"] in scope:
                return scope[node["name"]]
        self.error(node, f"Variable '{node['name']}' is not declared")
        return None

    @staticmethod
    def compatible(target, source):
        return target == source or (target == "kasr" and source == "ra9m")

    def block(self, statements):
        self.scopes.append({})
        for statement in statements:
            self.statement(statement)
        self.scopes.pop()

    def statement(self, node):
        kind = node["kind"]
        if kind == "Declaration":
            value_type = self.expression(node["value"]) if node["value"] else None
            if node["name"] in self.scopes[-1]:
                self.error(node, f"Variable '{node['name']}' is already declared")
                return
            symbol = {"name": node["name"], "type": node["type"], "line": node["line"],
                      "ready": node["value"] is not None}
            self.scopes[-1][node["name"]] = symbol
            self.table.append(symbol)
            self.check_store(node, node["type"], value_type)
        elif kind == "Assignment":
            value_type = self.expression(node["value"])
            symbol = self.lookup(node)
            if symbol:
                self.check_store(node, symbol["type"], value_type)
                symbol["ready"] = True
        elif kind == "Input":
            symbol = self.lookup(node)
            if symbol:
                symbol["ready"] = True
        elif kind == "Print":
            self.expression(node["value"])
        elif kind == "If":
            self.condition(node)
            before = self.snapshot()
            self.block(node["then"])
            after_then = self.snapshot()
            self.restore(before)
            self.block(node["otherwise"])
            for symbol, was_ready in zip(self.table, after_then):
                symbol["ready"] = symbol["ready"] and was_ready
        elif kind == "While":
            self.condition(node)
            before = self.snapshot()
            self.block(node["body"])
            self.restore(before)

    def snapshot(self):
        return [symbol["ready"] for symbol in self.table]

    def restore(self, saved):
        for symbol, ready in zip(self.table, saved):
            symbol["ready"] = ready

    def check_store(self, node, target, source):
        if source and not self.compatible(target, source):
            self.error(node, f"Cannot put a {source} value in {target} variable '{node['name']}'")

    def condition(self, node):
        result = self.expression(node["condition"])
        if result and result != "mantiq":
            self.error(node["condition"], f"Condition must be mantiq, not {result}")

    def expression(self, node):
        kind = node["kind"]
        if kind == "Literal":
            return node["type"]
        if kind == "Variable":
            symbol = self.lookup(node)
            if not symbol:
                return None
            if not symbol["ready"]:
                self.error(node, f"Variable '{node['name']}' is used before it has a value")
            return symbol["type"]
        if kind == "Unary":
            operand = self.expression(node["operand"])
            if operand is None:
                return None
            allowed = ("mantiq",) if node["op"] == "machi" else NUMBERS
            if operand in allowed:
                return operand
            self.error(node, f"Operator '{node['op']}' cannot be used on {operand}")
            return None
        return self.binary(node)

    def binary(self, node):
        op = node["op"]
        left = self.expression(node["left"])
        right = self.expression(node["right"])
        if left is None or right is None:
            return None

        numbers = left in NUMBERS and right in NUMBERS
        if op in ("/", "%") and self.is_zero(node["right"]):
            self.error(node, "Division by zero")
            return None
        if op in ("+", "-", "*", "/"):
            if numbers:
                return "kasr" if "kasr" in (left, right) else "ra9m"
            if op == "+" and left == right == "klam":
                return "klam"
        elif op == "%" and left == right == "ra9m":
            return "ra9m"
        elif op in ("<", "<=", ">", ">=") and numbers:
            return "mantiq"
        elif op in ("==", "!=") and (numbers or left == right):
            return "mantiq"
        elif op in ("w", "wela") and left == right == "mantiq":
            return "mantiq"

        self.error(node, f"Operator '{op}' cannot be used between {left} and {right}")
        return None

    @staticmethod
    def is_zero(node):
        return node["kind"] == "Literal" and node["type"] in NUMBERS and float(node["value"]) == 0


def analyze(tree):
    analyzer = Analyzer()
    for statement in tree["body"]:
        analyzer.statement(statement)
    table = [{k: s[k] for k in ("name", "type", "line")} for s in analyzer.table]
    return table, analyzer.errors
