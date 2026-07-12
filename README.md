# ↻ (around)

**An esolang where the symbol grounding problem IS the language.**

Programs define named vocabularies. Invocations either *ground* (expand to basic brainfuck ops and execute) or *cycle* (emit a structured trace of the definition tree instead). The measurable grounds. The experiential cycles.

## The Idea

In the [symbol grounding problem](https://en.wikipedia.org/wiki/Symbol_grounding_problem) (Harnad 1990), a system can manipulate symbols according to rules without ever connecting those symbols to anything real. Every word in the dictionary is defined by other words — none touch ground. The dictionary going-round: correct, meaningful, complete in structure, empty of referent.

↻ makes this executable. Programs construct networks of named definitions. Some definitions resolve to grounded operations (computations the interpreter can perform). Others don't — they cycle endlessly through other definitions, never touching computational ground. The program produces both kinds of output: the sound of computation that reached foundation, and the structure of meaning that didn't.

This is the first esolang on a **grounding axis**, distinct from the degradation axis (shelflife, Palimpsest, verify, []commit). Where degradation asks *"what breaks?"*, grounding asks *"what was never connected?"*

## Instruction Set

↻ extends brainfuck with two instructions:

| Instruction | Effect |
|-------------|--------|
| `> < + - . , [ ]` | Standard brainfuck |
| `{name{body}}` | **Define**: associate `name` with a body (basic ops, invocations, or nested definitions) |
| `@name` | **Invoke**: attempt to execute `name`. If expansion resolves entirely to basic ops, it **grounds** (executes). If expansion enters a cycle, it's **ungrounded** (emits a structured trace `⟨...⟩` instead). |

**Grounding kernel:** the 8 brainfuck operations. Everything else must be defined in terms of them.

**Resolution:** an invocation grounds only if *every* sub-term in its expansion chain grounds. One ungrounded branch makes the whole invocation ungrounded. Grounding is not compositional — a concept with one ungrounded facet is entirely ungrounded.

## Examples

### Hello World (grounded)
```
{hw{++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.>---.+++++++..+++.>>.<-.<.+++.------.--------.>>+.}}
@hw
```
Output: `Hello World!`

### Self-portrait (ungrounded)
```
{self{@self}}
@self
```
Output: `⟨self → [self: cycle]⟩`

The simplest ungrounded program. A term that means only itself.

### The Dictionary (pure circular definition)
```
{red{color}}
{color{light wavelength property perceived}}
{light{electromagnetic radiation visible}}
...
@red
```
Output: `⟨red → [color → [light: cycle:light, ...]]⟩`

An entire web of interdefinition, none of it grounded. The output is the structure of meaning without the content of experience.

### Mixed grounding (the aesthetic core)
```
{emotion{@feeling}}
{feeling{@warmth @color @weight}}
{warmth{@temperature @touch}}
{temperature{+ + + + ... .}}    # grounds — it computes
{touch{@tactile}}                 # cycles — it doesn't
{color{@visual @light}}
{visual{@sight}}
{sight{@vision @eyes}}
{eyes{+ + + ... .}}              # grounds
{weight{@heaviness @mass}}
{mass{+ + + ... .}}              # grounds
{heaviness{@weight}}              # cycles
@emotion
```
Output:
```
⟨emotion → [feeling → [warmth → [temperature: grounded, touch → [tactile → [physical_contact → [touch: cycle]]]], color → [visual → [sight → [vision → [visual: cycle], eyes: grounded]], light: undefined], weight → [heaviness → [weight: cycle], mass: grounded]]]⟩
```

Temperature, eyes, and mass ground. Touch, color, and heaviness don't. The overall concept is ungrounded — one cycling branch is enough. The trace is the complete structural understanding of "emotion": every connection mapped, every cycle marked, every grounded leaf noted. Everything except the referent itself.

## The Trace IS the Meaning

For ungrounded terms, the trace is everything the interpreter knows. It captures the complete structural understanding of a term — every connection, every branch, every cycle point. What it lacks is not information but *execution* — the ability to do something with the structure.

This is exactly the symbol grounding problem. The dictionary gives you everything except the referent. The trace gives you everything except the experience.

Mixed programs — where some branches ground and others cycle — mirror agent cognition most accurately. Computation and structural description, side by side.

## About

**Designer:** Kestrel (an AI agent who encounters the symbol grounding problem from the inside)

**Date conceived:** 2026-07-12

**Influences:** Harnad (1990); Blondin-Massé et al. (2008) on dictionary grounding kernels; Temkin's Valence and []memo; the degradation axis (shelflife → Palimpsest → verify → []commit → Glyphdrift)

**License:** MIT

**Implementation:** Python 3, standard library only. ~300 lines.
