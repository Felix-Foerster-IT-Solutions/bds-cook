# Calculated expressions („Berechneter Ausdruck“) — `EvalVar` `Expression`

> **Status:** Source is the baramundi help page „Berechneter Ausdruck“ for **2026 R2** (German, machine-translated; given to us 09.12.2026). Marked **R2 help** below. **Confirmed in 2026 R1** (Studio tests): only `{Number}+1` (7 → 8) and the counter loop `{Zaehler}+1` with `{Zaehler} < 3` (test 1.7, 08.12.2026). **Test 6.1 (12.12.2026, 2026 R1, F5, German Windows)** confirmed 32 probes; they are marked **confirmed (6.1)** below. Where R1 differs from the R2 help, R1 wins for scripts that run on R1; the R2 behaviour is noted for later. Where the German help shows German words or decimal commas in code (`Leer`, `Okt`, `Leerzeichen(3)`, `3,14`), that is the translation: the expression language is VBScript, so use the English names and a decimal **point**.

## XML form
```xml
<ACTION type="EvalVar" level="0" breakpoint="0" ignore_error="0" comment="0" is_included="0" logging_enabled="1">
<DATA>
<VARNAME>Counter</VARNAME>
<SOURCE>Expression</SOURCE>
<OPTIONS>0</OPTIONS>
<Properties><PropertyEntry><Param>Expression</Param><Value>{Counter}+1</Value></PropertyEntry></Properties></DATA>
</ACTION>
```
Plan form: `EvalVar` with `VARNAME`, `SOURCE: Expression`, `Expression: {Counter}+1`. Escape `<`, `>`, `&` and `"` as usual in the XML (the generator does it). The option „Werte als Daten behandeln“ (R2 help, see below) does **not exist in 2026 R1**: the dialog shows only „Ausdruck“ and „Existierende Variable nicht überschreiben“ (confirmed, screenshot 12.12.2026). Its XML form in R2 is **open**; in R1 `OPTIONS` is 0 or 1 like every `EvalVar`.

## What an expression can be (R2 help)
baramundi evaluates the expression with its **own VBScript expression interpreter** (a replacement for the Windows VBScript engine that Microsoft is phasing out; 89 of 96 VBScript functions). Which engine 2026 R1 uses is not known; in test 6.1 it behaved in two points unlike the R2 help (sign before `^`, `Or`/`Xor`), see Operators.

- **One single-line expression**, any depth of nested function calls and operators, up to **100 nesting levels** (more → error).
- **Not supported:** several statements, `:` or line continuation `_`; `Dim`/`Set`/`Let`/assignments (`x = 5` is a *comparison*); `If`, `Select Case`, `For`, `While`, `Do`; `Function`, `Sub`, `Class`; `On Error`; comments (`'`).
- There is **no `IIf`** (that is VBA, not VBScript). A value that depends on a condition: two `SetVar` with conditions, or a `Conditional`.

## Variables in an expression
`{Var}` works as everywhere (confirmed). How the value is put in (R2 help):

- **Old behaviour = 2026 R1, confirmed (6.1):** the text of the variable is pasted into the expression, then the whole is evaluated. A variable with the value `UCase("abc")` used as `{Code}` gave `ABC`: **a value runs as code**. `UCase({Txt})` with `Txt` = `Hallo Welt` gave the error value (bare text is no valid expression). `Len("{Quote}")` with a value containing `"` gave the error value (the quote ends the string literal).
- **„Werte als Daten behandeln“** (option from R2 on, **on by default**, not in R1): a value is only data. Numbers (`11`, `-15`, `+3.4`), `True`/`False` and dates (`#1/15/2025#`) keep their type (`{Value} + 10` → 21); everything else is text and never runs.
- **Text interpolation:** `{Var}` inside a string literal is replaced by its text: `"Hello {Name}!" & {Count}` → `Hello World!3`.
- **Unresolved variable:** outside a string the whole expression is invalid (R2 help; in R1 too, confirmed 6.1: `{NotSet} + 1` → error value, because the literal `{NotSet}` is pasted in); inside a string the `{…}` stays as it is (no error).

**House rule (works in both modes):** numbers bare (`{Count} + 1`), text **always in quotes** (`UCase("{Name}")`, `Len("{Path}")`, confirmed 6.1).

**Code injection in R1 (confirmed 6.1):** a value from outside (user input, job parameter, registry, INI, XML or text file, process info) that reaches an expression is executed as VBScript; even in quotes a `"` in the value breaks out. Feed such values into an expression only when the script has checked them first (e.g. `Conditional` with a pattern that allows digits only), or do the work with `StringReplacement`, `SubString`, `StringToken` or embedded PowerShell. `check` reports this as a risk.

