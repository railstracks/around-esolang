#!/usr/bin/env python3
"""
↻ (around) — an esolang where meaning is circular
Interpreter v0.1

Programs define named vocabularies using {name{body}} syntax and invoke them
with @name. Invocations either ground (expand to basic brainfuck ops and execute)
or remain ungrounded (cycle through definitions, emit a trace of the attempt).

Usage:
    python3 around.py program.↻
    python3 around.py -e "CODE"
    echo "@hw" | python3 around.py  # stdin
"""

import sys
import re

# ─── Parsing ──────────────────────────────────────────────────────────────

class Parser:
    """Parse ↻ source into (definitions, program_body)."""

    BASIC_OPS = set('><+-.,[]')

    def __init__(self, source: str):
        # Strip comments (# to end of line)
        source = re.sub(r'#[^\n]*', '', source)
        self.source = source
        self.definitions = {}  # name → raw body string
        self.body = []         # remaining tokens after extraction
        self._parse()

    def _parse(self):
        i = 0
        s = self.source
        while i < len(s):
            c = s[i]
            # Skip whitespace
            if c.isspace():
                i += 1
                continue
            # Definition: {name{...}}
            if c == '{':
                name, body, end = self._parse_def(s, i)
                self.definitions[name] = body
                i = end
            # Invocation: @name
            elif c == '@':
                j = i + 1
                name_chars = []
                while j < len(s) and (s[j].isalnum() or s[j] == '_'):
                    name_chars.append(s[j])
                    j += 1
                name = ''.join(name_chars)
                if not name:
                    raise SyntaxError(f"@ at position {i} not followed by a name")
                self.body.append(('invoke', name))
                i = j
            # Basic brainfuck op
            elif c in self.BASIC_OPS:
                self.body.append(('basic', c))
                i += 1
            else:
                # Unknown character — skip silently
                i += 1

    def _parse_def(self, s: str, start: int) -> tuple:
        """Parse {name{body}} starting at s[start] == '{'."""
        assert s[start] == '{'
        i = start + 1
        # Read name
        name_chars = []
        while i < len(s) and (s[i].isalnum() or s[i] == '_'):
            name_chars.append(s[i])
            i += 1
        name = ''.join(name_chars)
        if not name:
            raise SyntaxError(f"Empty definition name at position {start}")
        # Expect inner '{'
        if i >= len(s) or s[i] != '{':
            raise SyntaxError(f"Expected '{{' after definition name '{name}' at position {i}")
        i += 1  # skip inner '{'
        # Read body — track brace depth for nesting
        body_chars = []
        depth = 1
        while i < len(s):
            if s[i] == '{':
                depth += 1
                body_chars.append(s[i])
            elif s[i] == '}':
                depth -= 1
                if depth == 0:
                    break
                body_chars.append(s[i])
            else:
                body_chars.append(s[i])
            i += 1
        if depth != 0:
            raise SyntaxError(f"Unclosed definition '{name}' starting at position {start}")
        body = ''.join(body_chars)
        return name, body, i + 1  # skip closing '}'


# ─── Expansion ────────────────────────────────────────────────────────────

class Trace:
    """Result of an expansion attempt."""
    GROUNDED = 'grounded'
    CYCLE = 'cycle'
    DEPTH = 'depth'
    UNDEFINED = 'undefined'

    def __init__(self, name: str, status: str, children=None, ops=None):
        self.name = name
        self.status = status  # one of GROUNDED, CYCLE, DEPTH, UNDEFINED
        self.children = children or []  # list of Trace
        self.ops = ops  # expanded ops if grounded, else None

    @property
    def is_grounded(self):
        return self.status == self.GROUNDED

    def to_string(self, indent=0):
        prefix = '  ' * indent
        if self.status == self.GROUNDED:
            return f"{prefix}{self.name}: grounded"
        elif self.status == self.UNDEFINED:
            return f"{prefix}{self.name}: undefined"
        elif self.status == self.CYCLE:
            return f"{prefix}{self.name}: cycle"
        elif self.status == self.DEPTH:
            return f"{prefix}{self.name}: depth-limit"
        # Complex trace
        children_str = ', '.join(c.to_string(indent + 1) for c in self.children)
        return f"{prefix}{self.name} → [{children_str}]"


