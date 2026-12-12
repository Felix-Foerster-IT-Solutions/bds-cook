# Section: GUI automation („GUI-Automatisierung“)

> **Status: draft from the baramundi help (08.12.2026).** Field names and meanings per help. **XML structure (`type`, elements in `<DATA>`) not yet confirmed by any export** – until then do not generate scripts with these actions, only advise and review. Common items see `base-structure.md`.

**Decided (Felix Förster // IT Solutions, 08.12.2026, GUI is rarely needed):** GUI actions are created in the Studio via **recording mode** (F2, Analyzer); they contain window and element search criteria (class, resource ID, MSAA, position) that are hard to get right by hand. The skill **does not generate GUI actions**; it plans the flow, proposes alternatives (silent parameters, registry, file) and reviews existing actions. Requires local admin rights.

Actions („Oberflächenaktion“, „Leere Aktion“ or recorded): press button, select entry/tab/text, expand/collapse element, select/keep/remove/add element, close window, invert for element, resize, set/clear/toggle check, none (wait for element), mouse click (also relative coordinates), pop-up window, pixel operations, select radio button, perform default action, keyboard input (modifier keys, control codes), set text, move, change state.

Element types: Button, Checkbox, Combobox, Control (generic), EditControl, ListBox, ListView, MenuControl, RadioButton, StaticControl, TabControl, TopWindow, TreeControl.

List display: `Oberflächenaktion [Button - Button drücken] auf [Schriftart\OK]`. „Fehler ignorieren“ (ignore error) is also available in the action dialog here.

Detailed texts for each action are in the baramundi help (section GUI-Automatisierung) and will be added when needed.
