# cellar

Stock bookkeeping for a small wine merchant.

* `cellar.labels` - canonical label text
* `cellar.records` - the `Bottle` record and the stock row format
* `cellar.index` - keyed views over a collection of bottles
* `cellar.stock` - stock level bookkeeping
* `cellar.intake` - delivery manifests off the loading bay
* `cellar.audit` - stock file versus floor count

Run the tests with `python3 -m unittest discover -s tests -t .`.