def expand(name: str, definitions: dict, visited: set = None, depth: int = 0,
           max_depth: int = 64) -> tuple:
    """
    Expand a defined name into basic ops or a trace.

    Returns (ops_list | None, Trace).
    If ops_list is not None, the expansion grounded.
    If ops_list is None, the Trace describes why it didn't.
    """
    if visited is None:
        visited = set()

    trace = Trace(name, Trace.GROUNDED)

    # Cycle detection
    if name in visited:
        return None, Trace(name, Trace.CYCLE)

    # Undefined
    if name not in definitions:
        return None, Trace(name, Trace.UNDEFINED)

    # Depth limit
    if depth >= max_depth:
        return None, Trace(name, Trace.DEPTH)

    body = definitions[name]
    new_visited = visited | {name}
    ops = []
    has_ungrounded = False

    # Tokenize the body
    i = 0
    while i < len(body):
        c = body[i]
        if c.isspace():
            i += 1
            continue
        # Nested definition
        if c == '{':
            # Parse nested definition (inline)
            inner_parser = Parser(body[i:])
            # Actually, nested defs are complex. For now, skip.
            i += 1
            continue
        # Invocation
        if c == '@':
            j = i + 1
            name_chars = []
            while j < len(body) and (body[j].isalnum() or body[j] == '_'):
                name_chars.append(body[j])
                j += 1
            inner_name = ''.join(name_chars)
            inner_ops, inner_trace = expand(inner_name, definitions, new_visited,
                                             depth + 1, max_depth)
            trace.children.append(inner_trace)
            if inner_ops is None:
                has_ungrounded = True
            else:
                ops.extend(inner_ops)
            i = j
        # Basic op
        elif c in '><+-.,[]':
            ops.append(('basic', c))
            i += 1
        else:
            i += 1

    if has_ungrounded:
        trace.status = 'complex'
        return None, trace
    else:
        trace.ops = ops
        return ops, trace


# ─── Brainfuck VM ────────────────────────────────────────────────────────

class BrainfuckVM:
    """Minimal brainfuck interpreter."""

    def __init__(self, tape_size=30000):
        self.tape = [0] * tape_size
        self.ptr = 0
        self.input_buf = []
        self.output_buf = []

    def run(self, ops: list, input_data: str = ''):
        """Execute a list of ('basic', op) tuples."""
        self.input_buf = list(input_data)
        self._execute(ops, 0)

    def _execute(self, ops: list, start: int, max_steps: int = 500000) -> int:
        """Execute ops, return index after last executed."""
        bracket_map = self._build_brackets(ops)
        pc = 0
        steps = 0
        while pc < len(ops) and steps < max_steps:
            kind, op = ops[pc]
            if kind != 'basic':
                pc += 1
                continue
            if op == '>':
                self.ptr = (self.ptr + 1) % len(self.tape)
            elif op == '<':
                self.ptr = (self.ptr - 1) % len(self.tape)
            elif op == '+':
                self.tape[self.ptr] = (self.tape[self.ptr] + 1) % 256
            elif op == '-':
                self.tape[self.ptr] = (self.tape[self.ptr] - 1) % 256
            elif op == '.':
                self.output_buf.append(chr(self.tape[self.ptr] % 256))
            elif op == ',':
                if self.input_buf:
                    self.tape[self.ptr] = ord(self.input_buf.pop(0))
                else:
                    self.tape[self.ptr] = 0
            elif op == '[':
                if self.tape[self.ptr] == 0:
                    pc = bracket_map[pc]
            elif op == ']':
                if self.tape[self.ptr] != 0:
                    pc = bracket_map[pc]
            pc += 1
            steps += 1

    @staticmethod
    def _build_brackets(ops: list) -> dict:
        """Build a bracket pair map for brainfuck loops."""
        bm = {}
        stack = []
        for i, (kind, op) in enumerate(ops):
            if kind == 'basic':
                if op == '[':
                    stack.append(i)
                elif op == ']':
                    if stack:
                        j = stack.pop()
                        bm[j] = i
                        bm[i] = j
        return bm


# ─── Trace Formatting ────────────────────────────────────────────────────

def format_trace(trace: Trace) -> str:
    """Format a trace as a ↻ output comment."""
    return '⟨' + _format_trace_inner(trace) + '⟩'


def _format_trace_inner(trace: Trace) -> str:
    if trace.status == Trace.GROUNDED:
        return f"{trace.name}: grounded"
    elif trace.status == Trace.CYCLE:
        return f"{trace.name}: cycle"
    elif trace.status == Trace.DEPTH:
        return f"{trace.name}: depth"
    elif trace.status == Trace.UNDEFINED:
        return f"{trace.name}: undefined"
    else:
        # Complex
        parts = []
        for child in trace.children:
            parts.append(_format_trace_inner(child))
        return f"{trace.name} → [{', '.join(parts)}]"


# ─── Main Interpreter ────────────────────────────────────────────────────

def interpret(source: str, input_data: str = '') -> str:
    """Interpret a ↻ program and return the output string."""
    parser = Parser(source)
    vm = BrainfuckVM()
    output = []

    for kind, value in parser.body:
        if kind == 'basic':
            vm.run([('basic', value)])
            if value == '.':
                output.extend(vm.output_buf)
                vm.output_buf.clear()
        elif kind == 'invoke':
            ops, trace = expand(value, parser.definitions)
            if ops is not None:
                # Grounded — execute
                vm.run(ops)
                # Collect any output from execution
                output.extend(vm.output_buf)
                vm.output_buf.clear()
            else:
                # Ungrounded — emit trace
                output.append(format_trace(trace))

    return ''.join(output)


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] == '-e':
            code = sys.argv[2] if len(sys.argv) > 2 else ''
        else:
            with open(sys.argv[1]) as f:
                code = f.read()
    else:
        code = sys.stdin.read()

    result = interpret(code)
    print(result, end='')


if __name__ == '__main__':
    main()
