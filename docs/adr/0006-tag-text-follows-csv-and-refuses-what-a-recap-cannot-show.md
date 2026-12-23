# Tag text follows CSV, and refuses what a recap cannot show

The included and the excluded tags of the Clear Datasets by Tags macro each get a tag text, a text field to paste many tags at once. Since ADR-0007, the tag texts are the form of a variant of the macro, the Clear Datasets by Tags (CSV) macro, in place of the fields where tags are typed one by one. DSS stores any text as a tag, commas, quotes, tabs and line breaks included ([verification](../dev/verification.md)), so the rules must reach any tag that a user means, and must not turn a paste into tags that nobody meant. They follow CSV:

- Commas separate the tags, and so do line breaks: a column pasted from a spreadsheet gives one tag per line.
- A tag that holds a comma goes between double quotes, such as `"a,b"`. Inside quotes, `""` is one quote.
- Outside quotes, the spaces around a tag are trimmed, as for a tag typed one by one. Inside quotes, nothing is trimmed.
- Semicolons and tabs do not separate. A semicolon is part of the text, and a tab is refused, as below.

A tag text with an unclosed quote, with text after a closing quote, or with an invisible character in a tag (a tab, a line break inside quotes, a zero-width space) is refused, like a form that is not valid, and nothing changes. The excluded tags protect the datasets: a broken quote, such as `"keep, temp`, or a pasted spreadsheet row, such as `keep` and `temp` separated by a tab, gives one tag on no dataset, so nothing is excluded. Its notice (ADR-0002) would name a tag that looks right, since a recap cannot show these characters.

## Considered options

- **Several separators, no quotes:** commas, semicolons, tabs and line breaks. Rejected: a tag that holds a separator could never be given.
- **A field of one line:** browsers handle a pasted line break in different ways.

## Consequences

- Scenarios keep their tag text: changing these rules later changes what they select.
- Curly quotes, such as `“a,b”`, are not quotes: they give two tags, `“a` and `b”`, that the notice names.
- The CSV reader of Python reads a broken quote without a word, and its strict mode refuses a space after a closing quote, which these rules allow: the plugin checks the tag text itself.
