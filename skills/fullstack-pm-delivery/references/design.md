# Design Quadrant Reference

## Restrained UI Standards

1. **Visual Discipline**
   - Use a neutral base palette with at most one primary accent and semantic status colors (success, warning, error).
   - Reject decorative purple/cyan gradients, floating neon cards, and excessive emoji badges unless explicitly requested by a brand guide.
   - Maintain clear typographic scale (`title`, `section`, `body`, `caption`, `monospace` for IDs and numeric totals).

2. **Mandatory Interaction States**
   - **Empty state**: Explain what data is missing and provide one primary action.
   - **Loading / Running state**: Show step progress or elapsed status for operations over 1 second.
   - **Error / Conflict state**: Distinguish user-fixable input errors from system failures; preserve user inputs.
   - **Confirmation state**: Summarize exact impact (counts, amounts, affected records) before irreversible actions.

3. **Accessibility & Readability**
   - Support keyboard navigation and clear focus states.
   - Keep numeric tables right-aligned with fixed decimal precision.
