# Weekly price panel

Michael Brown (2013), [Dow Jones Index](https://doi.org/10.24432/C5788V),
[UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/312/dow+jones+index).
The original dataset and this adapted table are licensed under
[Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/).

The [preparation script](../src/barbounds/data.py) verifies the SHA-256 digest
of the [source ZIP](https://archive.ics.uci.edu/static/public/312/dow+jones+index.zip) and reads
`dow_jones_index.data`. It retains stock, date, open, high, low and close.
It converts dates to ISO week-ending calendar dates and dollar prices
to integer cents, sorts by symbol and date and checks the OHLC constraints.
All 750 source rows remain. The table excludes forward returns, volume,
dividend fields and other features.

Each of the 30 symbols has 25 weekly bars. Adjacent rows for a symbol
are consecutive observations in the source, including the short holiday
week ending April 21. Each symbol has its own price path.
