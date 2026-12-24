# JSON Roundtrip Contract

Check captured JSON before and after a client, serializer, or data pipeline round trip.

```sh
python json_roundtrip_contract.py before.json after.json --state when_false --ordered choices
python -B -m unittest -v
```

`--state` distinguishes an absent field, explicit null and a non-null value. `--ordered` compares the sequence of an object's keys only where the application's protocol explicitly cares. Both options can be repeated and select top-level fields. Use --preserve to check required nested values without imposing object key order. Exit 0 passes, 1 indicates a contract mismatch and 2 indicates invalid input or arguments.

The example inputs model [OpenAPI Nexus #252](https://github.com/rust-codegen-group/openapi-nexus/issues/252): a sampled round trip drops `when_false: null` and changes the key order of `choices`. The checker verifies those differences from the fixture, not by running OpenAPI Nexus. An unchanged capture is the passing control. Capture more than one run when investigating nondeterministic serialization.


### Preserve nested values

Use --preserve for a required value reached by a JSON Pointer, for example:

~~~sh
python json_roundtrip_contract.py original.json reopened.json --preserve /layers/0/threeDLayer --preserve /layers/0/position/x
~~~

Adapt the pointers to the actual capture format. The example is a synthetic
layer report, not an After Effects export schema. Missing paths fail even when
both files omit them; null and false are real values. Object key order is
ignored for these value checks, while array order and element types matter.
Use ~0 for a literal tilde and ~1 for a slash in a key. Reports identify the
path and type of mismatch without printing either captured value. Match the
same layer in both snapshots before checking if the exporter reorders layers.

### Check a card-only chat response after reopening it

Use the same message in both captures, identified by its ID (or first normalize it to a standalone object). For a response with no prose, require both the exact empty string and the renderable card payload. Compare the card's data, not only the fact that a card element was visible before saving:

~~~sh
python json_roundtrip_contract.py sent.json reopened.json --preserve /role --preserve /content --preserve /card
~~~

The card-only fixture models the failure in [Reogent #53](https://github.com/Reodite/reogent/issues/53) with a normalized JSON shape. It checks missing responses, missing/modified cards and empty text becoming null. It does not run Reogent, Mongoose or a database. In an app test, capture the second response from the actual history endpoint or a reload, not from an in-memory copy of the stream.
