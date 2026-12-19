TYPES = ("ra9m", "kasr", "klam", "mantiq")
STATEMENT_WORDS = TYPES + ("ida", "madam", "goul", "sa9si", "wla", "khlas")
COMPARISONS = ("==", "!=", "<", "<=", ">", ">=")


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.errors = []

    def current(self):
        return self.tokens[self.pos]

    def advance(self):
        token = self.current()
        if token["type"] != "EOF":
            self.pos += 1
        return token

    def check(self, *values):
        token = self.current()
        return token["type"] in ("KEYWORD", "OPERATOR", "SEPARATOR") and token["value"] in values

    def report(self, message):
        token = self.current()
        self.errors.append({"phase": "Syntax", "message": f"{message}, found '{token['value']}'",
                            "line": token["line"], "column": token["column"]})

    def fail(self, message):
        self.report(message)
        raise ParseError()

    def expect(self, value):
        if not self.check(value):
            self.fail(f"Expected '{value}'")
        return self.advance()

    def expect_name(self):
        if self.current()["type"] != "IDENTIFIER":
            self.fail("Expected a variable name")
        return self.advance()

    def synchronize(self, start):
        if self.pos == start:
            self.advance()
        while self.current()["type"] != "EOF":
            token = self.current()
            new_line = token["line"] > self.tokens[self.pos - 1]["line"]
            if self.check(*STATEMENT_WORDS) or (token["type"] == "IDENTIFIER" and new_line):
                return
            self.advance()

    def parse(self):
        program = self.statements(stop=())
        return {"kind": "Program", "body": program}

    def statements(self, stop):
        body = []
        while self.current()["type"] != "EOF" and not self.check(*stop):
            start = self.pos
            try:
                body.append(self.statement())
            except ParseError:
                self.synchronize(start)
        return body

    def statement(self):
        token = self.current()
        if self.check(*TYPES):
            return self.declaration()
        if token["type"] == "IDENTIFIER":
            return self.assignment()
        if self.check("goul"):
            self.advance()
            return self.node("Print", token, value=self.expression())
        if self.check("sa9si"):
            self.advance()
            return self.node("Input", token, name=self.expect_name()["value"])
        if self.check("ida"):
            return self.if_statement()
        if self.check("madam"):
            return self.while_statement()
        self.fail("Expected an instruction")

    def declaration(self):
        var_type = self.advance()["value"]
        name = self.expect_name()
        value = None
        if self.check("="):
            self.advance()
            value = self.expression()
        return self.node("Declaration", name, type=var_type, name=name["value"], value=value)

    def assignment(self):
        name = self.advance()
        self.expect("=")
        return self.node("Assignment", name, name=name["value"], value=self.expression())

    def if_statement(self):
        start = self.advance()
        condition = self.expression()
        self.expect_dir()
        then_body = self.statements(stop=("wla", "khlas"))
        else_body = []
        if self.check("wla"):
            self.advance()
            else_body = self.statements(stop=("khlas",))
        self.expect("khlas")
        return self.node("If", start, condition=condition, then=then_body, otherwise=else_body)

    def while_statement(self):
        start = self.advance()
        condition = self.expression()
        self.expect_dir()
        body = self.statements(stop=("khlas",))
        self.expect("khlas")
        return self.node("While", start, condition=condition, body=body)

    def expect_dir(self):
        if self.check("dir"):
            self.advance()
        else:
            self.report("Expected 'dir'")

    def expression(self):
        return self.binary(self.and_expr, ("wela",))

    def and_expr(self):
        return self.binary(self.not_expr, ("w",))

    def not_expr(self):
        if self.check("machi"):
            op = self.advance()
            return self.node("Unary", op, op="machi", operand=self.not_expr())
        return self.comparison()

    def comparison(self):
        left = self.sum()
        if self.check(*COMPARISONS):
            op = self.advance()
            left = self.node("Binary", op, op=op["value"], left=left, right=self.sum())
        return left

    def sum(self):
        return self.binary(self.term, ("+", "-"))

    def term(self):
        return self.binary(self.unary, ("*", "/", "%"))

    def binary(self, next_rule, operators):
        left = next_rule()
        while self.check(*operators):
            op = self.advance()
            left = self.node("Binary", op, op=op["value"], left=left, right=next_rule())
        return left

    def unary(self):
        if self.check("-"):
            op = self.advance()
            return self.node("Unary", op, op="-", operand=self.unary())
        return self.primary()

    def primary(self):
        token = self.current()
        literals = {"INTEGER": "ra9m", "FLOAT": "kasr", "STRING": "klam", "BOOLEAN": "mantiq"}
        if token["type"] in literals:
            self.advance()
            return self.node("Literal", token, type=literals[token["type"]], value=token["value"])
        if token["type"] == "IDENTIFIER":
            self.advance()
            return self.node("Variable", token, name=token["value"])
        if self.check("("):
            self.advance()
            inner = self.expression()
            self.expect(")")
            return inner
        self.fail("Expected a value")

    @staticmethod
    def node(kind, token, **fields):
        return {"kind": kind, "line": token["line"], "column": token["column"], **fields}


def parse(tokens):
    parser = Parser(tokens)
    return parser.parse(), parser.errors
