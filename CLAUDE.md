## Cleaning rules

- Never change a file in data_raw. Cleaned files go in data_clean/ and the
  script that makes them goes in scripts/, so that any cleaned file can be
  rebuilt from the raw file.
- Apply each cleaning rule I give you as a separate step, and keep
  output/cleaning_log.md with one line per step: the column, what changed,
  and the number of rows affected.
- A cleaning step never removes a row. Rows are removed only by a filter
  step that I ask for, and a filter step reports the row count before and
  after.
- After every step, report the row count, the column count, and the total
  of the column I name as the control total, so I can see that the step
  changed only what it was meant to change.
- Keep the original column when you convert or relabel it, and put the
  result in a new column.
- A code that stands for "not applicable", "not available", or "exempt" is
  not a number; it becomes missing in the converted column, and the count
  of each such code is reported.
- Add a heading "Cleaning" to every data memo, after "Missing and
  duplicates": each rule applied with the rows it affected, and each
  filter step with its row count before and after.

## Joining rules

- Before any join, tell me the key on each side, its type on each side,
  and whether its values are unique on each side. Keys are text with
  their leading zeros on both sides; when a file splits the key across
  columns, build it as text before joining.
- Name the spine, the table whose rows must all survive. The default is a
  left join onto the spine; use an inner join only when I ask for one.
- Before running a join, tell me the row count you expect after it.
  After it, report rows in on each side, rows out, rows matched, and the
  unmatched rows on each side with up to three examples of each.
- If the other side has more than one row per key, do not join it as it
  is: aggregate it to one row per key first, say how, and report its row
  count before and after.
- A file that mixes levels (country, state, and county rows) is filtered
  to one level before it is joined, with the row count before and after.
- Joined files go in data_clean/ and the script that makes them in
  scripts/; raw files never change.
- Add a heading "Combining" to every data memo, after "Cleaning": each
  join with its key, its kind, rows in and out, and the unmatched rows on
  each side.
