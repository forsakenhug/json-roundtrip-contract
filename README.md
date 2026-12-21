# JSON Roundtrip Contract

Check captured JSON before and after a client, serializer, or data pipeline round trip.

```sh
python json_roundtrip_contract.py before.json after.json --state when_false --ordered choices
python -B -m unittest -v
```

`--state` distinguishes an absent field, explicit null and a non-null value. `--ordered` compares the sequence of an object's keys only where the application's protocol explicitly cares. Both options can be repeated and select top-level fields. This is not a general JSON equality checker; it does not compare values or assume that JSON object order matters by default. Exit 0 passes, 1 indicates a contract mismatch and 2 indicates invalid input or arguments.

The example inputs model [OpenAPI Nexus #252](https://github.com/rust-codegen-group/openapi-nexus/issues/252): a sampled round trip drops `when_false: null` and changes the key order of `choices`. The checker verifies those differences from the fixture, not by running OpenAPI Nexus. An unchanged capture is the passing control. Capture more than one run when investigating nondeterministic serialization.