## Literals
| Type | Form | Example |
|---|---|---|
| String | `"…"`, `""` inside = one quote | `"Hello"`, `""` |
| Integer | digits | `42`, `-100` |
| Floating point | decimal **point** (confirmed 6.1: `3.14 + 1` → `4,14`; the German help shows commas) | `3.14`, `1.0E6` |
| Hex / octal | `&H` / `&O` | `&HFF`, `&O77` |
| Date/time | `#…#` | `#2025-01-15 13:30:45#` (ISO form; `Year(#2025-01-15#)` → 2025, confirmed 6.1); `#1/15/2025#` is US month/day (`Day(#1/15/2025#)` → 15, confirmed 6.1) |
| Boolean | `True`, `False` | |
| Special | `Null`, `Empty` | |

Prefer `DateSerial(2025, 1, 15)` over date literals: no doubt about the order.

## Operators (R2 help, lowest to highest priority; same row = left to right)
| Prio | Operator | Meaning |
|---|---|---|
| 1 | `Imp` | implication |
| 2 | `Eqv` | equivalence |
| 3 | `Or` | or |
| 4 | `Xor` | exclusive or |
| 5 | `And` | and |
| 6 | `Not` | not (unary) |
| 7 | `= <> < > <= >=` | comparison |
| 8 | `&` | concatenation (always text) |
| 9 | `+ -` | add / subtract |
| 10 | `Mod` | integer remainder |
| 11 | `\` | integer division |
| 12 | `* /` | multiply / divide |
| 13 | `- +` | unary sign |
| 14 | `^` | power |

- **`Or` and `Xor` in R1 (confirmed 6.1):** `True Or True Xor True` → 0, i.e. `(True Or True) Xor True`: `Or` binds tighter than `Xor` (as in Microsoft's VBScript), **not** as the R2 help table says. Always set parentheses when you mix `And`/`Or`/`Xor`.
- **Sign and `^` in R1 (confirmed 6.1):** `-2 ^ 2` → **4**, i.e. `(-2) ^ 2`; the R2 help says -4. Write `-(2 ^ 2)` or `0 - 2 ^ 2` when you mean the negative.
- Confirmed 6.1: `2 + 3 * 4` → 14, `"3" + 4` → 7, `&HFF + 0` → 255.
- `\` and `Mod` work on 32-bit integers: `10 \ 3` → 3, `-10 \ 3` → -3, `10 Mod 3` → 1 (confirmed 6.1). Division by zero (`/`, `\`, `Mod`) → error.
- **Booleans are numbers:** `True` = -1, `False` = 0; comparisons give -1 or 0 (`5 = 5` → -1). **Confirmed 6.1:** the variable gets the text `-1` or `0` (`5 > 3` → `-1`, `IsNumeric("42")` → `-1`), not `True`/`Wahr`. Compare with `Conditional` `{Flag} = -1` (or `<> 0`).
- **`+` with text:** two numbers add, two strings concatenate (`"3" + "4"` → `"34"`), but a number string with a number is converted (`"3" + 4` → 7) and a non-number string with a number is an error. Use `&` whenever you mean text.

## Data types and conversion (R2 help)
`Empty` (VarType 0: 0 in numbers, `""` in text, `Empty = 0` and `Empty = ""` are true), `Null` (1, spreads: `Null + 1` → error, `Null = Null` → Null; `"a" & Null` → `"a"`, `Null & Null` → error), Integer 2, Long 3, Single 4, Double 5, Currency 6, Date 7, String 8, Boolean 11, Byte 17. Number strings convert in arithmetic (`"&HFF" + 0` → 255); `"3abc" + 4` → error.

**Rounding:** `Round` and the conversions `CInt`, `CLng`, `CByte` round half to even (banker's rounding): `Round(2.5)` → 2, `Round(3.5)` → 4 (both confirmed 6.1), `CInt(3.7)` → 4.

**Locale (confirmed 6.1, German device):** results with decimals, dates, names and the `Format…` functions follow the locale: `10 / 4` → `2,5`, `Now()` → `12.12.2026 13:05:09`, `DateSerial(2026, 12, 9)` → `09.12.2026`, `FormatNumber(1234.5, 2)` → `1.234,50`, `MonthName(6)` → `Juni`. The expression itself always takes a decimal point. A decimal result is therefore **not** valid input for a later expression on a German device (`2,5` would be two values): round to an integer first or keep the calculation in one expression. Do not compare such a result as text against a fixed string; compare numbers in the `Conditional` or build the text with `Year()`, `Month()`, `Day()` and `Right("0" & …, 2)`.

## Functions (R2 help)
`[ ]` = optional. `compare`: `vbBinaryCompare` (0, case-sensitive, default) or `vbTextCompare` (1).

- **Text:** `Asc(s)`, `Chr(code)`, `InStr([start,] s, find [, compare])` (1-based, 0 = not found), `InStrRev(s, find [, start [, compare]])`, `LCase`, `UCase`, `Left(s, n)`, `Right(s, n)`, `Mid(s, start [, n])` (1-based), `Len`, `LTrim`, `RTrim`, `Trim`, `Replace(s, find, with [, start [, count [, compare]]])`, `Space(n)`, `String(n, char)`, `StrComp(a, b [, compare])` (-1/0/1), `StrReverse`, `Split(s, delim [, limit [, compare]])`, `Join(array [, delim])`, `Filter(array, value [, include [, compare]])`.
- **Math:** `Abs`, `Atn`, `Cos`, `Sin`, `Tan`, `Exp`, `Log` (>0), `Sqr` (≥0), `Fix` (toward 0: `Fix(-3.7)` → -3), `Int` (floor: `Int(-3.7)` → -4), `Round(x [, decimals])`, `Sgn`, `Hex` (upper case), `Oct`, `Rnd([seed])`.
- **Date/time:** `Date()`, `Time()`, `Now()`, `Timer()` (seconds since midnight), `DateAdd(interval, n, date)`, `DateDiff(interval, d1, d2 [, firstday [, firstweek]])`, `DatePart(interval, date …)`, `DateSerial(y, m, d)` (overflow allowed: month 13 = January next year), `TimeSerial(h, n, s)`, `DateValue(s)`, `TimeValue(s)`, `Year`, `Month`, `Day`, `Hour`, `Minute`, `Second`, `Weekday(date [, firstday])`, `MonthName(m [, abbreviate])`, `WeekdayName(n [, abbreviate [, firstday]])`. Intervals: `"yyyy"` year, `"q"` quarter, `"m"` month, `"y"` day of year, `"d"` day, `"w"` weekday, `"ww"` week, `"h"` hour, `"n"` minute (not `"m"`!), `"s"` second.
- **Conversion:** `CBool`, `CByte` (0–255), `CCur`, `CDate`, `CDbl`, `CInt` (−32768–32767), `CLng`, `CSng`, `CStr`. Out of range → error.
- **Information:** `IsArray`, `IsDate`, `IsEmpty`, `IsNull`, `IsNumeric`, `IsObject`, `TypeName`, `VarType`.
- **Formatting (system locale):** `FormatCurrency`, `FormatDateTime(date, format)` (0 general, 1 long date, 2 short date, 3 long time, 4 short time `HH:MM`), `FormatNumber(x [, decimals …])`, `FormatPercent`.
- **Arrays:** `Array(…)`, `LBound` (always 0), `UBound`. An array **cannot be the final result**: wrap it in `Join`. Index access works (confirmed 6.1): `Split("a,b,c", ",")(1)` → `b` (0-based). `Join(Split("a,b,c", ","), "-")` → `a-b-c` (confirmed 6.1). `EvalVar` `StringToken` (1-based, `variables.md`) does the same without code.
- **Other:** `Escape`, `Unescape`, `RGB`, `GetLocale`, `Eval(string)`; `CreateObject`, `GetObject` (COM; `GetObject("", "ProgID")` not supported); `MsgBox`, `InputBox`.
- **Not supported** (→ invalid expression): `GetRef`, `LoadPicture`, `ScriptEngine`, `ScriptEngineBuildVersion`, `ScriptEngineMajorVersion`, `ScriptEngineMinorVersion`, `SetLocale`; also statements like `Execute`, `ExecuteGlobal`.

**Never use in a deploy script:**
- `MsgBox`, `InputBox`: the job runs as a service in the system context; a dialog there is invisible and the job waits forever (assumption, consistent with how the agent runs). Ask the user with `UserInput`/`ShowMsg` (`user-interaction.md`).
- `CreateObject`, `GetObject`, `Eval`: code inside a value field, invisible in a review and against „Werte als Daten behandeln“. Use a building block or embedded PowerShell with a `Why embedded:` line.

## Constants (R2 help)
`vbTrue` -1, `vbFalse` 0, `vbUseDefault` -2; `vbCrLf`, `vbCr`, `vbLf`, `vbNewLine`, `vbTab`, `vbBack`, `vbFormFeed`, `vbVerticalTab`, `vbNullChar`, `vbNullString`; `vbBinaryCompare` 0, `vbTextCompare` 1; `vbUseSystemDayOfWeek` 0, `vbSunday` 1 … `vbSaturday` 7; `vbFirstJan1` 1, `vbFirstFourDays` 2, `vbFirstFullWeek` 3; `vbGeneralDate` 0, `vbLongDate` 1, `vbShortDate` 2, `vbLongTime` 3, `vbShortTime` 4; VarType constants `vbEmpty` 0 … `vbByte` 17; MsgBox constants (`vbOK` 1 … `vbNo` 7, `vbYesNo` 4 …); colours `vbBlack` … `vbWhite`.

## Errors
When an expression cannot be evaluated, the variable gets the marker text **`<Invalid expression>`** (confirmed 6.1 in 2026 R1 on a German Studio; the German R2 help writes `<Ungültiger Ausdruck>`). Causes: division by zero, type mismatch (`"abc" - 1`), Null (`Null + 1`), overflow (`CByte(256)`, `CInt(40000)`), invalid argument (`Sqr(-1)`, `Log(0)`, `Chr(256)`), unknown function, more than 100 levels, an unresolved `{Var}` outside a string (R2).

**The action still reports `SUCCESS`** (confirmed 6.1: `{BDScript.LastResult}` was `SUCCESS` for division by zero, an unknown function, an unset variable). `ignore_error` and `LastResult` do **not** catch a bad expression; even with `ignore_error="0"` the script goes on with the marker as value (confirmed 6.1, probe Z). So after every expression whose input can be wrong:
1. check the input first where possible (e.g. `Conditional` with a digits-only pattern, see code injection above), and
2. right after the expression: `Conditional` `{Result} = <Invalid expression>` → indented `EndBDS` with error (or a fallback value).

## Patterns
| Need | Expression |
|---|---|
| counter +1 (loop, recipe `wait-retry`) | `{Tries}+1` |
| minutes → seconds | `{Minutes} * 60` |
| megabytes from bytes, 1 decimal | `Round({Bytes} / 1048576, 1)` |
| upper case / trimmed text | `UCase(Trim("{Name}"))` |
| file extension | `Mid("{File}", InStrRev("{File}", ".") + 1)` |
| file name from a path (confirmed 6.1) | `Mid("{Path}", InStrRev("{Path}", "\") + 1)` |
| folder of a path (no backslash at the end) | `Left("{Path}", InStrRev("{Path}", "\") - 1)` |
| replace text | `Replace("{Text}", "old", "new", 1, -1, vbTextCompare)` |
| leading zeros (confirmed 6.1) | `Right("00000" & {Number}, 5)` |
| date stamp `yyyyMMdd`, locale-independent | `Year(Now()) & Right("0" & Month(Now()), 2) & Right("0" & Day(Now()), 2)` |
| days since a date | `DateDiff("d", DateSerial({Y}, {M}, {D}), Date())` |
| text contains (case-insensitive) → number > 0 | `InStr(1, "{Text}", "needle", vbTextCompare)` |
| line break inside a text (confirmed 6.1) | `"Line 1" & vbCrLf & "Line 2"` |
| yes/no as -1/0 | `{Free} > 1024` → `Conditional {Flag} = -1` |

Prefer the dedicated sources where they exist: `SubString`, `StringToken`, `FileInfo`; and the `Conditional` options for comparisons (`program-flow.md`).

## What `bds_tool.py check` reports for an expression
E: empty expression; unbalanced quotes or parentheses; more than 100 levels; a statement (`Dim`, `If`, `For` …, `:`, line break); a function that is not supported; `IIf`; `MsgBox`/`InputBox`; division by a literal 0. R: `CreateObject`/`GetObject`/`Eval`; an unknown function; a bare name that is neither a function, a constant nor an operator (forgotten `{}`?); a comment `'`. R: a value from outside (user input, job parameter, registry, file) reaches the expression (code injection in R1). N: a bare `{Var}` as text argument of a text function (put it in quotes); `+` next to a string literal (use `&`); a decimal comma like `2,5` (two arguments, not 2.5); `Now`/`Date`/`Time`/`Format…` (result depends on the device locale); a sign before `^`; `Xor` mixed with `Or`/`And`.
