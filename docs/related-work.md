# Related work

Before implementation on December 8, 2026 UTC, we checked the Mac portfolio
catalog, public personal repository names, and public GitHub and official
documentation for “flatten multiindex columns”, “merged headers pandas
excel”, “spreadsheet hierarchical header flatten” and “pyjanitor”.

| Primary source | Material overlap | Difference in this tool |
| --- | --- | --- |
| [pyjanitor collapse_levels](https://pyjanitor-devs.github.io/pyjanitor/api/functions/#janitor.functions.collapse_levels.collapse_levels) | Flattens hierarchical column or index labels with separator- or template-based naming. | Given a finite synthetic layout, we audit proposed delimiter labels before export and distinguish a true path duplicate from a delimiter alias. We neither create data frames nor flatten the user's data. |
| [pandas read_excel](https://pandas.pydata.org/docs/reference/api/pandas.read_excel.html) and [MultiIndex.to_flat_index](https://pandas.pydata.org/docs/reference/api/pandas.MultiIndex.to_flat_index.html) | Multiple spreadsheet header rows can form a MultiIndex; the flat index can preserve tuples. | We accept explicit band-and-span lists, report uncovered cells and give source columns for naming conflicts. Structured paths remain just JSON arrays. |
| [openpyxl merged cells](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.worksheet.merge.html) | Represents worksheet merges differently from ordinary individual cells. | We don't open workbooks, infer spans or mimic Excel. Missing coverage in supplied geometry is visible instead of guessed. |

In the demo two different ordered label sequences both join with “ / ” to
“Net / paid / value”. The report points to both columns and preserves the
original sequence boundaries. This comparison describes public documented
behaviors and does not claim exclusive novelty. No third-party source,
example, data or dependency was copied or installed. See [NOTICE](../NOTICE.md).
