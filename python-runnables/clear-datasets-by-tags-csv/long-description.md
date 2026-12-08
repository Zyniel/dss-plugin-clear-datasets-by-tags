Clears the data of the datasets with the included tags, or of all datasets, except the excluded ones. **Simulate first.**

**Tags:** separated by commas or line breaks, such as a pasted column. Put a tag that holds a comma between double quotes: `"a,b"`. A category tag is written `<category>:<value>`, such as `Stage:Raw`.

<details><summary>How the macro chooses</summary><ul>
<li><b>Match:</b> "Any" takes a dataset with at least one of the tags, "All" only a dataset with every one. Upper and lower case count.</li>
<li><b>Excluded tags:</b> a dataset with them is never cleared, even with "All datasets".</li>
<li><b>Never cleared:</b> external datasets and the summary dataset. Shared and partitioned datasets, and datasets with no recipe, follow the advanced options.</li>
</ul>
<p><a href="https://github.com/Zyniel/dss-plugin-clear-datasets-by-tags/blob/2.1.2/docs/macros/clear-datasets-by-tags/user-guide.md">Read the user guide</a></p>
</details>
