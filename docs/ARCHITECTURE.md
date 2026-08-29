# Zikra Architecture

## Runtime
User -> Command Center -> Planner -> Permission Gate -> Tool Registry -> Windows -> Verification -> Audit Log

## Planned agent loop
UNDERSTAND -> CREATE PLAN -> CHECK PERMISSIONS -> ACT -> VERIFY -> REPORT

## Adapter priority
1. Native Windows API
2. Windows UI Automation / accessibility tree
3. Browser DOM automation
4. OCR
5. Computer vision

## Security principle
Natural language must never map directly to arbitrary shell execution.
Every action should resolve to a registered tool with a defined permission tier.
