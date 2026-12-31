import unittest

from prototype.iol import IOLDiagnostic, IOLTrap, Interpreter, compile_source, run_source


EXAMPLES = [
    ("{}", []),
    ("{ let count: i32 = 3; }", []),
    ("{ let total: i32 = 2 + 3 * 4; }", []),
    ("{ let ready: bool = true; }", []),
    ("{ let close: bool = 2 < 5; if close { let speed: i32 = 0; } else { let speed: i32 = 1; } }", []),
    ("{ let count: i32 = 0; while count < 3 { count = count + 1; } }", []),
    ("{ let samples: [i32; 4] = [0, 0, 0, 0]; }", []),
    ("uses motor; { motor.stop(); }", [("motor.stop", None)]),
    ("{ loop every 20 ms { let tick: i32 = 1; } }", []),
    ("uses distance; uses motor; { loop every 20 ms { if distance.is_near() { motor.stop(); } else { motor.forward(40); } } }", [("motor.stop", None)]),
]


BAD_PROGRAMS = [
    ("{ let value: i32 = 1 }", "expected ';'"),
    ("{ let value: i32 = missing; }", "unknown local name 'missing'"),
    ("{ let value: i32 = 1; let value: i32 = 2; }", "duplicate local declaration 'value'"),
    ("{ let value: bool = 1; }", "expected bool"),
    ("{ if 1 { } }", "if condition must have type bool"),
    ("{ let values: [i32; 0] = [1]; }", "array size must be greater than zero"),
    ("{ motor.stop(); }", "device 'motor' is not permitted"),
    ("uses motor; { motor.reverse(); }", "unknown device call motor.reverse"),
    ("uses motor; { motor.forward(); }", "expects 1 argument"),
    ("{ let values: [i32; 2] = [1, 2, 3]; }", "expected ('array', 'i32', 2)"),
]


class IOLPrototypeTests(unittest.TestCase):
    def test_all_ten_spec_examples_run(self):
        self.assertEqual(len(EXAMPLES), 10)
        for index, (source, expected_events) in enumerate(EXAMPLES, start=1):
            with self.subTest(example=index):
                compile_source(source)
                self.assertEqual(run_source(source), expected_events)

    def test_all_ten_bad_programs_are_rejected_with_locations(self):
        self.assertEqual(len(BAD_PROGRAMS), 10)
        for index, (source, expected_message) in enumerate(BAD_PROGRAMS, start=1):
            with self.subTest(bad_program=index):
                with self.assertRaises(IOLDiagnostic) as caught:
                    run_source(source)
                self.assertIn(expected_message, str(caught.exception))
                self.assertRegex(str(caught.exception), r"line \d+, column \d+:")

    def test_missing_sensor_reading_takes_stop_branch(self):
        source = EXAMPLES[9][0]
        self.assertEqual(run_source(source, near=True), [("motor.stop", None)])

    def test_far_sensor_reading_allows_forward_branch(self):
        source = EXAMPLES[9][0]
        self.assertEqual(run_source(source, near=False), [("motor.forward", 40)])

    def test_out_of_bounds_array_access_traps_and_stops_motor(self):
        source = "uses motor; { let values: [i32; 1] = [4]; motor.forward(values[1]); }"
        machine = Interpreter(compile_source(source))
        with self.assertRaisesRegex(IOLTrap, "array index out of bounds"):
            machine.run()
        self.assertEqual(machine.events, [("motor.stop", None)])


if __name__ == "__main__":
    unittest.main()
