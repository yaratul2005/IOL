# IOL language specification, draft 0

Status: Phase 0 draft. This document defines the first syntax and static type rules for review; it is not an implemented language yet.

## Goals

IOL programs should be small, readable, statically typed, and explicit about the robot devices they may use. Programs do not allocate memory implicitly. Array sizes are fixed in the type, and indexing is bounds-checked at runtime.

## Program structure

A program contains zero or more device permission declarations followed by one block. A permission declaration grants a program access to one named device. A device call without its matching declaration is a static error.

```text
program       = { permission } block ;
permission    = "uses" identifier ";" ;
block         = "{" { statement } "}" ;
```

## Grammar

The grammar below is EBNF. `identifier`, `integer`, and `boolean` are lexical tokens. Whitespace and comments separate tokens; comments begin with `//` and continue to the end of the line.

```text
statement     = declaration | assignment | if_stmt | while_stmt
              | timed_loop | expression ";" ;
declaration   = "let" identifier ":" type "=" expression ";" ;
assignment    = identifier "=" expression ";"
              | identifier "[" expression "]" "=" expression ";" ;
if_stmt       = "if" expression block [ "else" block ] ;
while_stmt    = "while" expression block ;
timed_loop    = "loop" "every" integer "ms" block ;
type          = "i32" | "bool" | "[" type ";" integer "]" ;
expression    = comparison ;
comparison    = sum [ ("==" | "!=" | "<" | "<=" | ">" | ">=") sum ] ;
sum           = product { ("+" | "-") product } ;
product       = unary { ("*" | "/" | "%") unary } ;
unary         = [ "!" | "-" ] primary ;
primary       = integer | boolean | identifier
              | identifier "[" expression "]"
              | identifier "." identifier "(" [ arguments ] ")"
              | "[" [ arguments ] "]"
              | "(" expression ")" ;
arguments     = expression { "," expression } ;
```

Operators associate left to right at each level. Precedence from highest to lowest is: indexing and calls, unary, `* / %`, `+ -`, comparisons. Comparisons cannot be chained. `true` and `false` are boolean literals. Identifiers start with an ASCII letter or underscore and continue with ASCII letters, digits, or underscores.

## Types and checks

- `i32` is a signed 32-bit integer; arithmetic overflow is a runtime trap in this draft.
- `bool` has the values `true` and `false`.
- `[T; N]` is a fixed-size array of `N` values of type `T`; `N` must be a positive integer literal. Index expressions must have type `i32`. An out-of-range index stops the program safely.
- An array literal is `[expression, ...]`. It must contain at least one value; every value must have the same type, and the number of values must match the declared array length.
- `+`, `-`, `*`, `/`, and `%` take two `i32` values and produce `i32`. Division by zero traps.
- `!` takes `bool`; unary `-` takes `i32`.
- Comparisons take two `i32` values and produce `bool`. Equality and inequality also accept two `bool` values.
- `if` and `while` conditions must have type `bool`.
- A declaration's initializer must match its declared type. Names cannot be declared twice in the same block. An assignment must target a declared mutable local and have a matching type. Locals are mutable after declaration.
- The Phase 0 device API has `distance.is_near() -> bool`, `motor.stop() -> unit`, and `motor.forward(i32) -> unit`. Calls require the matching `uses` declaration. `distance.is_near()` returns `true` if the sensor reading is missing or invalid, so the example's conservative branch stops the motor. `motor.forward` accepts speeds from 0 through 100; an out-of-range value traps. A `unit` call is allowed as an expression statement and cannot initialize a local or appear in an operator.
- `loop every N ms` requires a positive integer literal `N`; timing guarantees are not defined in this draft.

## Error rules

A conforming compiler must reject a program with a source location and a plain-language explanation when it has invalid syntax, an unknown local name, a duplicate local declaration in the same block, a type mismatch, a non-boolean condition, an invalid array size, a device call without permission, or a call absent from the declared device API. Runtime traps must stop the program and leave actuators in their safe stopped state. Diagnostics should identify the relevant name or expression and state the expected type or permission where applicable.

## Non-goals for this draft

This draft does not define functions, recursion, pointers, dynamic allocation, strings, floating-point values, concurrency, interrupts, user-defined types, modules, macros, exceptions, a tensor system, or a complete device API. It does not claim a program is safe merely because it type-checks. Board-specific memory maps, startup code, and flashing formats belong to target-specific documents.

## Ten Phase 0 example programs

Each example below uses only productions in the grammar. The short parse note names the outer structure so the examples can be checked by hand.

### 1. Empty program

```iol
{}
```

Parse: `program → block`; the block has no statements.

### 2. Integer declaration

```iol
{
    let count: i32 = 3;
}
```

Parse: block → declaration; initializer is an integer primary.

### 3. Arithmetic initializer

```iol
{
    let total: i32 = 2 + 3 * 4;
}
```

Parse: declaration initializer → sum; its right product contains `3 * 4`.

### 4. Boolean initializer

```iol
{
    let ready: bool = true;
}
```

Parse: block → declaration; initializer is a boolean primary.

### 5. If with else

```iol
{
    let close: bool = 2 < 5;
    if close {
        let speed: i32 = 0;
    } else {
        let speed: i32 = 1;
    }
}
```

Parse: block → declaration, `if_stmt`; the condition is a comparison and each branch is a block.

### 6. While loop

```iol
{
    let count: i32 = 0;
    while count < 3 {
        count = count + 1;
    }
}
```

Parse: block → declaration, `while_stmt`; its body contains an assignment.

### 7. Fixed-size array

```iol
{
    let samples: [i32; 4] = [0, 0, 0, 0];
}
```

Parse: block → declaration; the type is `[type; integer]` and initializer is an array literal containing four integer expressions.

### 8. Declared motor permission and call

```iol
uses motor;
{
    motor.stop();
}
```

Parse: program → permission, block; the statement is a zero-argument member call. The call matches the declared motor API.

### 9. Timed loop

```iol
{
    loop every 20 ms {
        let tick: i32 = 1;
    }
}
```

Parse: block → `timed_loop`; its body is a block containing one declaration.

### 10. Declared sensor and motor permissions

```iol
uses distance;
uses motor;
{
    loop every 20 ms {
        if distance.is_near() {
            motor.stop();
        } else {
            motor.forward(40);
        }
    }
}
```

Parse: program → two permissions, block; block → timed loop; loop body → if statement with two blocks. The condition and both motor calls match the declared device APIs.

## Phase 0 open decisions

1. Specify local scope lookup and integer literal range.
2. Decide whether comments should have forms beyond `//`.
3. Specify program entry behavior and the relationship between permissions and a board's physical configuration.
