import math
import re

STEP_LIMIT = 200000
LINE_LIMIT = 2000
MAX_BITS = 10000
MAX_TEXT = 100000


class NeedInput(Exception):
    def __init__(self, name, kind):
        self.name = name
        self.kind = kind


class RuntimeFault(Exception):
    def __init__(self, message, node):
        self.message = message
        self.node = node


def cut_division(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


class Machine:
    def __init__(self, inputs):
        self.inputs = inputs
        self.used = 0
        self.steps = 0
        self.output = []
        self.scopes = [{}]
        self.where = None

    def tick(self, node):
        self.where = node
        self.steps += 1
        if self.steps > STEP_LIMIT:
            raise RuntimeFault("The program ran too long, maybe an infinite loop", node)

    def find(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]

    def block(self, statements):
        self.scopes.append({})
        for statement in statements:
            self.execute(statement)
        self.scopes.pop()

    def write(self, text, node):
        if len(self.output) >= LINE_LIMIT:
            raise RuntimeFault("Too many lines of output", node)
        self.output.append(text)

    def execute(self, node):
        self.tick(node)
        kind = node["kind"]
        if kind == "Declaration":
            value = self.evaluate(node["value"]) if node["value"] else self.default(node["type"])
            self.scopes[-1][node["name"]] = [node["type"], self.convert(node["type"], value)]
        elif kind == "Assignment":
            variable = self.find(node["name"])
            variable[1] = self.convert(variable[0], self.evaluate(node["value"]))
        elif kind == "Print":
            self.write(self.show(self.evaluate(node["value"])), node)
        elif kind == "Input":
            self.read(node)
        elif kind == "If":
            if self.evaluate(node["condition"]):
                self.block(node["then"])
            else:
                self.block(node["otherwise"])
        elif kind == "While":
            while self.evaluate(node["condition"]):
                self.tick(node)
                self.block(node["body"])

    @staticmethod
    def default(kind):
        return {"ra9m": 0, "kasr": 0.0, "klam": "", "mantiq": False}[kind]

    @staticmethod
    def convert(kind, value):
        return float(value) if kind == "kasr" else value

    @staticmethod
    def show(value):
        if value is True:
            return "s7i7"
        if value is False:
            return "ghalet"
        return str(value)

    def read(self, node):
        variable = self.find(node["name"])
        kind = variable[0]
        if self.used >= len(self.inputs):
            raise NeedInput(node["name"], kind)
        text = self.inputs[self.used]
        self.used += 1
        self.write("> " + text, node)
        variable[1] = self.parse_input(kind, text.strip() if kind != "klam" else text, node)

    @staticmethod
    def parse_input(kind, text, node):
        if kind == "ra9m" and re.fullmatch(r"-?[0-9]+", text):
            return int(text)
        if kind == "kasr" and re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", text):
            return float(text)
        if kind == "mantiq" and text in ("s7i7", "ghalet"):
            return text == "s7i7"
        if kind == "klam":
            return text
        raise RuntimeFault(f"'{text}' is not a valid {kind} value", node)

    def limit(self, value):
        if type(value) is int and value.bit_length() > MAX_BITS:
            raise RuntimeFault("The number is too large", self.where)
        if type(value) is float and (math.isinf(value) or math.isnan(value)):
            raise RuntimeFault("The number is too large", self.where)
        if type(value) is str and len(value) > MAX_TEXT:
            raise RuntimeFault("The text is too long", self.where)
        return value

    def evaluate(self, node):
        kind = node["kind"]
        if kind == "Literal":
            return self.literal(node)
        if kind == "Variable":
            return self.find(node["name"])[1]
        if kind == "Unary":
            value = self.evaluate(node["operand"])
            return (not value) if node["op"] == "machi" else -value
        return self.binary(node)

    def literal(self, node):
        kind, text = node["type"], node["value"]
        if kind == "ra9m":
            return self.limit(int(text))
        if kind == "kasr":
            return self.limit(float(text))
        if kind == "klam":
            return text[1:-1]
        return text == "s7i7"

    def binary(self, node):
        op = node["op"]
        a = self.evaluate(node["left"])
        if op == "w":
            return bool(a) and bool(self.evaluate(node["right"]))
        if op == "wela":
            return bool(a) or bool(self.evaluate(node["right"]))
        b = self.evaluate(node["right"])
        self.where = node
        if op == "==":
            return a == b
        if op == "!=":
            return a != b
        if op == "<":
            return a < b
        if op == "<=":
            return a <= b
        if op == ">":
            return a > b
        if op == ">=":
            return a >= b
        if op == "+":
            return self.limit(a + b)
        if op == "-":
            return self.limit(a - b)
        if op == "*":
            return self.limit(a * b)
        if b == 0:
            raise RuntimeFault("Division by zero", node)
        if type(a) is int and type(b) is int:
            if op == "/":
                return cut_division(a, b)
            return a - b * cut_division(a, b)
        return self.limit(a / b if op == "/" else math.fmod(a, b))


def run(tree, inputs):
    machine = Machine(inputs)
    need_input = None
    error = None
    try:
        for statement in tree["body"]:
            machine.execute(statement)
    except NeedInput as ask:
        need_input = {"name": ask.name, "type": ask.kind}
    except RuntimeFault as fault:
        error = fault_report(fault.message, fault.node)
    except (OverflowError, ValueError):
        error = fault_report("The number is too large", machine.where)
    return {"output": machine.output, "need_input": need_input, "error": error}


def fault_report(message, node):
    return {"phase": "Runtime", "message": message,
            "line": node["line"], "column": node["column"]}
