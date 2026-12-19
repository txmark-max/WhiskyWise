# External barcode lookup (custom fork)

This branch adds optional product metadata lookup to WhiskyWise. It checks the
signed-in user's collection first, then Open Food Facts and UPCitemdb's public
trial endpoint. No user collection records are created or changed by lookup.

## How to use

1. Open **Add Whisky** on the web UI and scan a UPC/EAN or enter its numbers.
2. Tap **Find** for manually entered codes. Camera scans automatically trigger Find.
3. Review the suggested name and brand; edit any details before saving.
4. If scanning from the collection search, choose to add a new entry; the Add
   Whisky form will look up the barcode upon opening.

Existing collection records still return the original `found: true` response
with the local whisky ID, keeping the Android client's existing flow intact.
External matches return `found: false, external_found: true, product: {...}`.
The Android companion app itself does *not* yet auto-populate these fields:
automatic entry is implemented in the web interface.

## Providers and limitations

* Open Food Facts: free public product database (coverage varies).
* UPCitemdb: public trial endpoint; rate-limited and may be unavailable.
* External lookup requires internet connectivity from the add-on.
* Product metadata is unverified. Manufacturer/brand is mapped into the
  existing **Distillery** field as a suggestion; correct it when necessary.
* ABV/proof, pricing, age, bottle size, and product photos are not automatically
  populated in this version. No automated image downloads are performed.
* No data is sent out except the scanned barcode in lookup requests.
* `EXTERNAL_BARCODE_LOOKUP=false` disables external requests.
* Requests have a 3-second timeout per provider. When lookup fails, manual
  entry continues working.

## Running tests

```shell
python -m unittest discover -s tests -v
python -m compileall -q app.py barcode_lookup.py
```

## Home Assistant add-on

The forked add-on is named **WhiskyWise Barcode**, with a distinct slug
(`whiskywise_barcode`) so it will not silently replace the upstream add-on.
Do not restore an existing database into the new add-on without backing up
the original first. The forked add-on build context includes both
`whiskywise/app.py` and `whiskywise/barcode_lookup.py`.

This branch is a development change; the add-on has not yet been installed
or tested on the user's Home Assistant server.
