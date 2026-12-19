import unittest

from compiler import compile_source, run_source


class TestCompiler(unittest.TestCase):
    def assert_valid(self, code):
        self.assertEqual(compile_source(code)["errors"], [], code)

    def assert_error(self, code, phase, text):
        errors = compile_source(code)["errors"]
        self.assertTrue(errors, code)
        self.assertEqual(errors[0]["phase"], phase, errors)
        self.assertIn(text, errors[0]["message"])

    def test_declarations_and_assignments(self):
        self.assert_valid('ra9m a = 1\nkasr b = a\nklam c\nc = "salam"\nmantiq d = s7i7')

    def test_arithmetic(self):
        self.assert_valid("kasr x = (2 + 3) * 4 / 2 - -1\nra9m r = 10 % 3")

    def test_input_output(self):
        self.assert_valid('ra9m n\ngoul "ch7al? "\nsa9si n\ngoul n')

    def test_condition(self):
        self.assert_valid('ra9m a = 5\nida a > 2 w machi a == 9 dir\n goul "ih"\nwla\n goul "lala"\nkhlas')

    def test_loop(self):
        self.assert_valid("ra9m i = 0\nmadam i < 3 dir\n goul i\n i = i + 1\nkhlas")

    def test_lexical_errors(self):
        self.assert_error("ra9m a = 5 @", "Lexical", "Unknown character")
        self.assert_error('klam s = "abc', "Lexical", "not closed")
        self.assert_error("ra9m a = 12ab", "Lexical", "Invalid number")

    def test_syntax_errors(self):
        self.assert_error("ra9m = 5", "Syntax", "variable name")
        self.assert_error("ida s7i7\n goul 1\nkhlas", "Syntax", "'dir'")
        self.assert_error("madam s7i7 dir\n goul 1", "Syntax", "'khlas'")
        self.assert_error("goul (1 + 2", "Syntax", "')'")
        self.assert_error("khlas", "Syntax", "instruction")

    def test_one_missing_dir_gives_one_error(self):
        self.assertEqual(len(compile_source("ida s7i7\n goul 1\nkhlas")["errors"]), 1)

    def test_semantic_errors(self):
        self.assert_error("x = 1", "Semantic", "not declared")
        self.assert_error("ra9m x\nra9m x", "Semantic", "already declared")
        self.assert_error('ra9m x = "a"', "Semantic", "Cannot put")
        self.assert_error("ra9m x = 2.5", "Semantic", "Cannot put")
        self.assert_error('goul 1 + "a"', "Semantic", "cannot be used")
        self.assert_error("ida 5 dir\nkhlas", "Semantic", "must be mantiq")
        self.assert_error("goul 4 / 0", "Semantic", "Division by zero")
        self.assert_error("ra9m x\ngoul x", "Semantic", "before it has a value")

    def test_block_scope(self):
        self.assert_error("ida s7i7 dir\n ra9m y = 1\nkhlas\ngoul y", "Semantic", "not declared")

    def test_both_branches_give_value(self):
        self.assert_valid("ra9m x\nida s7i7 dir\n x = 1\nwla\n x = 2\nkhlas\ngoul x")
        self.assert_error("ra9m x\nida s7i7 dir\n x = 1\nkhlas\ngoul x", "Semantic", "before")


class TestRun(unittest.TestCase):
    def output(self, code, inputs=()):
        result = run_source(code, list(inputs))
        self.assertEqual(result["errors"], [], result["errors"])
        return result["output"]

    def test_print_and_math(self):
        self.assertEqual(self.output('goul "salam"\ngoul 2 + 3 * 4\ngoul 7 / 2\ngoul -7 / 2\ngoul 7 % 3\ngoul 7 / 2.0'),
                         ["salam", "14", "3", "-3", "1", "3.5"])

    def test_loop_sum(self):
        code = "ra9m i = 1\nra9m s = 0\nmadam i <= 5 dir\n s = s + i\n i = i + 1\nkhlas\ngoul s"
        self.assertEqual(self.output(code), ["15"])

    def test_condition_and_booleans(self):
        code = 'ra9m a = 5\nida a > 2 w machi a == 9 dir\n goul s7i7\nwla\n goul ghalet\nkhlas'
        self.assertEqual(self.output(code), ["s7i7"])

    def test_strings_and_floats(self):
        self.assertEqual(self.output('klam a = "dz"\ngoul a + "lang"\nkasr x = 2\ngoul x'), ["dzlang", "2.0"])

    def test_input_is_asked_then_used(self):
        code = "ra9m age\nsa9si age\ngoul age + 1"
        ask = run_source(code, [])
        self.assertEqual(ask["need_input"], {"name": "age", "type": "ra9m"})
        self.assertEqual(self.output(code, ["20"]), ["> 20", "21"])

    def test_runtime_errors(self):
        result = run_source("ra9m a = 0\ngoul 5 / a", [])
        self.assertEqual(result["errors"][0]["phase"], "Runtime")
        result = run_source("ra9m a\nsa9si a", ["abc"])
        self.assertIn("not a valid ra9m", result["errors"][0]["message"])

    def test_infinite_loop_is_stopped(self):
        result = run_source("madam s7i7 dir\nkhlas", [])
        self.assertIn("too long", result["errors"][0]["message"])

    def test_huge_values_are_stopped(self):
        result = run_source("ra9m a = 2\nmadam s7i7 dir\n a = a * a\nkhlas", [])
        self.assertIn("too large", result["errors"][0]["message"])
        result = run_source('klam t = "ab"\nmadam s7i7 dir\n t = t + t\nkhlas', [])
        self.assertIn("too long", result["errors"][0]["message"])

    def test_program_with_errors_does_not_run(self):
        result = run_source("goul x", [])
        self.assertFalse(result["ran"])
        self.assertEqual(result["errors"][0]["phase"], "Semantic")


if __name__ == "__main__":
    unittest.main()
