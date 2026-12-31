import unittest

from bootstrap.assembler import assemble
from bootstrap.compiler import CompilationError, compile_iol
from prototype.iol import IOLDiagnostic


class CompilerTests(unittest.TestCase):
    def test_constant_arithmetic_compiles_to_expected_result(self):
        source = "{ let result: i32 = 2 + 3 * 4; }"
        assembly = compile_iol(source)
        self.assertEqual(assembly, "addi x5, zero, 14\naddi a0, x5, 0\n")
        self.assertEqual(assemble(assembly), bytes.fromhex("93 02 E0 00 13 85 02 00"))

    def test_earlier_locals_and_addition_compile(self):
        source = "{ let left: i32 = 5; let right: i32 = 7; let result: i32 = left + right; }"
        assembly = compile_iol(source)
        self.assertEqual(assembly, "addi x5, zero, 5\naddi x6, zero, 7\nadd x7, x5, x6\naddi a0, x7, 0\n")

    def test_empty_program_returns_zero(self):
        self.assertEqual(compile_iol("{}"), "addi a0, zero, 0\n")

    def test_type_checker_rejects_invalid_source_before_lowering(self):
        with self.assertRaisesRegex(IOLDiagnostic, "initializer for 'value'"):
            compile_iol("{ let value: i32 = true; }")

    def test_boolean_local_compiles_to_zero_or_one(self):
        self.assertEqual(compile_iol("{ let ready: bool = true; }"), "addi x5, zero, 1\naddi a0, x5, 0\n")

    def test_assignment_type_mismatch_is_rejected(self):
        with self.assertRaisesRegex(IOLDiagnostic, "assignment to 'value' expects type i32"):
            compile_iol("{ let value: i32 = 1; value = true; }")

    def test_nonconstant_multiplication_is_not_supported_yet(self):
        source = "{ let left: i32 = 2; let right: i32 = 3; let product: i32 = left * right; }"
        with self.assertRaisesRegex(CompilationError, r"non-constant operator '\*' is not supported yet"):
            compile_iol(source)

    def test_addition_output_round_trips_through_assembler(self):
        source = "{ let left: i32 = 5; let right: i32 = 7; let result: i32 = left + right; }"
        self.assertEqual(len(assemble(compile_iol(source))), 16)

    def test_mutable_local_assignment_compiles(self):
        source = "{ let value: i32 = 9; value = 12; }"
        self.assertEqual(compile_iol(source), "addi x5, zero, 9\naddi x6, zero, 12\naddi x5, x6, 0\naddi a0, x5, 0\n")

    def test_runtime_subtraction_compiles(self):
        source = "{ let value: i32 = 9; value = value - 3; }"
        assembly = compile_iol(source)
        self.assertEqual(assembly, "addi x5, zero, 9\naddi x6, zero, 3\nsub x7, x5, x6\naddi x5, x7, 0\naddi a0, x5, 0\n")
        self.assertEqual(len(assemble(assembly)), 20)

    def test_if_else_assignments_compile_to_branches(self):
        source = "{ let value: i32 = 0; let ready: bool = true; if ready { value = 1; } else { value = 2; } }"
        assembly = compile_iol(source)
        self.assertIn("beq x6, zero, iol_label_0", assembly)
        self.assertIn("jal zero, iol_label_1", assembly)
        self.assertEqual(len(assemble(assembly)) % 4, 0)

    def test_while_loop_compiles_back_edge(self):
        source = "{ let count: i32 = 0; while count < 3 { count = count + 1; } }"
        assembly = compile_iol(source)
        self.assertIn("iol_label_0:", assembly)
        self.assertIn("bge x5, x6, iol_label_1", assembly)
        self.assertIn("jal zero, iol_label_0", assembly)
        self.assertEqual(len(assemble(assembly)) % 4, 0)

    def test_all_comparison_conditions_lower_to_branches(self):
        expected = {
            "<": "bge x5, x6, iol_label_0",
            "<=": "blt x6, x5, iol_label_0",
            ">": "bge x6, x5, iol_label_0",
            ">=": "blt x5, x6, iol_label_0",
            "==": "bne x5, x6, iol_label_0",
            "!=": "beq x5, x6, iol_label_0",
        }
        for operator, branch in expected.items():
            with self.subTest(operator=operator):
                source = f"{{ let left: i32 = 1; let right: i32 = 2; if left {operator} right {{ left = 3; }} }}"
                self.assertIn(branch, compile_iol(source))

    def test_control_block_declarations_are_rejected(self):
        with self.assertRaisesRegex(CompilationError, "declarations inside control-flow blocks are not supported"):
            compile_iol("{ let ready: bool = true; if ready { let value: i32 = 1; } }")


if __name__ == "__main__":
    unittest.main()
