# Sample Data (synthetic)

**Every value in these files is made up.** They come from [`scripts/generate_sample_data.py`](../scripts/generate_sample_data.py), a seeded generator whose store sizes, products, prices, and seasonality are invented. It does not read, sample, or rescale any client data.

- The eight tables use the pipeline's output columns, so the package, tests, and charts run against them. One column was renamed because its original name referred to a client program.
- Stores are `Store A` to `Store D` with invented IDs, and people are generated `Team Member NN` labels.
- A few implausible values and blanks are planted on purpose, so the QA checks have something to find.
- `smg_comments` has no sample file. It is described in the [data dictionary](../docs/data-dictionary.md).

To rebuild the files: `python scripts/generate_sample_data.py`

Do not draw business conclusions from this data.
